# Liberty Lens Plugin — v0.6.0 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:subagent-driven-development.

**Goal:** v0.6.0 replaces the two dependency-fragile audio backends with cleaner alternatives:

- **Narration:** Bark → `mlx-audio` + Kokoro. Native MLX, same author/ecosystem as `mlx-video`. Single install: `pip install mlx-audio`.
- **Music:** `audiocraft` → `transformers` MusicGen. Same MusicGen model weights, much cleaner dependency tree (no xformers/triton macOS pain). Single install: `pip install transformers torch scipy`.

The continuation + re-anchor + crossfade + fades algorithm from v0.5.0 stays. The audio device for MusicGen is MPS on Apple Silicon, falls back to CPU.

**Working directory:** `/Users/luizb/code/personal/liberty-lens` (git on `main`, last v0.5.0 commit `4e15859` and tag `v0.5.0`).

**Versioning:** v0.5.0 → v0.6.0 (additive replacement; CLI mostly compatible).

---

## Kokoro voice defaults by language

Per the mlx-audio README, Kokoro supports EN, JA, ZH, FR, ES, IT, PT, HI.

| BCP-47 prefix | Kokoro voice | lang_code |
|---|---|---|
| en (default → American) | `af_heart` | `English` |
| en-GB, en-AU | `bm_lewis` | `English` |
| ja | `jf_alpha` | `Japanese` |
| zh | `zf_xiaobei` | `Mandarin` |
| fr | `ff_siwis` | `French` |
| es | `ef_dora` | `Spanish` |
| it | `if_sara` | `Italian` |
| pt | `pf_dora` | `Brazilian Portuguese` |
| hi | `hf_alpha` | `Hindi` |
| **anything else** | `af_heart` | `English` (with stderr warning that Kokoro doesn't support this language; user should override) |

If a user needs a language Kokoro lacks (German, Korean, Russian, Arabic, etc.), the script will print a one-line note recommending `--model mlx-community/Chatterbox-fp16` (multilingual) or another mlx-audio model.

---

## Task 1: Rewrite `scripts/generate_narration.py` — mlx-audio + Kokoro

**Files:**
- Modify: `scripts/generate_narration.py` (wholesale rewrite)

### Step 1: Read current file

`Read` `scripts/generate_narration.py` so the working tree is in sync.

### Step 2: OVERWRITE with the v0.6.0 version

```python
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
```

### Step 3: Verify CLI

```
python3 scripts/generate_narration.py --help > /dev/null 2>&1 && echo OK-narration
```

Dry-run sanity check (uses the v0.5 fixture):

```
mkdir -p /tmp/v06
cat > /tmp/v06/sample.script.md <<'EOF'
Shot 1:
  Narration: "Hello from Liberty Lens."
  On-screen text: HELLO
  Direction: zoom

Shot 2:
  Narration: "This is shot two."
  On-screen text: TWO
  Direction: pan
EOF
python3 scripts/generate_narration.py --script /tmp/v06/sample.script.md --output-dir /tmp/v06/out --dry-run
```

Expected: two `[dry-run] Shot N` lines with proper text strings, and "Model: mlx-community/Kokoro-82M-bf16", "Voice: af_heart", "Lang code: English" reported.

Try a language-specific dry-run too:

```
python3 scripts/generate_narration.py --script /tmp/v06/sample.script.md --output-dir /tmp/v06/out --lang pt-BR --dry-run | head -3
```

Expected: "Voice: pf_dora", "Lang code: Brazilian Portuguese".

```
python3 scripts/generate_narration.py --script /tmp/v06/sample.script.md --output-dir /tmp/v06/out --lang de --dry-run 2>&1 | head -5
```

Expected: the Kokoro-unsupported-language note appears, with the English fallback voice.

### Step 4: Commit

```
git add scripts/generate_narration.py
git commit -m "feat(scripts): replace Bark with mlx-audio + Kokoro for narration"
```

---

## Task 2: Rewrite `scripts/generate_music.py`'s backend — transformers MusicGen

**Files:**
- Modify: `scripts/generate_music.py` (replace the audiocraft import + generation calls; keep the continuation/re-anchor/crossfade algorithm)

### Step 1: Read current file

`Read` `scripts/generate_music.py`.

### Step 2: Replace the audiocraft hot path

The structure of the file stays the same: argparse, `plan_segments`, `crossfade_concat`, `apply_fades`, the loop over segments, the trim-and-write tail. Only the model loading and generation calls change.

OLD section (inside `main()`):

```python
    try:
        import numpy as np  # noqa: F401  (used inside the helpers)
        import torch
        from audiocraft.models import MusicGen
        from scipy.io.wavfile import write as write_wav
    except ImportError:
        print(
            "Audiocraft + scipy + torch required. Install with:\n"
            "  pip install audiocraft scipy",
            file=sys.stderr,
        )
        return 2

    print(f"Loading MusicGen model: {args.model}", file=sys.stderr)
    model = MusicGen.get_pretrained(args.model)

    sr = model.sample_rate

    # Set initial seed for reproducibility.
    torch.manual_seed(args.seed)
    random.seed(args.seed)

    music: "np.ndarray | None" = None
    n_cont_so_far = 0

    for i, seg in enumerate(plan):
        kind = seg["kind"]
        print(
            f"--- Segment {i + 1}/{len(plan)} ({kind}) ---",
            file=sys.stderr,
        )
        model.set_generation_params(duration=SEGMENT_S)

        if kind == "initial":
            wav = model.generate([parsed.music_prompt])[0].cpu().numpy()
            segment_audio = wav  # 30 s
        elif kind == "reanchor":
            # Fresh generate with a different seed.
            torch.manual_seed(args.seed + i)
            wav = model.generate([parsed.music_prompt])[0].cpu().numpy()
            segment_audio = wav  # 30 s
        elif kind == "continuation":
            n_cont_so_far += 1
            assert music is not None
            seed_samples = args.overlap_seconds * sr
            seed_tensor = torch.from_numpy(music[..., -seed_samples:]).unsqueeze(0).to("cpu")
            full = model.generate_continuation(
                prompt=seed_tensor,
                prompt_sample_rate=sr,
                descriptions=[parsed.music_prompt],
            )[0].cpu().numpy()
            # Trim the leading overlap (the seed we already had).
            segment_audio = full[..., seed_samples:]
        else:
            raise AssertionError(f"unknown segment kind: {kind}")
```

NEW section (same place, same indentation):

```python
    try:
        import numpy as np  # noqa: F401  (used inside the helpers)
        import torch
        from scipy.io.wavfile import write as write_wav
        from transformers import AutoProcessor, MusicgenForConditionalGeneration
    except ImportError:
        print(
            "transformers + torch + scipy required. Install with:\n"
            "  pip install transformers torch scipy",
            file=sys.stderr,
        )
        return 2

    device = (
        "mps" if torch.backends.mps.is_available() else ("cuda" if torch.cuda.is_available() else "cpu")
    )
    print(f"Loading MusicGen model: {args.model} (device: {device})", file=sys.stderr)
    processor = AutoProcessor.from_pretrained(args.model)
    model = MusicgenForConditionalGeneration.from_pretrained(args.model).to(device)
    sr = int(model.config.audio_encoder.sampling_rate)

    # transformers MusicGen generates ~50 tokens per second of audio.
    TOKENS_PER_SECOND = 50

    # Set initial seed for reproducibility.
    torch.manual_seed(args.seed)
    random.seed(args.seed)

    def _generate_text(seconds: int) -> "np.ndarray":
        inputs = processor(
            text=[parsed.music_prompt],
            padding=True,
            return_tensors="pt",
        )
        inputs = {k: v.to(device) for k, v in inputs.items()}
        audio_values = model.generate(
            **inputs,
            do_sample=True,
            max_new_tokens=int(seconds * TOKENS_PER_SECOND),
        )
        # Shape: (batch, channels, samples). Take batch 0.
        return audio_values[0].cpu().numpy()

    def _generate_continuation(seed_audio: "np.ndarray", seconds: int) -> "np.ndarray":
        # seed_audio shape: (channels, samples) at `sr` Hz.
        # transformers expects (batch, channels, samples) or (channels, samples) depending on version.
        seed_tensor = torch.from_numpy(seed_audio).to(device)
        if seed_tensor.ndim == 2:
            seed_tensor = seed_tensor.unsqueeze(0)  # (1, channels, samples)
        inputs = processor(
            audio=seed_tensor.cpu().numpy(),
            sampling_rate=sr,
            text=[parsed.music_prompt],
            padding=True,
            return_tensors="pt",
        )
        inputs = {k: v.to(device) for k, v in inputs.items()}
        audio_values = model.generate(
            **inputs,
            do_sample=True,
            max_new_tokens=int(seconds * TOKENS_PER_SECOND),
        )
        # Output INCLUDES the seed audio at the start; caller trims it.
        return audio_values[0].cpu().numpy()

    music: "np.ndarray | None" = None
    n_cont_so_far = 0

    for i, seg in enumerate(plan):
        kind = seg["kind"]
        print(
            f"--- Segment {i + 1}/{len(plan)} ({kind}) ---",
            file=sys.stderr,
        )

        if kind == "initial":
            segment_audio = _generate_text(SEGMENT_S)
        elif kind == "reanchor":
            torch.manual_seed(args.seed + i)
            segment_audio = _generate_text(SEGMENT_S)
        elif kind == "continuation":
            n_cont_so_far += 1
            assert music is not None
            seed_samples = args.overlap_seconds * sr
            seed_audio = music[..., -seed_samples:]
            full = _generate_continuation(seed_audio, SEGMENT_S)
            # Trim the leading overlap (which is the seed we already have).
            if full.shape[-1] >= seed_samples:
                segment_audio = full[..., seed_samples:]
            else:
                # Defensive: if the model returned less than expected, take whatever new content exists.
                segment_audio = full
        else:
            raise AssertionError(f"unknown segment kind: {kind}")
```

The trim-to-target, fade, write-wav tail of `main()` is unchanged.

### Step 3: Verify CLI + dry-run plan

```
python3 scripts/generate_music.py --help > /dev/null 2>&1 && echo OK-music
```

Dry-run plans should still produce the same v0.5.0 segment counts (dry-run path doesn't load transformers):

```
python3 scripts/generate_music.py --prompts /tmp/v05-validate/tiktok.video-prompts.md --output /tmp/m48.wav --duration 48 --dry-run
python3 scripts/generate_music.py --prompts /tmp/v05-validate/tiktok.video-prompts.md --output /tmp/m180.wav --duration 180 --dry-run
```

Expected: same `Plan: 3 segments` and `Plan: 7 segments` outputs as v0.5.0.

### Step 4: Commit

```
git add scripts/generate_music.py
git commit -m "feat(scripts): swap Audiocraft for transformers MusicGen backend"
```

---

## Task 3: Update `liberty-lens-video` skill dependency check

**Files:**
- Modify: `skills/liberty-lens-video/SKILL.md`

### Step 1: Read the file

`Read` `skills/liberty-lens-video/SKILL.md`.

### Step 2: Replace the dependency-check block

Find Step 3 (Verify dependencies). OLD:

```markdown
### Step 3 — Verify dependencies
Use `Bash` to check:

```
which ffmpeg && python3 -c "import mlx_video" 2>&1 && python3 -c "from bark import generate_audio" 2>&1 && python3 -c "from audiocraft.models import MusicGen" 2>&1
```

- If `ffmpeg` is missing, tell the user `brew install ffmpeg` and stop.
- If `mlx-video` is missing, tell the user `pip install git+https://github.com/Blaizzy/mlx-video.git` and stop.
- If `bark` is missing, tell the user `pip install git+https://github.com/suno-ai/bark.git` and offer to render with `--no-narration` instead. Wait for the user's answer.
- If `audiocraft` is missing, tell the user `pip install audiocraft` and offer to render with `--no-music` instead. Wait for the user's answer.
```

NEW:

```markdown
### Step 3 — Verify dependencies
Use `Bash` to check each dependency separately so a single failure is identifiable:

```
which ffmpeg
python3 -c "import mlx_video" 2>&1
python3 -c "from mlx_audio.tts.utils import load_model" 2>&1
python3 -c "from transformers import MusicgenForConditionalGeneration" 2>&1
```

- If `ffmpeg` is missing, tell the user `brew install ffmpeg` and stop.
- If `mlx-video` is missing, tell the user `pip install git+https://github.com/Blaizzy/mlx-video.git` and stop.
- If `mlx-audio` is missing, tell the user `pip install mlx-audio` and offer to render with `--no-narration` instead. Wait for the user's answer.
- If `transformers` (or `torch`) is missing, tell the user `pip install transformers torch scipy` and offer to render with `--no-music` instead. Wait for the user's answer.
```

### Step 3: Verify

```
grep -c 'mlx_audio' skills/liberty-lens-video/SKILL.md
grep -c 'transformers' skills/liberty-lens-video/SKILL.md
grep -c 'bark' skills/liberty-lens-video/SKILL.md
grep -c 'audiocraft' skills/liberty-lens-video/SKILL.md
```

Expected: ≥ 1, ≥ 1, 0, 0.

### Step 4: Commit

```
git add skills/liberty-lens-video/SKILL.md
git commit -m "feat(skill): swap dep checks — mlx-audio for narration, transformers for music"
```

---

## Task 4: Update `scripts/README.md`

**Files:**
- Modify: `scripts/README.md`

### Step 1: Read the file

`Read` `scripts/README.md`.

### Step 2: Update the Requirements section

OLD bullets in `## Requirements`:

```
- `bark`: `pip install git+https://github.com/suno-ai/bark.git scipy`
- `audiocraft`: `pip install audiocraft`
```

NEW bullets (replacing both):

```
- `mlx-audio` (for narration): `pip install mlx-audio scipy`
- `transformers` + PyTorch (for music): `pip install transformers torch scipy`
```

### Step 3: Update the Workflow step 4 wording

Replace any reference to "Bark" in workflow / troubleshooting with "mlx-audio (Kokoro)". Replace any reference to "Audiocraft MusicGen" with "transformers MusicGen". (The model is the same; only the backend library changes.)

### Step 4: Replace the Bark voice-preset table

OLD section:

```
- Bark voice presets:

  | BCP-47 prefix | Preset |
  |---|---|
  | en | `v2/en_speaker_6` |
  | pt | `v2/pt_speaker_3` |
  | fr | `v2/fr_speaker_3` |
  | es | `v2/es_speaker_4` |
  | de | `v2/de_speaker_3` |
  | ja | `v2/ja_speaker_3` |
  | zh | `v2/zh_speaker_3` |
  | ko | `v2/ko_speaker_3` |
```

NEW section:

```
- Kokoro voice defaults (`generate_narration.py --voice` to override):

  | BCP-47 prefix | Voice | lang_code |
  |---|---|---|
  | en (default → American) | `af_heart` | English |
  | en-GB / en-AU / en-NZ / en-IE | `bm_lewis` | English |
  | ja | `jf_alpha` | Japanese |
  | zh | `zf_xiaobei` | Mandarin |
  | fr | `ff_siwis` | French |
  | es | `ef_dora` | Spanish |
  | it | `if_sara` | Italian |
  | pt | `pf_dora` | Brazilian Portuguese |
  | hi | `hf_alpha` | Hindi |

  Kokoro doesn't natively support DE / KO / RU / AR / NL / PL etc. For those, pass `--model` with another mlx-audio model — e.g. `mlx-community/chatterbox-fp16` (16 languages including DE, KO) or `mlx-community/Voxtral-4B-TTS-2603-mlx-bf16` (Mistral's 9-language TTS).
```

### Step 5: Update Troubleshooting

Replace the Bark/Audiocraft troubleshooting bullets:

OLD:

```
- **`No module named bark` / `from bark import ...`** — `pip install git+https://github.com/suno-ai/bark.git scipy`.
- **`No module named audiocraft`** — `pip install audiocraft`.
```

NEW:

```
- **`No module named mlx_audio`** — `pip install mlx-audio scipy`.
- **`No module named transformers` / `from transformers import ...`** — `pip install transformers torch scipy`.
- **MusicGen too slow / OOM on M-series** — try `--model facebook/musicgen-small` (default). For very large RAM, `facebook/musicgen-medium` is higher quality but ~3× slower per call.
```

### Step 6: Commit

```
git add scripts/README.md
git commit -m "docs(scripts): document mlx-audio + transformers as new audio backends"
```

---

## Task 5: CHANGELOG, version bump, README, tag

**Files:**
- Modify: `.claude-plugin/plugin.json`
- Modify: `.claude-plugin/marketplace.json`
- Modify: `CHANGELOG.md`
- Modify: `README.md`

### Step 1: Bump versions

- `.claude-plugin/plugin.json`: `"version": "0.5.0"` → `"version": "0.6.0"`
- `.claude-plugin/marketplace.json`: inner plugin `"version": "0.5.0"` → `"version": "0.6.0"`

### Step 2: Update `CHANGELOG.md`

Insert ABOVE the existing `## [0.5.0]` section:

```markdown
## [0.6.0] — 2026-05-17

### Changed
- **Narration backend swap: Bark → mlx-audio (Kokoro).** `scripts/generate_narration.py` now uses `mlx-audio` with the Kokoro-82M model by default. Native MLX (no PyTorch dependency for narration), single install: `pip install mlx-audio scipy`. Same author as `mlx-video`. Per-language voice mapping updated to Kokoro voices (see `scripts/README.md`).
- **Music backend swap: audiocraft → transformers.** `scripts/generate_music.py` now uses the `transformers` library's `MusicgenForConditionalGeneration` instead of `audiocraft.models.MusicGen`. Same MusicGen model weights, much cleaner dependency tree (no xformers/triton/macOS issues). Single install: `pip install transformers torch scipy`. Uses Apple Silicon MPS automatically.
- The continuation + re-anchor + crossfade + fades algorithm from v0.5.0 is preserved; only the underlying library calls change.
- `liberty-lens-video` skill's dependency check updated to look for `mlx_audio` and `transformers` instead of `bark` and `audiocraft`.

### Migration notes
- v0.5.0 → v0.6.0 only changes which Python packages must be installed for audio. CLI flags for `generate_narration.py` and `generate_music.py` are backward-compatible (same `--voice`, `--model`, `--duration`, `--seed`, etc.); the meaning of `--voice` changes from Bark presets (e.g. `v2/en_speaker_6`) to Kokoro voices (e.g. `af_heart`). Existing prompt/script files on disk work unchanged.
- If you previously installed `bark` or `audiocraft`, you can uninstall them — v0.6.0 ignores them entirely.
- For languages Kokoro doesn't natively support (DE, KO, RU, AR, NL, PL, etc.), pass `--model mlx-community/chatterbox-fp16` (16 languages) or another multilingual mlx-audio model.
```

### Step 3: Update `README.md`

In the "Narration and music." paragraph in the `## How to use` section, replace:

OLD:

```markdown
**Narration and music.** v0.4.0 adds [Bark](https://github.com/suno-ai/bark) for narration (read from the structured `Shot N: { Narration: ... }` fields in `.script.md`) and [Audiocraft MusicGen](https://github.com/facebookresearch/audiocraft) for background music (from the `## Music prompt` block in `.video-prompts.md`). Per-platform mix defaults: music at −10 dB for TikTok and Reels, −20 dB for YouTube. To render the full pipeline, ask Claude Code to run the new `liberty-lens-video` skill (it triggers on phrases like "render the videos", "make the actual videos"), or invoke `python scripts/generate_video.py --dir <output_dir> --platform tiktok` directly.
```

NEW:

```markdown
**Narration and music.** Narration uses [mlx-audio](https://github.com/Blaizzy/mlx-audio) with the Kokoro-82M model (single install: `pip install mlx-audio scipy`); per-language voice defaults are documented in [`scripts/README.md`](scripts/README.md). Background music uses [`transformers`'](https://github.com/huggingface/transformers) MusicGen wrapper (`pip install transformers torch scipy`) and is generated from the `## Music prompt` block in `.video-prompts.md`. Per-platform mix defaults: music at −10 dB for TikTok and Reels, −20 dB for YouTube. To render the full pipeline, ask Claude Code to run the `liberty-lens-video` skill (it triggers on phrases like "render the videos", "make the actual videos"), or invoke `python scripts/generate_video.py --dir <output_dir> --platform tiktok` directly.
```

### Step 4: Verify

```
python3 -m json.tool .claude-plugin/plugin.json | grep '"version"'
python3 -m json.tool .claude-plugin/marketplace.json | grep '"version"'
grep -q '## \[0.6.0\]' CHANGELOG.md && echo OK-changelog
grep -q 'mlx-audio' README.md && echo OK-readme
```

Expected: both `0.6.0`, both `OK-*`.

### Step 5: Commit + tag

```
git add .claude-plugin/plugin.json .claude-plugin/marketplace.json CHANGELOG.md README.md
git commit -m "chore: bump to v0.6.0 and document mlx-audio + transformers backends"
git tag -a v0.6.0 -m "v0.6.0 — mlx-audio (Kokoro) narration, transformers MusicGen"
```

Push when ready: `git push origin main && git push origin v0.6.0`.

---

## Manual smoke test (user)

1. **Dry-run a fixture.** From the project root:
   ```
   mkdir -p /tmp/v06
   cat > /tmp/v06/sample.script.md <<'EOF'
   Shot 1:
     Narration: "Hello from Liberty Lens v0.6.0."
     On-screen text: HELLO
     Direction: zoom
   EOF
   python3 scripts/generate_narration.py --script /tmp/v06/sample.script.md --output-dir /tmp/v06/out --dry-run
   ```
   Expect Model/Voice/Lang code lines + a `[dry-run] Shot 1` line.

2. **Install the new deps.**
   ```
   pip install mlx-audio scipy
   pip install transformers torch scipy
   ```

3. **Real narration generation.**
   ```
   python3 scripts/generate_narration.py --script /tmp/v06/sample.script.md --output-dir /tmp/v06/out
   ```
   Expect a real `/tmp/v06/out/shot-01.narration.wav` file. Listen — should be intelligible English speech.

4. **Real music generation (slow).**
   ```
   python3 scripts/generate_music.py --prompts /tmp/v05-validate/tiktok.video-prompts.md --output /tmp/m48.wav --duration 48
   ```
   First call downloads facebook/musicgen-small (~1.5 GB to the HuggingFace cache). ~2–4 minutes on M-series. Listen — should be a 48s coherent track with a soft fade-out near the end.

5. **End-to-end skill test.** Ask Claude Code "render the TikTok video for the Australian budget analysis". The `liberty-lens-video` skill should check deps, surface a duration estimate, and run the full pipeline.
