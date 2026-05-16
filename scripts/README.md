# Liberty Lens — Video Generation Scripts

These scripts turn the `.video-prompts.md` and `.script.md` files saved under `liberty-lens-output/<slug>/` into real `.mp4` videos with AI-generated narration and music. They run locally on Apple Silicon using [`mlx-video`](https://github.com/Blaizzy/mlx-video) for visuals, [Bark](https://github.com/suno-ai/bark) for narration, and [Audiocraft MusicGen](https://github.com/facebookresearch/audiocraft) for music. The plugin itself never runs these scripts. They are user-initiated.

Easier path: install everything and ask Claude Code to run them via the `liberty-lens-video` skill — it auto-detects renderable platforms and orchestrates the renders for you.

## Requirements

- macOS with Apple Silicon (M-series).
- Python ≥ 3.11.
- `ffmpeg`: `brew install ffmpeg`.
- `mlx-video`: `pip install git+https://github.com/Blaizzy/mlx-video.git`
- `bark`: `pip install git+https://github.com/suno-ai/bark.git scipy`
- `audiocraft`: `pip install audiocraft`

First-time runs of `bark` and `audiocraft` download multi-GB model weights to the HuggingFace cache.

## Workflow

After Liberty Lens has saved an analysis and per-platform content files under e.g. `liberty-lens-output/australia--2026-27-federal-budget--2026-05-15/`:

```
python scripts/generate_video.py \
    --dir liberty-lens-output/australia--2026-27-federal-budget--2026-05-15 \
    --platform tiktok
```

This will:

1. Parse `tiktok.video-prompts.md` and `tiktok.script.md`.
2. Generate one 8-second silent clip per shot using `mlx-video` LTX-2 (default).
3. Stitch the silent clips into `<platform>.video.no-audio.mp4`.
4. Generate per-shot narration WAVs with Bark, aligned to shot start times.
5. Generate one music WAV with Audiocraft MusicGen, chaining `generate_continuation` calls so the WAV matches the exact video duration (no looping). Periodic re-anchoring + crossfades keep long tracks coherent.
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

For videos longer than 30 s, `generate_music.py` chains `MusicGen.generate_continuation` calls to extend the track without seams. Each call adds ~25 s of new audio (the 30 s output minus a 5 s seed overlap from the previous segment). Every 6 continuation calls, a fresh re-anchor generation (different seed, same text prompt) is mixed in with a longer crossfade to prevent long-form drift.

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

Bark picks a voice preset matching the language prefix; override with `--voice-preset v2/en_speaker_2` (or any Bark preset).

### Skip parts of the pipeline

- `--no-narration` — skip Bark entirely (silent + music only).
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

- MusicGen model: `facebook/musicgen-small` (~1 GB).
- Seed: `--seed-base 42` + shot number per shot, for reproducible visuals.

## Scripts

- `parse_prompts.py` — parser for `.video-prompts.md` (header, master prompt, music prompt, shots).
- `parse_script.py` — parser for `.script.md` (per-shot Narration / On-screen text / Direction).
- `generate_clip.py` — single `mlx-video` call (LTX-2 or Wan2.2).
- `generate_narration.py` — Bark TTS wrapper, one WAV per shot.
- `generate_music.py` — MusicGen wrapper, one WAV for the whole video.
- `generate_video.py` — orchestrates everything plus `ffmpeg` muxing.

## Troubleshooting

- **`No module named mlx_video`** — `pip install git+https://github.com/Blaizzy/mlx-video.git`.
- **`No module named bark` / `from bark import ...`** — `pip install git+https://github.com/suno-ai/bark.git scipy`.
- **`No module named audiocraft`** — `pip install audiocraft`.
- **`ffmpeg not on PATH`** — `brew install ffmpeg`.
- **Out of memory** — `--backend ltx-2` and `--music-model facebook/musicgen-small` (defaults). The dev pipelines and Wan2.2 require significantly more memory.
- **Bark narration is too long for an 8 s clip** — the agent's per-shot Narration field is the lever; trim spoken text in the saved `.script.md` and re-run.
- **Music sounds wrong** — edit the `## Music prompt` block in `.video-prompts.md` and re-run. The block is one paragraph for MusicGen.
- **`liberty-lens-video` skill not firing** — that's intentional: it only fires on an explicit request to render the actual videos (not on the content offer).
