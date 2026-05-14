"""Generate a full Liberty Lens video by:
  1. Parsing the appropriate <platform>.video-prompts.md file.
  2. Calling generate_clip.py for each shot.
  3. Stitching the clips together with ffmpeg.

Usage:
    python scripts/generate_video.py \
        --dir liberty-lens-output/australia--2026-27-federal-budget--2026-05-15 \
        --platform tiktok
    # → produces tiktok.video.mp4 in the same directory

Optional flags pass through to generate_clip.py (--backend, --seed, etc.).
"""

from __future__ import annotations

import argparse
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

from parse_prompts import parse  # local sibling import

PLATFORM_ASPECT = {
    "tiktok": "9:16",
    "instagram-reel": "9:16",
    "youtube": "16:9",
}

PLATFORM_PROMPTS_FILENAME = {
    "tiktok": "tiktok.video-prompts.md",
    "instagram-reel": "instagram.reel.video-prompts.md",
    "youtube": "youtube.video-prompts.md",
}

PLATFORM_MUSIC_DB = {
    "tiktok": -10.0,
    "instagram-reel": -10.0,
    "youtube": -20.0,
}
SHOT_DURATION_S = 8


def db_to_amplitude(db: float) -> float:
    """Convert dB (negative = quieter) to a linear amplitude multiplier for ffmpeg's `volume` filter."""
    return 10 ** (db / 20.0)


def find_prompts_file(dir_path: Path, platform: str, lang: str | None) -> Path:
    """Find the prompts file, allowing for a BCP-47 language infix."""
    base = PLATFORM_PROMPTS_FILENAME[platform]
    candidates = [base]
    if lang:
        # e.g. tiktok.video-prompts.md → tiktok.fr-CA.video-prompts.md
        stem, _, ext = base.partition(".")
        if platform == "instagram-reel":
            # instagram.reel.video-prompts.md → instagram.fr-CA.reel.video-prompts.md
            head, _, tail = base.partition(".reel.")
            candidates.insert(0, f"{head}.{lang}.reel.{tail}")
        else:
            # tiktok.video-prompts.md → tiktok.fr-CA.video-prompts.md
            candidates.insert(0, f"{stem}.{lang}.{base[len(stem) + 1:]}")
    for name in candidates:
        path = dir_path / name
        if path.exists():
            return path
    raise FileNotFoundError(
        f"None of {candidates} found in {dir_path}. "
        "Did the content skill run for this platform?"
    )


def stitch_clips(clips: list[Path], output: Path) -> None:
    """Concatenate clips with ffmpeg's concat demuxer (lossless, same-codec required)."""
    if not shutil.which("ffmpeg"):
        raise SystemExit("ffmpeg not on PATH — install with `brew install ffmpeg`")
    list_file = output.with_suffix(".concat.txt")
    with list_file.open("w", encoding="utf-8") as f:
        for clip in clips:
            # ffmpeg's concat list format requires the `file ` prefix and quoted path.
            f.write(f"file '{clip.resolve()}'\n")
    cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(list_file),
        "-c",
        "copy",
        str(output),
    ]
    print(f"Running: {shlex.join(cmd)}", file=sys.stderr)
    subprocess.run(cmd, check=True)
    list_file.unlink()


def concat_narration(narration_dir: Path, num_shots: int, output: Path) -> None:
    """Concatenate per-shot narration WAVs into one track aligned to shot timings.

    Each shot is `SHOT_DURATION_S` seconds. If a narration shot's WAV is shorter,
    pad with silence; if longer, ffmpeg will truncate at the next shot boundary
    via the silence-padded approach below.
    """
    if not shutil.which("ffmpeg"):
        raise SystemExit("ffmpeg not on PATH — install with `brew install ffmpeg`")

    inputs: list[str] = []
    filter_parts: list[str] = []
    for i in range(1, num_shots + 1):
        narration_path = narration_dir / f"shot-{i:02d}.narration.wav"
        if narration_path.exists():
            inputs.extend(["-i", str(narration_path)])
            # Pad each narration WAV out to SHOT_DURATION_S so timing stays aligned.
            filter_parts.append(
                f"[{len(inputs) // 2 - 1}:a]apad=whole_dur={SHOT_DURATION_S}[a{i}]"
            )
        else:
            # Insert pure silence for this shot's slot.
            filter_parts.append(
                f"anullsrc=channel_layout=stereo:sample_rate=24000,atrim=0:{SHOT_DURATION_S},asetpts=N/SR/TB[a{i}]"
            )
    concat_inputs = "".join(f"[a{i}]" for i in range(1, num_shots + 1))
    filter_parts.append(f"{concat_inputs}concat=n={num_shots}:v=0:a=1[out]")

    cmd = ["ffmpeg", "-y", *inputs, "-filter_complex", ";".join(filter_parts), "-map", "[out]", str(output)]
    print(f"Running: {shlex.join(cmd)}", file=sys.stderr)
    subprocess.run(cmd, check=True)


