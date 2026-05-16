"""Generate per-shot narration WAVs from a Liberty Lens <platform>.script.md file using mlx-audio (Kokoro).

v0.6.0 — replaces Bark with mlx-audio + Kokoro. Same parser, same per-shot output filenames,
same per-language default-voice mapping (Kokoro voices instead of Bark presets).

Usage:
    python scripts/generate_narration.py \\
        --script <output_dir>/tiktok.script.md \\
        --output-dir <output_dir>/clips/tiktok \\
        [--lang en-AU] [--voice af_heart] [--model mlx-community/Kokoro-82M-bf16]

For each `Shot N:` block in the script, writes `<output_dir>/clips/<platform>/shot-NN.narration.wav`.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

from parse_script import parse  # local sibling import

DEFAULT_MODEL = "mlx-community/Kokoro-82M-bf16"
DEFAULT_SAMPLE_RATE = 24000  # Kokoro default; overridden if the model exposes a different rate.


@dataclass(frozen=True)
class VoiceMapping:
    voice: str
    lang_code: str


# Kokoro voice + lang_code defaults per BCP-47 language prefix.
LANG_TO_VOICE: dict[str, VoiceMapping] = {
    "en": VoiceMapping("af_heart", "English"),
    "ja": VoiceMapping("jf_alpha", "Japanese"),
    "zh": VoiceMapping("zf_xiaobei", "Mandarin"),
    "fr": VoiceMapping("ff_siwis", "French"),
    "es": VoiceMapping("ef_dora", "Spanish"),
    "it": VoiceMapping("if_sara", "Italian"),
    "pt": VoiceMapping("pf_dora", "Brazilian Portuguese"),
    "hi": VoiceMapping("hf_alpha", "Hindi"),
}
# Region-specific override: en-GB/en-AU prefer a British male voice.
EN_BRITISH_REGIONS = {"GB", "AU", "NZ", "IE"}
DEFAULT_MAPPING = VoiceMapping("af_heart", "English")


def mapping_for_lang(lang: str | None) -> VoiceMapping:
    if not lang:
        return DEFAULT_MAPPING
    parts = lang.split("-")
    prefix = parts[0].lower()
    region = parts[1].upper() if len(parts) > 1 else ""
    if prefix == "en" and region in EN_BRITISH_REGIONS:
        return VoiceMapping("bm_lewis", "English")
    return LANG_TO_VOICE.get(prefix, DEFAULT_MAPPING)


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate per-shot narration WAVs with mlx-audio (Kokoro)")
    ap.add_argument("--script", type=Path, required=True, help="Path to the <platform>.script.md file")
    ap.add_argument("--output-dir", type=Path, required=True, help="Directory to write shot-NN.narration.wav into")
    ap.add_argument("--lang", help="BCP-47 language tag (e.g. en-AU); used to pick a default voice + lang_code")
    ap.add_argument("--voice", help="Override the Kokoro voice (e.g. af_heart, bm_lewis, ff_siwis)")
    ap.add_argument("--lang-code", help="Override the Kokoro lang_code (e.g. English, Japanese, French)")
    ap.add_argument("--model", default=DEFAULT_MODEL, help=f"mlx-audio model id (default: {DEFAULT_MODEL})")
    ap.add_argument("--dry-run", action="store_true", help="Print plan, don't load mlx-audio or write files")
    args = ap.parse_args()

    default_mapping = mapping_for_lang(args.lang)
    voice = args.voice or default_mapping.voice
    lang_code = args.lang_code or default_mapping.lang_code

    if (
        args.lang
        and not args.voice
        and args.lang.split("-")[0].lower() not in LANG_TO_VOICE
        and args.lang.split("-")[0].lower() != "en"
    ):
        print(
            f"Note: Kokoro does not officially support `{args.lang}`. Falling back to English voice `{voice}`.\n"
            f"  For other languages, pass --model with a multilingual mlx-audio model "
            f"(e.g. `mlx-community/chatterbox-fp16` or `mlx-community/Voxtral-4B-TTS-2603-mlx-bf16`).",
            file=sys.stderr,
        )

    print(f"Model: {args.model}", file=sys.stderr)
    print(f"Voice: {voice}", file=sys.stderr)
    print(f"Lang code: {lang_code}", file=sys.stderr)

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

    try:
        import numpy as np
        from mlx_audio.tts.utils import load_model
        from scipy.io.wavfile import write as write_wav
    except ImportError:
        print(
            "mlx-audio + scipy required. Install with:\n"
            "  pip install mlx-audio scipy",
            file=sys.stderr,
        )
        return 2

    print(f"Loading mlx-audio model (first run downloads weights)...", file=sys.stderr)
    model = load_model(args.model)
    sample_rate = getattr(model, "sample_rate", DEFAULT_SAMPLE_RATE)

    for shot in shots:
        if not shot.narration:
            print(f"Shot {shot.number}: empty Narration field, skipping", file=sys.stderr)
            continue
        print(
            f"Shot {shot.number}: synthesising {len(shot.narration)} chars...",
            file=sys.stderr,
        )
        audio_segments: list = []
        try:
            for result in model.generate(
                shot.narration,
                voice=voice,
                lang_code=lang_code,
            ):
                audio_segments.append(np.asarray(result.audio))
        except TypeError:
            # Some mlx-audio models accept different kwargs; fall back to positional/text-only.
            for result in model.generate(shot.narration):
                audio_segments.append(np.asarray(result.audio))

        if not audio_segments:
            print(f"Shot {shot.number}: model returned no audio; skipping", file=sys.stderr)
            continue

        audio = np.concatenate(audio_segments, axis=-1)
        # Normalise to float32 in [-1, 1] for scipy.io.wavfile.
        if audio.dtype != np.float32:
            audio = audio.astype(np.float32)
        peak = float(np.max(np.abs(audio))) if audio.size else 0.0
        if peak > 1.0:
            audio = audio / peak

        out_path = args.output_dir / f"shot-{shot.number:02d}.narration.wav"
        write_wav(str(out_path), int(sample_rate), audio)
        print(f"  wrote {out_path}", file=sys.stderr)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
