"""Generate background music for a Liberty Lens video using Audiocraft MusicGen.

Reads the `## Music prompt` block from a <platform>.video-prompts.md file, generates
a WAV of the requested duration, writes it to <output_dir>/clips/<platform>/music.wav.

Usage:
    python scripts/generate_music.py \\
        --prompts <output_dir>/tiktok.video-prompts.md \\
        --output <output_dir>/clips/tiktok/music.wav \\
        --duration 48 \\
        [--model facebook/musicgen-small]

MusicGen-small produces up to ~30 s per call. For longer requested durations,
this script generates a single 30 s clip and loops/extends it via repeat-with-fade
inside ffmpeg downstream. Continuation-based extension is a v0.5 candidate.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from parse_prompts import parse  # local sibling import

DEFAULT_MODEL = "facebook/musicgen-small"
MUSICGEN_SINGLE_CALL_MAX_S = 30  # MusicGen architectural limit per call


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate background music with MusicGen")
    ap.add_argument("--prompts", type=Path, required=True, help="Path to the <platform>.video-prompts.md file")
    ap.add_argument("--output", type=Path, required=True, help="Output WAV path")
    ap.add_argument(
        "--duration",
        type=int,
        required=True,
        help="Total video duration in seconds (clips up to MusicGen's per-call max are generated; longer durations are looped downstream).",
    )
    ap.add_argument("--model", default=DEFAULT_MODEL, help=f"MusicGen model id (default: {DEFAULT_MODEL})")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    parsed = parse(args.prompts)
    if not parsed.music_prompt:
        print(
            f"No '## Music prompt' block in {args.prompts}; cannot generate music.",
            file=sys.stderr,
        )
        return 1

    gen_seconds = min(args.duration, MUSICGEN_SINGLE_CALL_MAX_S)
    print(
        f"Music prompt: {parsed.music_prompt[:120]}{'...' if len(parsed.music_prompt) > 120 else ''}",
        file=sys.stderr,
    )
    print(
        f"Requested video duration: {args.duration}s; "
        f"MusicGen will produce {gen_seconds}s; ffmpeg will loop downstream if shorter than video.",
        file=sys.stderr,
    )

    if args.dry_run:
        print(f"[dry-run] would write {args.output}")
        return 0

    try:
        from audiocraft.models import MusicGen
        from audiocraft.data.audio import audio_write
    except ImportError:
        print(
            "audiocraft not installed. Install with:\n"
            "  pip install audiocraft",
            file=sys.stderr,
        )
        return 2

    print(f"Loading MusicGen model: {args.model}", file=sys.stderr)
    model = MusicGen.get_pretrained(args.model)
    model.set_generation_params(duration=gen_seconds)

    print("Generating music...", file=sys.stderr)
    wav = model.generate([parsed.music_prompt])  # shape (1, channels, samples)
    wav_tensor = wav[0].cpu()

    args.output.parent.mkdir(parents=True, exist_ok=True)
    # audio_write expects a stem without extension and appends .wav
    stem = args.output.with_suffix("")
    audio_write(
        str(stem),
        wav_tensor,
        model.sample_rate,
        strategy="loudness",
        loudness_compressor=True,
    )
    print(f"wrote {args.output}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