def loop_music(music_in: Path, target_duration_s: int, output: Path) -> None:
    """Loop the music track to cover the target duration (no-op if already long enough)."""
    cmd = [
        "ffmpeg",
        "-y",
        "-stream_loop",
        "-1",
        "-i",
        str(music_in),
        "-t",
        str(target_duration_s),
        "-c",
        "copy",
        str(output),
    ]
    print(f"Running: {shlex.join(cmd)}", file=sys.stderr)
    subprocess.run(cmd, check=True)


def mux_av(*, silent_video: Path, narration: Path | None, music: Path | None, music_db: float, output: Path) -> None:
    """Combine silent video with narration and music tracks."""
    cmd = ["ffmpeg", "-y", "-i", str(silent_video)]
    inputs_used = 1
    filter_parts: list[str] = []
    audio_labels: list[str] = []

    if narration:
        cmd.extend(["-i", str(narration)])
        filter_parts.append(f"[{inputs_used}:a]volume=0dB[narration]")
        audio_labels.append("[narration]")
        inputs_used += 1

    if music:
        cmd.extend(["-i", str(music)])
        amplitude = db_to_amplitude(music_db)
        filter_parts.append(f"[{inputs_used}:a]volume={amplitude:.6f}[music]")
        audio_labels.append("[music]")
        inputs_used += 1

    if audio_labels:
        filter_parts.append(
            f"{''.join(audio_labels)}amix=inputs={len(audio_labels)}:duration=longest:dropout_transition=0[aout]"
        )
        cmd.extend(["-filter_complex", ";".join(filter_parts), "-map", "0:v", "-map", "[aout]"])
    else:
        cmd.extend(["-map", "0:v", "-an"])  # no audio

    cmd.extend(["-c:v", "copy", "-c:a", "aac", "-b:a", "192k", str(output)])
    print(f"Running: {shlex.join(cmd)}", file=sys.stderr)
    subprocess.run(cmd, check=True)


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate and stitch a Liberty Lens video")
    ap.add_argument("--dir", type=Path, required=True, help="The liberty-lens-output/<slug>/ directory")
    ap.add_argument("--platform", required=True, choices=sorted(PLATFORM_PROMPTS_FILENAME.keys()))
    ap.add_argument("--lang", help="BCP-47 language suffix (e.g., fr-CA); omit for default-language file")

    ap.add_argument("--backend", choices=("ltx-2", "wan-2"), default="ltx-2")
    ap.add_argument("--seed-base", type=int, default=42, help="Per-shot seed = seed-base + shot.number")
    ap.add_argument("--dry-run", action="store_true")

    # Pass-through Wan flags
    ap.add_argument("--wan-model-dir", type=Path)
    ap.add_argument("--wan-steps", type=int)
    ap.add_argument("--wan-guide-scale")

    # Pass-through LTX flags
    ap.add_argument("--ltx-pipeline")
    ap.add_argument("--ltx-model-repo")

    ap.add_argument("--no-narration", action="store_true", help="Skip Bark narration generation")
    ap.add_argument("--no-music", action="store_true", help="Skip MusicGen music generation")
    ap.add_argument("--voice-preset", help="Override Bark voice preset (e.g. v2/en_speaker_6)")
    ap.add_argument("--music-model", default="facebook/musicgen-small", help="MusicGen model id")
    ap.add_argument(
        "--music-volume",
        type=float,
        help="Music level in dB relative to narration (negative = quieter). "
        "If omitted, uses the per-platform default.",
    )

    args = ap.parse_args()

    if not args.dir.is_dir():
        print(f"{args.dir} is not a directory", file=sys.stderr)
        return 2

    prompts_path = find_prompts_file(args.dir, args.platform, args.lang)
    print(f"Parsing prompts from {prompts_path}", file=sys.stderr)
    parsed = parse(prompts_path)

    aspect = PLATFORM_ASPECT[args.platform]

    clip_dir = args.dir / "clips" / args.platform
    clip_dir.mkdir(parents=True, exist_ok=True)
    clip_paths: list[Path] = []

    here = Path(__file__).resolve().parent
    generate_clip = here / "generate_clip.py"

    for shot in parsed.shots:
        clip_path = clip_dir / f"shot-{shot.number:02d}.mp4"
        clip_paths.append(clip_path)
        cmd = [
            sys.executable,
            str(generate_clip),
            "--prompt",
            shot.prompt,
            "--master-prompt",
            parsed.master_prompt,
            "--aspect",
            aspect,
            "--output",
            str(clip_path),
            "--backend",
            args.backend,
            "--seed",
            str(args.seed_base + shot.number),
        ]
        for flag, val in [
            ("--wan-model-dir", args.wan_model_dir),
            ("--wan-steps", args.wan_steps),
            ("--wan-guide-scale", args.wan_guide_scale),
            ("--ltx-pipeline", args.ltx_pipeline),
            ("--ltx-model-repo", args.ltx_model_repo),
        ]:
            if val is not None:
                cmd.extend([flag, str(val)])
        if args.dry_run:
            cmd.append("--dry-run")

        print(f"--- Shot {shot.number} ({shot.time_range}) ---", file=sys.stderr)
        result = subprocess.run(cmd, check=False)
        if result.returncode != 0:
            print(f"Shot {shot.number} failed (exit {result.returncode}); stopping.", file=sys.stderr)
            return result.returncode

    total_duration_s = SHOT_DURATION_S * len(parsed.shots)
    silent_output = (
        args.dir / (f"{args.platform}.video.no-audio.mp4" if not args.lang else f"{args.platform}.{args.lang}.video.no-audio.mp4")
    )

    # Stitch silent clips first.
    if args.dry_run:
        print(f"Dry run: would stitch {len(clip_paths)} clips → {silent_output}", file=sys.stderr)
    else:
        stitch_clips(clip_paths, silent_output)

    # Narration step.
    narration_track: Path | None = None
    if not args.no_narration:
        script_filename = (
            f"{args.platform}.script.md" if not args.lang else f"{args.platform}.{args.lang}.script.md"
        )
        if args.platform == "instagram-reel":
            # Reel script is at instagram[.<lang>].reel.script.md, not instagram-reel.script.md
            script_filename = (
                "instagram.reel.script.md"
                if not args.lang
                else f"instagram.{args.lang}.reel.script.md"
            )
        script_path = args.dir / script_filename
        if not script_path.exists():
            print(f"Script not found at {script_path}; skipping narration.", file=sys.stderr)
        else:
            narration_dir = clip_dir / "narration"
            narration_dir.mkdir(parents=True, exist_ok=True)
            narr_cmd = [
                sys.executable,
                str(here / "generate_narration.py"),
                "--script",
                str(script_path),
                "--output-dir",
                str(narration_dir),
            ]
            if args.lang:
                narr_cmd.extend(["--lang", args.lang])
            if args.voice_preset:
                narr_cmd.extend(["--voice-preset", args.voice_preset])
            if args.dry_run:
                narr_cmd.append("--dry-run")
            print("--- Narration ---", file=sys.stderr)
            result = subprocess.run(narr_cmd, check=False)
            if result.returncode != 0:
                print(f"Narration step failed (exit {result.returncode}); continuing without narration.", file=sys.stderr)
            else:
                narration_track = clip_dir / "narration.full.wav"
                if not args.dry_run:
                    concat_narration(narration_dir, len(parsed.shots), narration_track)

    # Music step.
    music_track: Path | None = None
    if not args.no_music:
        music_raw = clip_dir / "music.raw.wav"
        music_cmd = [
            sys.executable,
            str(here / "generate_music.py"),
            "--prompts",
            str(prompts_path),
            "--output",
            str(music_raw),
            "--duration",
            str(total_duration_s),
            "--model",
            args.music_model,
        ]
        if args.dry_run:
            music_cmd.append("--dry-run")
        print("--- Music ---", file=sys.stderr)
        result = subprocess.run(music_cmd, check=False)
        if result.returncode != 0:
            print(f"Music step failed (exit {result.returncode}); continuing without music.", file=sys.stderr)
        elif not args.dry_run and music_raw.exists():
            music_track = clip_dir / "music.full.wav"
            loop_music(music_raw, total_duration_s, music_track)

    # Final mux.
    output_name = (
        f"{args.platform}.video.mp4"
        if not args.lang
        else f"{args.platform}.{args.lang}.video.mp4"
    )
    final_output = args.dir / output_name

    if args.dry_run:
        print(
            f"Dry run: would mux silent={silent_output}, narration={narration_track}, music={music_track} → {final_output}",
            file=sys.stderr,
        )
        return 0

    music_db = (
        args.music_volume
        if args.music_volume is not None
        else PLATFORM_MUSIC_DB.get(args.platform, -18.0)
    )
    mux_av(
        silent_video=silent_output,
        narration=narration_track,
        music=music_track,
        music_db=music_db,
        output=final_output,
    )
    print(f"Wrote {final_output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
