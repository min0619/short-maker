#!/usr/bin/env python3
"""
gen_audio.py - Generic TTS generation & timing resynchronization pipeline (v2.1)
Conforms to design_spec.md v2.1 §4.1, §6.4, §9 (R1, R3, R9).

Usage:
  python gen_audio.py --story episodes/ep01_storyboard.json --out-json tmp/ep01_resolved.json --out-audio tmp/ep01_audio.mp3
"""

from __future__ import annotations

import argparse
import asyncio
import copy
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import edge_tts
from mutagen.mp3 import MP3


def find_ffmpeg_binary(name: str = "ffmpeg") -> str:
    """Locate ffmpeg or ffprobe on PATH or common Windows install locations."""
    found = shutil.which(name)
    if found:
        return found

    exe = f"{name}.exe" if os.name == "nt" and not name.endswith(".exe") else name
    candidates: list[str] = []

    local_app = os.environ.get("LOCALAPPDATA", "")
    user_prof = os.environ.get("USERPROFILE", "")

    if local_app:
        candidates.append(os.path.join(local_app, "Microsoft", "WinGet", "Links", exe))
        pkg_root = os.path.join(local_app, "Microsoft", "WinGet", "Packages")
        if os.path.isdir(pkg_root):
            candidates.extend(
                glob.glob(os.path.join(pkg_root, "*FFmpeg*", "**", exe), recursive=True)
            )
    if user_prof:
        candidates.append(os.path.join(user_prof, "scoop", "shims", exe))
    candidates.extend(
        [
            os.path.join("C:\\ffmpeg", "bin", exe),
            os.path.join("C:\\Program Files", "ffmpeg", "bin", exe),
            os.path.join("C:\\tools", "ffmpeg", "bin", exe),
        ]
    )

    for path in candidates:
        if os.path.isfile(path):
            return path

    raise FileNotFoundError(
        f"'{name}' executable not found on PATH or standard install locations."
    )


def _word_weight(word: str) -> float:
    """design_spec.md §4.1 syllable weight: Korean syllables + ASCII alnum * 1.0, min 1."""
    ko = sum(1 for ch in word if ("\uac00" <= ch <= "\ud7a3") or ("\u3131" <= ch <= "\u318e"))
    alnum = sum(1 for ch in word if ch.isascii() and ch.isalnum())
    return max(1.0, float(ko + alnum))


def fallback_word_timings(
    text: str, start: float, end: float
) -> list[dict[str, Any]]:
    """design_spec.md §4.1 fallback word timing distribution."""
    words = text.split()
    if not words:
        return []

    weights: list[float] = []
    pauses: list[float] = []
    for idx, w in enumerate(words):
        weights.append(_word_weight(w))
        has_pause = (idx < len(words) - 1) and bool(w) and (w[-1] in ",?!.")
        pauses.append(0.6 if has_pause else 0.0)

    total_w = sum(weights) + sum(pauses)
    if total_w <= 0:
        total_w = float(len(words))
    span = max(0.05, end - start)

    result: list[dict[str, Any]] = []
    cum = 0.0
    for w, wt, p in zip(words, weights, pauses):
        t0 = start + span * (cum / total_w)
        t1 = t0 + span * (wt / total_w)
        result.append({"w": w, "t0": round(t0, 3), "t1": round(t1, 3)})
        cum += wt + p
    return result


def _strip_punct(s: str) -> str:
    return re.sub(r"[^\w가-힣ㄱ-ㅎㅏ-ㅣ]", "", s).lower()


