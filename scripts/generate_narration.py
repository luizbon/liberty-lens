"""Generate per-shot narration WAVs from a Liberty Lens <platform>.script.md file using Bark.

Usage:
    python scripts/generate_narration.py \\
        --script <output_dir>/tiktok.script.md \\
        --output-dir <output_dir>/clips/tiktok \\
        [--lang en-AU] [--voice-preset v2/en_speaker_6]

For each `Shot N:` block in the script, writes `<output_dir>/clips/<platform>/shot-NN.narration.wav`.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from parse_script import parse  # local sibling import

LANG_TO_PRESET: dict[str, str] = {
    "en": "v2/en_speaker_6",
    "pt": "v2/pt_speaker_3",
    "fr": "v2/fr_speaker_3",
    "es": "v2/es_speaker_4",
    "de": "v2/de_speaker_3",
    "ja": "v2/ja_speaker_3",
    "zh": "v2/zh_speaker_3",
    "ko": "v2/ko_speaker_3",
}
DEFAULT_PRESET = "v2/en_speaker_6"


def preset_for_lang(lang: str | None) -> str:
    if not lang:
        return DEFAULT_PRESET
    prefix = lang.split("-", 1)[0].lower()
    return LANG_TO_PRESET.get(prefix, DEFAULT_PRESET)


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate per-shot narration WAVs with Bark")
    ap.add_argument("--script", type=Path, required=True, help="Path to the <platform>.script.md file")
    ap.add_argument("--output-dir", type=Path, required=True, help="Directory to write shot-NN.narration.wav into")
    ap.add_argument("--lang", help="BCP-47 language tag (e.g. en-AU); used to pick a default Bark voice preset")
    ap.add_argument("--voice-preset", help="Override the Bark voice preset (e.g. v2/en_speaker_6)")
    ap.add_argument("--dry-run", action="store_true", help="Print plan, don't load Bark or write files")
    args = ap.parse_args()

    preset = args.voice_preset or preset_for_lang(args.lang)
    print(f"Voice preset: {preset}", file=sys.stderr)

    shots = parse(args.script)
    if not shots:
        print(f"No shots found in {args.script}", file=sys.stderr)
        return 1

    args.output_dir.mkdir(parents=True, exist_ok=True)

    if args.dry_run:
        for shot in shots:
            path = args.output_dir / f"shot-{shot.number:02d}.narration.wav"
            print(f"[dry-run] Shot {shot.number}: would synth {len(shot.narration)} chars → {path}")
            print(f"  Text: {shot.narration!r}")
        return 0

    # Lazy import — Bark loads several large models on first use.
    try:
        from bark import SAMPLE_RATE, generate_audio, preload_models
        from scipy.io.wavfile import write as write_wav
    except ImportError as exc:
        print(
            "Bark or scipy not installed. Install with:\n"
            "  pip install git+https://github.com/suno-ai/bark.git scipy",
            file=sys.stderr,
        )
        return 2

    print("Preloading Bark models (first run downloads several GB)...", file=sys.stderr)
    preload_models()

    for shot in shots:
        if not shot.narration:
            print(f"Shot {shot.number}: empty Narration field, skipping", file=sys.stderr)
            continue
        print(f"Shot {shot.number}: synthesising {len(shot.narration)} chars...", file=sys.stderr)
        audio_array = generate_audio(shot.narration, history_prompt=preset)
        out_path = args.output_dir / f"shot-{shot.number:02d}.narration.wav"
        write_wav(str(out_path), SAMPLE_RATE, audio_array)
        print(f"  wrote {out_path}", file=sys.stderr)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
