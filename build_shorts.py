#!/usr/bin/env python3
"""
build_shorts.py - Generic Shorts video builder
Pipeline:
  1. gen_audio.py -> edge-tts audio + WordBoundary timing resync -> tmp resolved JSON & merged MP3
  2. Playwright Chromium (1080x1920) -> inject window.__STORYBOARD__ -> seek(t) @ fps -> pipe PNG to FFmpeg
  3. FFmpeg mux -> libx264 yuv420p + AAC 192k (-shortest)
  4. Cleanup temp files + ffprobe verification + save 2 representative preview PNGs to tmp_preview/

Usage:
  python build_shorts.py --story episodes/ep01_storyboard.json --out output/ep01_shorts.mp4
"""

from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright

from gen_audio import find_ffmpeg_binary, generate_audio_and_resolve

PROJECT_ROOT = Path(__file__).resolve().parent
SOURCES_DIR = PROJECT_ROOT / "sources"


def _resolve_source_path(source_ref: str | None) -> Path | None:
    """Resolve episode.source relative to project root or sources/ directory."""
    if not source_ref:
        return None
    p = Path(source_ref)
    if p.is_absolute():
        return p
    if (PROJECT_ROOT / p).is_file():
        return PROJECT_ROOT / p
    if (SOURCES_DIR / p.name).is_file():
        return SOURCES_DIR / p.name
    return SOURCES_DIR / p.name


def _pick_preview_frames(
    resolved: dict[str, Any], fps: int, total_frames: int
) -> dict[int, str]:
    """
    Choose 2 representative frames from any storyboard for layout inspection:
      1) Mid/late frame of the first 'core' scene (or scene index 2)
      2) Late frame of the 'summary' scene (or last scene)
    Returns {frame_index: filename}.
    """
    scenes = resolved.get("scenes", [])
    if not scenes:
        return {}

    picks: list[dict[str, Any]] = []
    core_scenes = [s for s in scenes if s.get("phase") == "core"]
    summary_scenes = [s for s in scenes if s.get("phase") in ("summary", "ending")]

    if core_scenes:
        picks.append(core_scenes[0])
    elif len(scenes) >= 2:
        picks.append(scenes[1])
    else:
        picks.append(scenes[0])

    if summary_scenes:
        picks.append(summary_scenes[-1])
    elif len(scenes) >= 2 and scenes[-1] is not picks[0]:
        picks.append(scenes[-1])

    frame_map: dict[int, str] = {}
    ep_id = resolved.get("episode", {}).get("id", "ep")
    for sc in picks:
        s0 = float(sc["start"])
        s1 = float(sc["end"])
        # Sample at 78% into scene so component, focus/reveal, chips, and caption are all visible
        sample_t = s0 + (s1 - s0) * 0.78
        f_idx = max(0, min(total_frames - 1, int(round(sample_t * fps))))
        comp_type = sc.get("component", {}).get("type", "scene")
        fname = f"{ep_id}_{sc['id']}_{comp_type}.png"
        frame_map[f_idx] = fname
    return frame_map


