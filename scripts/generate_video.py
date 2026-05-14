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

    output_name = (
        f"{args.platform}.video.mp4"
        if not args.lang
        else f"{args.platform}.{args.lang}.video.mp4"
    )
    final_output = args.dir / output_name
    if args.dry_run:
        print(f"Dry run: would stitch {len(clip_paths)} clips → {final_output}", file=sys.stderr)
        return 0
    stitch_clips(clip_paths, final_output)
    print(f"Wrote {final_output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