def align_word_boundaries(
    text: str,
    tts_text: str,
    boundaries: list[dict[str, Any]],
    clip_duration: float,
) -> tuple[list[dict[str, Any]], bool]:
    """
    Map edge-tts WordBoundary events (in clip-local seconds) onto `text.split()`.
    Returns (words_local, used_word_boundary).
    """
    text_words = text.split()
    tts_words = tts_text.split()
    n = len(text_words)
    if n == 0:
        return [], False

    if not boundaries:
        return fallback_word_timings(text, 0.0, clip_duration), False

    # Use tts_words if word counts match (spec R9); otherwise align directly on text_words
    ref_words = tts_words if len(tts_words) == n else text_words
    ref_str = " ".join(ref_words)

    # Character spans of each ref_word in ref_str
    spans: list[tuple[int, int]] = []
    cursor = 0
    for rw in ref_words:
        s = ref_str.find(rw, cursor)
        if s < 0:
            s = cursor
        e = s + len(rw)
        spans.append((s, e))
        cursor = e

    # Match each WordBoundary token sequentially into ref_str
    buckets: list[list[tuple[float, float]]] = [[] for _ in range(n)]
    pos = 0
    matched_events = 0
    lower_ref = ref_str.lower()

    for ev in boundaries:
        ev_text = str(ev.get("text", "")).strip()
        if not ev_text:
            continue
        t0 = float(ev["offset"]) / 10_000_000.0
        dur = float(ev["duration"]) / 10_000_000.0
        t1 = max(t0 + 0.02, t0 + dur)

        needle = ev_text.lower()
        idx = lower_ref.find(needle, pos)
        if idx < 0:
            clean_needle = _strip_punct(ev_text)
            if not clean_needle:
                continue
            # Search in remaining ref_words
            found_span = None
            for wi, (ws, we) in enumerate(spans):
                if we <= pos:
                    continue
                if clean_needle in _strip_punct(ref_words[wi]):
                    found_span = (ws, we)
                    break
            if found_span is None:
                continue
            ev_s, ev_e = found_span
        else:
            ev_s, ev_e = idx, idx + len(needle)
            pos = ev_e

        # Assign to all overlapping word buckets
        hit = False
        for wi, (ws, we) in enumerate(spans):
            if ev_s < we and ev_e > ws:
                buckets[wi].append((t0, t1))
                hit = True
        if hit:
            matched_events += 1

    matched_buckets = sum(1 for b in buckets if b)
    if matched_events == 0 or matched_buckets < max(1, (n + 1) // 2):
        # Too few matches -> fall back to §4.1 syllable-weighted distribution
        speech_start = min(float(ev["offset"]) / 10_000_000.0 for ev in boundaries)
        speech_end = max(
            (float(ev["offset"]) + float(ev["duration"])) / 10_000_000.0
            for ev in boundaries
        )
        speech_start = max(0.0, min(speech_start, clip_duration * 0.25))
        speech_end = max(speech_start + 0.1, min(speech_end, clip_duration))
        return fallback_word_timings(text, speech_start, speech_end), False

    # Build initial per-word [t0, t1]
    word_times: list[tuple[float, float] | None] = []
    for b in buckets:
        if b:
            word_times.append((min(x[0] for x in b), max(x[1] for x in b)))
        else:
            word_times.append(None)

    # Interpolate any missing buckets using §4.1 weights between known anchors
    i = 0
    while i < n:
        if word_times[i] is not None:
            i += 1
            continue
        j = i
        while j < n and word_times[j] is None:
            j += 1
        left_t = word_times[i - 1][1] if i > 0 and word_times[i - 1] is not None else 0.0
        right_t = (
            word_times[j][0] if j < n and word_times[j] is not None else clip_duration
        )
        if right_t <= left_t:
            right_t = min(clip_duration, left_t + 0.08 * (j - i))
        sub_text = " ".join(text_words[i:j])
        sub_fb = fallback_word_timings(sub_text, left_t, right_t)
        for k, item in enumerate(sub_fb):
            word_times[i + k] = (item["t0"], item["t1"])
        i = j

    # Enforce monotonic bounds within [0, clip_duration]
    result: list[dict[str, Any]] = []
    prev_t0 = 0.0
    for idx, w in enumerate(text_words):
        t0, t1 = word_times[idx]  # type: ignore[misc]
        t0 = max(prev_t0, min(t0, clip_duration))
        t1 = max(t0 + 0.04, min(t1, clip_duration))
        if t1 <= t0:
            t1 = t0 + 0.04
        result.append({"w": w, "t0": round(t0, 3), "t1": round(t1, 3)})
        prev_t0 = t0

    return result, True


async def _synthesize_line(
    tts_text: str,
    voice: str,
    rate: str,
    pitch: str,
    out_mp3: Path,
) -> tuple[float, list[dict[str, Any]]]:
    """Synthesize a single narration line with edge-tts and return (duration_s, word_boundaries)."""
    boundaries: list[dict[str, Any]] = []
    audio_chunks: list[bytes] = []

    try:
        comm = edge_tts.Communicate(
            text=tts_text,
            voice=voice,
            rate=rate,
            pitch=pitch,
            boundary="WordBoundary",
        )
        async for chunk in comm.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                audio_chunks.append(chunk["data"])
            elif ctype == "WordBoundary":
                boundaries.append(chunk)
    except TypeError:
        # Fallback if edge-tts version does not accept boundary kwarg
        comm = edge_tts.Communicate(
            text=tts_text,
            voice=voice,
            rate=rate,
            pitch=pitch,
        )
        async for chunk in comm.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                audio_chunks.append(chunk["data"])
            elif ctype == "WordBoundary":
                boundaries.append(chunk)

    if not audio_chunks:
        raise RuntimeError(f"edge-tts returned no audio for text: {tts_text!r}")

    out_mp3.write_bytes(b"".join(audio_chunks))
    duration = float(MP3(str(out_mp3)).info.length)
    return duration, boundaries


def _measure_trimmed_end(
    clip_duration: float, words_local: list[dict[str, Any]]
) -> float:
    """
    edge-tts often appends ~0.25-0.45s of trailing silence after the last word.
    Trim cleanly to last word end + 0.08s (clamped to clip_duration) for crisp pacing.
    """
    if not words_local:
        return clip_duration
    last_t1 = max(w["t1"] for w in words_local)
    return min(clip_duration, max(last_t1 + 0.08, 0.15))


def _merge_audio_clips(
    ffmpeg_bin: str,
    placements: list[tuple[Path, float, float]],
    total_duration: float,
    out_audio_path: Path,
) -> None:
    """Mix all individual narration MP3 clips onto a silent track at exact episode timestamps."""
    out_audio_path.parent.mkdir(parents=True, exist_ok=True)

    cmd: list[str] = [
        ffmpeg_bin,
        "-y",
        "-loglevel",
        "error",
        "-f",
        "lavfi",
        "-i",
        f"anullsrc=r=44100:cl=stereo:d={total_duration:.3f}",
    ]

    filter_parts: list[str] = ["[0:a]aformat=sample_rates=44100:channel_layouts=stereo[base]"]
    mix_inputs: list[str] = ["[base]"]

    for idx, (clip_path, abs_start, trim_dur) in enumerate(placements, start=1):
        cmd.extend(["-i", str(clip_path)])
        delay_ms = max(0, int(round(abs_start * 1000.0)))
        fade_st = max(0.0, trim_dur - 0.03)
        trim_end = trim_dur + 0.04
        label = f"a{idx}"
        filter_parts.append(
            f"[{idx}:a]aformat=sample_rates=44100:channel_layouts=stereo,"
            f"atrim=0:{trim_end:.3f},asetpts=PTS-STARTPTS,"
            f"afade=t=out:st={fade_st:.3f}:d=0.05,"
            f"adelay={delay_ms}|{delay_ms}[{label}]"
        )
        mix_inputs.append(f"[{label}]")

    n_inputs = len(mix_inputs)
    filter_parts.append(
        "".join(mix_inputs)
        + f"amix=inputs={n_inputs}:duration=first:dropout_transition=0:normalize=0[outa]"
    )

    cmd.extend(
        [
            "-filter_complex",
            ";".join(filter_parts),
            "-map",
            "[outa]",
            "-t",
            f"{total_duration:.3f}",
            "-c:a",
            "libmp3lame",
            "-b:a",
            "192k",
            "-ar",
            "44100",
            "-ac",
            "2",
            str(out_audio_path),
        ]
    )

    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg audio merge failed:\n{proc.stderr}")


async def _generate_all_lines(
    storyboard: dict[str, Any], clips_dir: Path
) -> dict[str, dict[str, Any]]:
    """Synthesize every narration line sequentially (respecting edge-tts stability)."""
    voice_cfg = storyboard.get("voice") or {}
    voice = voice_cfg.get("voice") or "ko-KR-InJoonNeural"
    rate = voice_cfg.get("rate") or "+15%"
    pitch = voice_cfg.get("pitch") or "+0Hz"

    results: dict[str, dict[str, Any]] = {}
    for scene in storyboard["scenes"]:
        for line in scene["narration"]:
            line_id = line["id"]
            text = line["text"]
            tts_text = line.get("tts") or text
            if len(tts_text.split()) != len(text.split()):
                print(
                    f"[gen_audio] WARN: {line_id} tts word count ({len(tts_text.split())}) "
                    f"!= text word count ({len(text.split())}); falling back safely during alignment.",
                    file=sys.stderr,
                )
            clip_path = clips_dir / f"{line_id}.mp3"

            clip_dur, boundaries = await _synthesize_line(
                tts_text=tts_text,
                voice=voice,
                rate=rate,
                pitch=pitch,
                out_mp3=clip_path,
            )
            words_local, used_wb = align_word_boundaries(
                text=text,
                tts_text=tts_text,
                boundaries=boundaries,
                clip_duration=clip_dur,
            )
            effective_dur = _measure_trimmed_end(clip_dur, words_local)
            results[line_id] = {
                "path": clip_path,
                "clip_duration": clip_dur,
                "effective_duration": effective_dur,
                "words_local": words_local,
                "used_word_boundary": used_wb,
            }
    return results


def _recalculate_timings(
    storyboard: dict[str, Any], line_data: dict[str, dict[str, Any]]
) -> dict[str, Any]:
    """
    Recalculate narration[].start/end/words, scene.start/end, episode.duration
    strictly following design_spec.md v2.1 §6.4:
      - scene start delay (head) <= 0.10s (default 0.08s, min 0.05s)
      - inter-line gap <= 0.15s (default 0.11s, dramatic pause 0.15s, min 0.08s)
      - scene tail >= 0.15s (default 0.22s, last scene 0.35s)
      - keeps episode.duration within v2.1 target (32.0..38.0s, or 35.0..42.0s for v1.0)
        without ever violating head <= 0.10s or gap <= 0.15s.
    """
    resolved = copy.deepcopy(storyboard)
    scenes = resolved["scenes"]
    is_v1 = str(resolved.get("schema_version", "2.1")) == "1.0"
    min_target_dur = 35.0 if is_v1 else 32.0
    max_target_dur = 42.0 if is_v1 else 38.0

    min_head, default_head, max_head = 0.05, 0.08, 0.10
    min_gap, default_gap, max_gap = 0.08, 0.11, 0.15
    min_tail, default_tail, last_tail = 0.15, 0.22, 0.35

    scene_params: list[dict[str, Any]] = []
    for sc_idx, scene in enumerate(scenes):
        lines = scene["narration"]
        head = default_head
        gaps: list[float] = []
        for idx in range(1, len(lines)):
            orig_gap = float(lines[idx]["start"]) - float(lines[idx - 1]["end"])
            # Preserve intentional beat subtly while strictly capping <= 0.15s
            gaps.append(max_gap if orig_gap >= 0.22 else default_gap)
        tail = last_tail if sc_idx == len(scenes) - 1 else default_tail
        scene_params.append({"head": head, "gaps": gaps, "tail": tail})

    def compute_total(params_list: list[dict[str, Any]]) -> float:
        total = 0.0
        for sc, p in zip(scenes, params_list):
            t = p["head"]
            for idx, ln in enumerate(sc["narration"]):
                info = line_data[ln["id"]]
                t += info["effective_duration"]
                if idx < len(sc["narration"]) - 1:
                    t += p["gaps"][idx]
            t += p["tail"]
            total += t
        return total

    total_dur = compute_total(scene_params)

    # Gentle R1 adjustment without violating v2.1 head <= 0.10s and gap <= 0.15s
    if total_dur > max_target_dur - 0.15:
        excess = total_dur - (max_target_dur - 0.30)
        reducible = sum(
            max(0.0, p["head"] - min_head)
            + sum(max(0.0, g - min_gap) for g in p["gaps"])
            + max(0.0, p["tail"] - min_tail)
            for p in scene_params
        )
        if reducible > 0:
            ratio = min(1.0, excess / reducible)
            for p in scene_params:
                p["head"] = min(max_head, p["head"] - (p["head"] - min_head) * ratio)
                p["gaps"] = [
                    min(max_gap, g - (g - min_gap) * ratio) for g in p["gaps"]
                ]
                p["tail"] -= (p["tail"] - min_tail) * ratio
    elif total_dur < min_target_dur + 0.15 and scenes:
        deficit = (min_target_dur + 0.30) - total_dur
        n_sc = len(scene_params)
        for idx, p in enumerate(scene_params):
            share = (2.0 if idx == n_sc - 1 else 1.0) / (n_sc + 1.0)
            p["tail"] += deficit * share

    # Hard-enforce caps on head and gaps
    for p in scene_params:
        p["head"] = min(max_head, max(min_head, p["head"]))
        p["gaps"] = [min(max_gap, max(min_gap, g)) for g in p["gaps"]]

    # Apply final timings with strict R3 continuity
    ep_cursor = 0.0
    for sc, p in zip(scenes, scene_params):
        sc_start = round(ep_cursor, 3)
        t = round(p["head"], 3)
        for idx, ln in enumerate(sc["narration"]):
            info = line_data[ln["id"]]
            ln_start = round(t, 3)
            ln_end = round(ln_start + info["effective_duration"], 3)
            ln["start"] = ln_start
            ln["end"] = ln_end
            ln["words"] = [
                {
                    "w": w["w"],
                    "t0": round(ln_start + w["t0"], 3),
                    "t1": round(min(ln_end, ln_start + w["t1"]), 3),
                }
                for w in info["words_local"]
            ]
            # Ensure strictly positive duration for every word after clamping
            for w in ln["words"]:
                if w["t1"] <= w["t0"]:
                    w["t1"] = round(w["t0"] + 0.04, 3)
            if idx < len(sc["narration"]) - 1:
                t = ln_end + p["gaps"][idx]
            else:
                t = ln_end

        sc_len = round(t + p["tail"], 3)
        sc_end = round(sc_start + sc_len, 3)
        sc["start"] = sc_start
        sc["end"] = sc_end
        ep_cursor = sc_end

    resolved["episode"]["duration"] = round(ep_cursor, 3)
    if scenes:
        scenes[0]["start"] = 0.0
        scenes[-1]["end"] = resolved["episode"]["duration"]

    return resolved


def generate_audio_and_resolve(
    story_path: str | Path,
    out_json_path: str | Path,
    out_audio_path: str | Path,
    ffmpeg_bin: str | None = None,
    work_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Generate TTS audio, align WordBoundary timings, merge MP3, and write resolved JSON."""
    story_path = Path(story_path)
    out_json_path = Path(out_json_path)
    out_audio_path = Path(out_audio_path)

    with story_path.open("r", encoding="utf-8") as f:
        storyboard = json.load(f)

    ffmpeg_exe = ffmpeg_bin or find_ffmpeg_binary("ffmpeg")

    own_tmp = work_dir is None
    tmp_dir = Path(tempfile.mkdtemp(prefix="shorts_tts_")) if own_tmp else Path(work_dir)
    tmp_dir.mkdir(parents=True, exist_ok=True)

    try:
        line_data = asyncio.run(_generate_all_lines(storyboard, tmp_dir))

        wb_ok = sum(1 for v in line_data.values() if v["used_word_boundary"])
        print(
            f"[gen_audio] Synthesized {len(line_data)} lines "
            f"(WordBoundary matched: {wb_ok}/{len(line_data)})"
        )

        resolved = _recalculate_timings(storyboard, line_data)
        resolved["timing"] = {
            "mode": "tts",
            "audio": str(out_audio_path).replace("\\", "/"),
        }

        placements: list[tuple[Path, float, float]] = []
        for sc in resolved["scenes"]:
            for ln in sc["narration"]:
                abs_start = float(sc["start"]) + float(ln["start"])
                info = line_data[ln["id"]]
                placements.append((info["path"], abs_start, info["effective_duration"]))

        _merge_audio_clips(
            ffmpeg_bin=ffmpeg_exe,
            placements=placements,
            total_duration=float(resolved["episode"]["duration"]),
            out_audio_path=out_audio_path,
        )

        out_json_path.parent.mkdir(parents=True, exist_ok=True)
        with out_json_path.open("w", encoding="utf-8") as f:
            json.dump(resolved, f, ensure_ascii=False, indent=2)

        print(
            f"[gen_audio] Duration: {resolved['episode']['duration']:.3f}s | "
            f"Audio: {out_audio_path} | JSON: {out_json_path}"
        )
        return resolved
    finally:
        if own_tmp and tmp_dir.exists():
            shutil.rmtree(tmp_dir, ignore_errors=True)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate edge-tts audio and TTS-synced storyboard JSON."
    )
    parser.add_argument("--story", required=True, help="Input storyboard JSON path")
    parser.add_argument("--out-json", required=True, help="Output resolved JSON path")
    parser.add_argument("--out-audio", required=True, help="Output merged MP3 path")
    parser.add_argument("--ffmpeg", default=None, help="Optional ffmpeg binary path")
    args = parser.parse_args()

    generate_audio_and_resolve(
        story_path=args.story,
        out_json_path=args.out_json,
        out_audio_path=args.out_audio,
        ffmpeg_bin=args.ffmpeg,
    )


if __name__ == "__main__":
    main()