def probe_video(ffprobe_bin: str, video_path: Path) -> dict[str, Any]:
    """Run ffprobe and return parsed JSON metadata."""
    cmd = [
        ffprobe_bin,
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(video_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ffprobe failed:\n{proc.stderr}")
    return json.loads(proc.stdout)


def build_video(
    story_path: Path,
    out_path: Path,
    stage_html: Path,
    preview_dir: Path,
    keep_tmp: bool = False,
) -> dict[str, Any]:
    t0_wall = time.perf_counter()
    ffmpeg_bin = find_ffmpeg_binary("ffmpeg")
    ffprobe_bin = find_ffmpeg_binary("ffprobe")

    if not story_path.is_file():
        raise FileNotFoundError(f"Storyboard JSON not found: {story_path}")
    if not stage_html.is_file():
        raise FileNotFoundError(f"Stage HTML not found: {stage_html}")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    preview_dir.mkdir(parents=True, exist_ok=True)

    tmp_dir = Path(tempfile.mkdtemp(prefix="shorts_build_"))
    tmp_resolved_json = tmp_dir / "resolved_storyboard.json"
    tmp_audio_mp3 = tmp_dir / "merged_audio.mp3"
    tmp_clips_dir = tmp_dir / "clips"

    try:
        # Step 1: Generate TTS audio & resync storyboard timing (§6.4)
        print(f"[build] Step 1/3: Generating TTS audio from {story_path} ...")
        resolved = generate_audio_and_resolve(
            story_path=story_path,
            out_json_path=tmp_resolved_json,
            out_audio_path=tmp_audio_mp3,
            ffmpeg_bin=ffmpeg_bin,
            work_dir=tmp_clips_dir,
        )

        ep = resolved["episode"]
        source_ref = ep.get("source")
        resolved_source = _resolve_source_path(source_ref)
        if resolved_source is not None:
            if resolved_source.is_file():
                print(f"[build] Source material: {resolved_source}")
            else:
                print(
                    f"[build] WARN: episode.source '{source_ref}' not found under {SOURCES_DIR}"
                )
        width = int(ep["canvas"]["w"])
        height = int(ep["canvas"]["h"])
        fps = int(ep.get("fps", 60))
        duration = float(ep["duration"])
        total_frames = int(math.ceil(duration * fps))

        preview_frames = _pick_preview_frames(resolved, fps, total_frames)
        saved_previews: list[Path] = []

        # Step 2: Render deterministic frames via Playwright Chromium & pipe to FFmpeg
        print(
            f"[build] Step 2/3: Rendering {total_frames} frames "
            f"({width}x{height} @ {fps}fps, {duration:.3f}s) ..."
        )

        ffmpeg_cmd = [
            ffmpeg_bin,
            "-y",
            "-loglevel",
            "error",
            "-f",
            "image2pipe",
            "-vcodec",
            "png",
            "-framerate",
            str(fps),
            "-i",
            "-",
            "-i",
            str(tmp_audio_mp3),
            "-c:v",
            "libx264",
            "-r",
            str(fps),
            "-preset",
            "medium",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            "-shortest",
            str(out_path),
        ]

        ffmpeg_proc = subprocess.Popen(
            ffmpeg_cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )

        stage_errors: list[str] = []
        render_start = time.perf_counter()

        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(
                    headless=True,
                    args=[
                        "--disable-gpu-vsync",
                        "--font-render-hinting=none",
                    ],
                )
                context = browser.new_context(
                    viewport={"width": width, "height": height},
                    device_scale_factor=1,
                )
                # Inject resolved storyboard JSON before page scripts run (§8.1)
                context.add_init_script(
                    "window.__STORYBOARD__ = "
                    + json.dumps(resolved, ensure_ascii=False)
                    + ";"
                )
                page = context.new_page()
                page.on(
                    "pageerror",
                    lambda exc: print(f"[stage pageerror] {exc}", file=sys.stderr),
                )

                stage_uri = stage_html.resolve().as_uri() + "?mode=render"
                page.goto(stage_uri, wait_until="load")
                page.evaluate("() => window.stage.ready")
                fonts_info = page.evaluate("() => window.stage.fontsLoaded")
                print(f"[build] Fonts loaded: {fonts_info}")
                stage_errors = page.evaluate("() => window.stage.errors")

                if stage_errors:
                    print(f"[build] Stage validation warnings ({len(stage_errors)}):")
                    for err in stage_errors:
                        print(f"  - {err}")
                else:
                    print("[build] Stage validation R1~R14: 0 errors")

                assert ffmpeg_proc.stdin is not None
                for f_idx in range(total_frames):
                    t = min(duration, f_idx / fps)
                    page.evaluate("(t) => window.stage.seek(t)", t)
                    png_bytes = page.screenshot(type="png", animations="allow")
                    ffmpeg_proc.stdin.write(png_bytes)

                    if f_idx in preview_frames:
                        p_file = preview_dir / preview_frames[f_idx]
                        p_file.write_bytes(png_bytes)
                        saved_previews.append(p_file)

                    if (f_idx + 1) % 300 == 0 or (f_idx + 1) == total_frames:
                        elapsed = time.perf_counter() - render_start
                        rate_fps = (f_idx + 1) / max(0.001, elapsed)
                        print(
                            f"[build] Frame {f_idx + 1}/{total_frames} "
                            f"({(f_idx + 1) / total_frames * 100:.1f}%, {rate_fps:.1f} fps)"
                        )

                context.close()
                browser.close()
        finally:
            if ffmpeg_proc.stdin:
                ffmpeg_proc.stdin.close()

        stderr_bytes = ffmpeg_proc.stderr.read() if ffmpeg_proc.stderr else b""
        retcode = ffmpeg_proc.wait()
        if retcode != 0:
            raise RuntimeError(
                f"FFmpeg video encoding failed (exit {retcode}):\n"
                f"{stderr_bytes.decode('utf-8', errors='replace')}"
            )

        # Step 3: Verify output via ffprobe
        print(f"[build] Step 3/3: Verifying {out_path} via ffprobe ...")
        probe = probe_video(ffprobe_bin, out_path)

        v_stream = next(
            (s for s in probe.get("streams", []) if s.get("codec_type") == "video"), {}
        )
        a_stream = next(
            (s for s in probe.get("streams", []) if s.get("codec_type") == "audio"), {}
        )
        fmt = probe.get("format", {})

        total_elapsed = time.perf_counter() - t0_wall
        actual_dur = float(fmt.get("duration", 0))
        is_v1 = str(resolved.get("schema_version", "2.1")) == "1.0"
        dur_lo, dur_hi = (35.0, 42.0) if is_v1 else (32.0, 38.0)
        res_ok = (v_stream.get("width") == 1080 and v_stream.get("height") == 1920)
        fps_str = str(v_stream.get("r_frame_rate", ""))
        fps_ok = fps_str in ("60/1", "60")
        dur_ok = dur_lo <= actual_dur <= dur_hi
        print(
            f"[build] DONE in {total_elapsed:.1f}s -> {out_path}\n"
            f"  Video : {v_stream.get('codec_name')} {v_stream.get('width')}x{v_stream.get('height')} "
            f"pix_fmt={v_stream.get('pix_fmt')} fps={fps_str}\n"
            f"  Audio : {a_stream.get('codec_name')} {a_stream.get('sample_rate')}Hz "
            f"ch={a_stream.get('channels')} bitrate={a_stream.get('bit_rate')}\n"
            f"  Format: duration={actual_dur:.3f}s size={int(fmt.get('size', 0)) / (1024 * 1024):.2f} MB\n"
            f"  Checks: 1080x1920={'OK' if res_ok else 'FAIL'} | 60fps={'OK' if fps_ok else 'FAIL'} | "
            f"duration({dur_lo:.0f}-{dur_hi:.0f}s)={'OK' if dur_ok else 'WARN'}\n"
            f"  Previews: {[str(p) for p in saved_previews]}"
        )
        return {
            "out": str(out_path),
            "duration": actual_dur,
            "video": v_stream,
            "audio": a_stream,
            "checks": {"res_ok": res_ok, "fps_ok": fps_ok, "dur_ok": dur_ok},
            "errors": stage_errors,
            "previews": [str(p) for p in saved_previews],
        }
    finally:
        if not keep_tmp and tmp_dir.exists():
            shutil.rmtree(tmp_dir, ignore_errors=True)
            print("[build] Cleaned up temporary files.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build 1080x1920 Shorts MP4 from a storyboard JSON."
    )
    parser.add_argument("--story", required=True, help="Input storyboard JSON path")
    parser.add_argument("--out", required=True, help="Output MP4 path")
    parser.add_argument(
        "--stage",
        default=str(Path(__file__).resolve().parent / "shorts_stage.html"),
        help="Path to shorts_stage.html",
    )
    parser.add_argument(
        "--preview-dir",
        default="tmp_preview",
        help="Directory to save 2 representative preview screenshots",
    )
    parser.add_argument(
        "--keep-tmp",
        action="store_true",
        help="Keep temporary audio/JSON directory after build",
    )
    args = parser.parse_args()

    build_video(
        story_path=Path(args.story),
        out_path=Path(args.out),
        stage_html=Path(args.stage),
        preview_dir=Path(args.preview_dir),
        keep_tmp=args.keep_tmp,
    )


if __name__ == "__main__":
    main()
