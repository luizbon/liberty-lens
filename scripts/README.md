# Liberty Lens — Video Generation Scripts

These scripts turn the `.video-prompts.md` and `.script.md` files saved under `liberty-lens-output/<slug>/` into real `.mp4` videos with AI-generated narration and music. They run locally on Apple Silicon using [`mlx-video`](https://github.com/Blaizzy/mlx-video) for visuals, [`mlx-audio`](https://github.com/Blaizzy/mlx-audio) (Kokoro) for narration, and [`transformers`](https://github.com/huggingface/transformers) MusicGen for music. The plugin itself never runs these scripts. They are user-initiated.

Easier path: install everything and ask Claude Code to run them via the `liberty-lens-video` skill — it auto-detects renderable platforms and orchestrates the renders for you.

## Requirements

- macOS with Apple Silicon (M-series).
- Python ≥ 3.11.
- `ffmpeg`: `brew install ffmpeg`.
- `ltx-2-mlx` (for video clips): clone `github.com/dgrauet/ltx-2-mlx` and run `uv sync --all-extras` (or `pip install -e .`). Installs the `ltx-2-mlx` CLI. Default model `dgrauet/ltx-2.3-mlx-q4` (q4 quantized LTX-2.3, ~55 GB full repo, fits 36 GB Macs comfortably at runtime). Higher-quality alternatives: `dgrauet/ltx-2.3-mlx-q8` (needs `--ltx-low-ram` on 16–32 GB) or `dgrauet/ltx-2.3-mlx` (bf16, ~21 GB, needs `--ltx-low-ram` on 32 GB).
- `mlx-audio` (for narration): `pip install mlx-audio scipy`
- `transformers` + PyTorch (for music): `pip install transformers torch scipy`

### Make `ltx-2-mlx` visible to the plugin

The `ltx-2-mlx` binary lives inside the dgrauet repo's venv (`~/code/.../ltx-2-mlx/.venv/bin/ltx-2-mlx`). The plugin's `generate_clip.py` invokes it as a bare command, so it must be on PATH. Easiest fix: symlink into a directory that's already on PATH:

```
ln -s ~/code/<your-clone>/ltx-2-mlx/.venv/bin/ltx-2-mlx ~/.local/bin/ltx-2-mlx
# Verify:
which ltx-2-mlx
```

Alternatively, run `source ~/code/<your-clone>/ltx-2-mlx/.venv/bin/activate` before each Liberty Lens render session.

### First-run downloads (HuggingFace cache)

The first `generate_clip.py` invocation pulls two things from HuggingFace into `~/.cache/huggingface/hub/`:

| Component | Size | Notes |
|---|---|---|
| `dgrauet/ltx-2.3-mlx-q4` | ~55 GB | the LTX-2.3 model itself (transformer + VAE + connector + audio decoder) |
| `mlx-community/gemma-3-12b-it-4bit` | ~7 GB | text encoder (Gemma 3, q4); `ltx-2-mlx generate` defaults to this and pulls it implicitly |

Total: ~62 GB. Subsequent runs reuse the cache.

First-time runs of `mlx-audio` (Kokoro) and `transformers` MusicGen also download multi-GB model weights on demand.

## Workflow

After Liberty Lens has saved an analysis and per-platform content files under e.g. `liberty-lens-output/australia--2026-27-federal-budget--2026-05-15/`:

```
python scripts/generate_video.py \
    --dir liberty-lens-output/australia--2026-27-federal-budget--2026-05-15 \
    --platform tiktok
```

This will:

1. Parse `tiktok.video-prompts.md` and `tiktok.script.md`.
2. Generate one 8-second silent clip per shot using `ltx-2-mlx` (default backend; dgrauet LTX-2.3 q4 distilled pipeline).
3. Stitch the silent clips into `<platform>.video.no-audio.mp4`.
4. Generate per-shot narration WAVs with mlx-audio (Kokoro), aligned to shot start times.
5. Generate one music WAV with transformers MusicGen, chaining continuation calls so the WAV matches the exact video duration (no looping). Periodic re-anchoring + crossfades keep long tracks coherent.
6. Mix silent video + narration (0 dB) + music (platform-specific dB) with `ffmpeg` into `tiktok.video.mp4` in the same directory.

`--platform` accepts `tiktok`, `instagram-reel`, `youtube`.

### Per-platform mix defaults

| Platform | Music level | Narration |
|---|---|---|
| tiktok | −10 dB | 0 dB |
| instagram-reel | −10 dB | 0 dB |
| youtube | −20 dB | 0 dB |

Override per-render with `--music-volume DB` (negative dB = quieter).

### Music continuation (v0.5.0+)

For videos longer than 30 s, `generate_music.py` chains transformers MusicGen continuation calls (audio-conditioned `model.generate`) to extend the track without seams. Each call adds ~25 s of new audio (the 30 s output minus a 5 s seed overlap from the previous segment). Every 6 continuation calls, a fresh re-anchor generation (different seed, same text prompt) is mixed in with a longer crossfade to prevent long-form drift.

Tunables (passed to `generate_music.py` directly, not exposed at the `generate_video.py` level by default):

| Flag | Default | Meaning |
|---|---|---|
| `--overlap-seconds` | 5 | Seed audio length for each continuation. |
| `--crossfade-ms` | 50 | Crossfade at continuation boundaries. |
| `--re-anchor-crossfade-ms` | 500 | Crossfade at re-anchor boundaries. |
| `--re-anchor-every` | 6 | Re-anchor (fresh generation) every N continuation calls; 0 disables. |
| `--fade-in-seconds` | 0.5 | Fade-in at the start of the track. |
| `--fade-out-seconds` | 1.5 | Fade-out at the end of the track. |
| `--seed` | 42 | Random seed; re-anchors use `seed + segment_index`. |

Render cost: ~30–90 s per MusicGen call on M-series. Plan ahead for long YouTube videos.

### Non-default language

```
python scripts/generate_video.py \
    --dir liberty-lens-output/canada--carbon-tax--2026-05-15 \
    --platform tiktok \
    --lang fr-CA
```

mlx-audio (Kokoro) picks a voice matching the language prefix; override with `--voice af_heart` (or any Kokoro voice — see table below).

### Skip parts of the pipeline

- `--no-narration` — skip mlx-audio entirely (silent + music only).
- `--no-music` — skip MusicGen entirely (silent + narration only).
- Pass both for a silent video.

### Wan2.2 backend (higher quality visuals, slower, needs converted weights)

```
python scripts/generate_video.py \
    --dir <output_dir> \
    --platform tiktok \
    --backend wan-2 \
    --wan-model-dir /path/to/Wan2.2-T2V-A14B-MLX
```

### Dry run

```
python scripts/generate_video.py --dir <output_dir> --platform tiktok --dry-run
```

Prints the planned commands for each step without invoking the heavy AI tools.

## Defaults

- Frames per clip: 193 (8 seconds at 24 fps, 4n+1 form).
- Resolution: 9:16 = 576×1024 (TikTok / Reel), 16:9 = 1024×576 (YouTube).
- Backend: `ltx-2` distilled (fastest).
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

- MusicGen model: `facebook/musicgen-small` (~1 GB).
- Seed: `--seed-base 42` + shot number per shot, for reproducible visuals.

## Scripts

- `parse_prompts.py` — parser for `.video-prompts.md` (header, master prompt, music prompt, shots).
- `parse_script.py` — parser for `.script.md` (per-shot Narration / On-screen text / Direction).
- `generate_clip.py` — single `mlx-video` call (LTX-2 or Wan2.2).
- `generate_narration.py` — mlx-audio (Kokoro) TTS wrapper, one WAV per shot.
- `generate_music.py` — transformers MusicGen wrapper, one WAV for the whole video.
- `generate_video.py` — orchestrates everything plus `ffmpeg` muxing.

## Troubleshooting

- **`No module named mlx_video`** — `pip install git+https://github.com/Blaizzy/mlx-video.git`.
- **`No module named mlx_audio`** — `pip install mlx-audio scipy`.
- **`No module named transformers` / `from transformers import ...`** — `pip install transformers torch scipy`.
- **MusicGen too slow / OOM on M-series** — try `--model facebook/musicgen-small` (default). For very large RAM, `facebook/musicgen-medium` is higher quality but ~3× slower per call.
- **`ffmpeg not on PATH`** — `brew install ffmpeg`.
- **Out of memory** — `--backend ltx-2` and `--music-model facebook/musicgen-small` (defaults). The dev pipelines and Wan2.2 require significantly more memory.
- **Narration is too long for an 8 s clip** — the agent's per-shot Narration field is the lever; trim spoken text in the saved `.script.md` and re-run.
- **Music sounds wrong** — edit the `## Music prompt` block in `.video-prompts.md` and re-run. The block is one paragraph for MusicGen.
- **`liberty-lens-video` skill not firing** — that's intentional: it only fires on an explicit request to render the actual videos (not on the content offer).
