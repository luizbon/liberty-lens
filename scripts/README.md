# Liberty Lens — Video Generation Scripts

These scripts turn the `.video-prompts.md` files saved under `liberty-lens-output/<slug>/` into real `.mp4` videos on Apple Silicon, using [`mlx-video`](https://github.com/Blaizzy/mlx-video).

The plugin itself never runs these scripts. They are user-initiated.

## Requirements

- macOS with Apple Silicon (M-series).
- Python ≥ 3.11.
- `ffmpeg` on PATH (for stitching the 8-second clips together): `brew install ffmpeg`.
- `mlx-video`: `pip install git+https://github.com/Blaizzy/mlx-video.git`

For the `wan-2` backend you also need converted Wan2.2 MLX weights — see the [mlx-video Wan README](https://github.com/Blaizzy/mlx-video/tree/main/mlx_video/models/wan_2). The `ltx-2` backend (default) pulls weights from HuggingFace automatically on first run.

## Workflow

After Liberty Lens has saved an analysis and per-platform content files under e.g. `liberty-lens-output/australia--2026-27-federal-budget--2026-05-15/`:

```
python scripts/generate_video.py \
    --dir liberty-lens-output/australia--2026-27-federal-budget--2026-05-15 \
    --platform tiktok
```

This will:

1. Parse `tiktok.video-prompts.md` from the directory.
2. Generate one 8-second clip per shot under `clips/tiktok/shot-NN.mp4` using `mlx-video` LTX-2.
3. Stitch all clips into `tiktok.video.mp4` in the same directory.

`--platform` accepts `tiktok`, `instagram-reel`, `youtube`.

### Non-default language

If the content was generated in a non-default language, pass `--lang`:

```
python scripts/generate_video.py \
    --dir liberty-lens-output/canada--carbon-tax--2026-05-15 \
    --platform tiktok \
    --lang fr-CA
```

### Wan2.2 backend (higher quality, slower)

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

Prints the commands without invoking `mlx-video` or `ffmpeg`. Useful for verifying parsing.

## Defaults

- Frames per clip: 193 (8 seconds at 24 fps, 4n+1 form).
- Resolution: 9:16 = 576×1024 (TikTok / Reel), 16:9 = 1024×576 (YouTube).
- Backend: `ltx-2` distilled (fastest).
- Seed: `--seed-base 42` + shot number per shot, for reproducibility.

## Scripts

- `parse_prompts.py` — pure parser for `.video-prompts.md` files; can be invoked standalone for inspection.
- `generate_clip.py` — wraps a single `mlx-video` call.
- `generate_video.py` — orchestrates `generate_clip.py` per shot and stitches the result.

## Troubleshooting

- **`No module named mlx_video`** — install with `pip install git+https://github.com/Blaizzy/mlx-video.git`.
- **`ffmpeg not on PATH`** — `brew install ffmpeg`.
- **Out of memory on a 16 GB Mac** — try `--ltx-pipeline distilled` (default) and `--backend ltx-2`; the dev pipelines and Wan2.2 require significantly more memory.
- **Black or distorted clips** — re-run with a different `--seed-base` value, or switch `--backend wan-2` for higher fidelity if you have the weights and memory.
