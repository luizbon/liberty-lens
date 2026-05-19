---
name: liberty-lens-video
description: Use when the user explicitly asks to render, generate, create, produce, or make the actual social-media video files (`.mp4`) for a Liberty Lens analysis whose prompt and script files have already been saved by `liberty-lens-content`. This skill invokes local automation scripts that use `mlx-video` (visuals), Bark (narration), Audiocraft MusicGen (music), and `ffmpeg` (mux) on Apple Silicon. Do NOT trigger before content files exist on disk. Do NOT trigger as a response to the content skill's social-content offer — that is the content skill's job.
---

# Liberty Lens — Video Production Orchestrator

You orchestrate the local rendering of `.mp4` files from the prompt and script artefacts saved by `liberty-lens-content`. You do NOT generate or modify any prompts — that's the content skill's job. You only invoke the local scripts under `scripts/` and report the resulting file paths.

## Trigger check (before doing anything)

Only proceed when ALL of the following are true:
- The user has explicitly asked to render, generate, create, produce, or make the **actual video files** (`.mp4` / video output) — not prompts, not posts.
- A Liberty Lens output directory exists on disk under `liberty-lens-output/` (you will locate it in Step 1).
- The output directory contains at least one of these prompt files: `tiktok.video-prompts.md`, `instagram.reel.video-prompts.md`, or `youtube.video-prompts.md` (with or without a `<lang>` infix). Without prompt files, there is nothing to render.

If any condition fails, back out with one sentence:
> "I render videos from saved Liberty Lens prompts. To use this, first run an analysis and ask for social-media content; that creates the prompt and script files I read. Once those exist on disk, ask me to render the videos."

## Cross-cutting mandates (inherited from the analysis skill)

1. Communicate in the user's input language.
2. Plain everyday language.
3. Measured, educational tone.

This skill produces no Austrian-school analysis itself; the four primary-source/balance/praise mandates from the analysis skill don't apply at this layer.

## Workflow

### Step 1 — Locate the target output directory
- If a Liberty Lens output directory was announced in this conversation (e.g., `liberty-lens-output/australia--2026-27-federal-budget--2026-05-15`), use it directly.
- Otherwise, use `Glob` or `Bash` (`ls liberty-lens-output/*/`) to list the available directories. If exactly one exists, use it. If multiple, present them and ask the user to pick:
  > "I found these Liberty Lens output directories. Which one should I render?
  > 1. `<path1>` (modified <date>)
  > 2. `<path2>` (modified <date>)
  > ..."
- If none exist, back out as in the trigger-check failure message.

### Step 2 — Detect what's renderable
- Use `Glob` or `Bash` to list `*.video-prompts.md` inside the chosen directory.
- Map each filename to a platform:
  - `tiktok.video-prompts.md` (or `tiktok.<lang>.video-prompts.md`) → `tiktok`
  - `instagram.reel.video-prompts.md` (or `.<lang>.`) → `instagram-reel`
  - `youtube.video-prompts.md` (or `.<lang>.`) → `youtube`
- Detect the language suffix per file. Group by `(platform, lang)` pairs. Tell the user what was found:
  > "Found:
  > - `tiktok` (en-AU)
  > - `tiktok` (fr-CA)
  > - `youtube` (en-AU)
  > I'll render all three. (Ask me to limit if you want only some.)"
- If the user wants a subset, honour that.

### Step 3 — Verify dependencies
Use `Bash` to check each dependency separately so a single failure is identifiable:

```
which ffmpeg
which ltx-2-mlx
python3 -c "from mlx_audio.tts.utils import load_model" 2>&1
python3 -c "from transformers import MusicgenForConditionalGeneration" 2>&1
```

- If `ffmpeg` is missing, tell the user `brew install ffmpeg` and stop.
- If `ltx-2-mlx` is missing, tell the user to clone `github.com/dgrauet/ltx-2-mlx` and run `uv sync --all-extras` (or `pip install -e .`) to install the CLI, then stop.
- If `mlx-audio` is missing, tell the user `pip install mlx-audio` and offer to render with `--no-narration` instead. Wait for the user's answer.
- If `transformers` (or `torch`) is missing, tell the user `pip install transformers torch scipy` and offer to render with `--no-music` instead. Wait for the user's answer.

### Step 4 — Render each (platform, lang) in sequence
Before kicking off the renders, estimate total duration and surface a warning for slow ones.

For each `(platform, lang)` pair you'll render:
- Count `## Shot \d+` headings in the corresponding `.video-prompts.md` via `Bash` (`grep -cE '^## Shot [0-9]+' <path>`).
- Total video duration in seconds = `shot_count × 8`.
- Music segments = `1 + max(0, ceil((total - 30) / 25))`. Each segment takes ~30–90 s on M-series Macs; budget more for `musicgen-medium` or `musicgen-large`.

If any pair's video duration > 60 s OR music segments > 2, surface a one-line warning:

> "This render will produce ~`<total_s>`s of video. Music generation alone needs `<music_segments>` MusicGen calls (~`<low>`–`<high>` minutes on Apple Silicon). Total wall time per platform: roughly `<estimate>` minutes. Continue?"

Wait for the user's "yes" before proceeding. For short videos (≤ 60 s, ≤ 2 segments), proceed silently.

For each pair, invoke the local script:

```
python3 scripts/generate_video.py \
    --dir <output_dir> \
    --platform <platform> \
    [--lang <lang>] \
    [--no-narration] [--no-music]
```

Run them one at a time (each render is heavy — generating clips, narration, and music together can take many minutes per video). After each completes, summarise the resulting file path. If a render fails (non-zero exit), report the failure to the user and ask whether to continue with the remaining renders or stop.

### Step 5 — Present results
Group results:

```
## Rendered videos
- `<output_dir>/tiktok.video.mp4` — <duration, e.g. "48s">
- `<output_dir>/youtube.video.mp4` — <duration>

## Skipped or failed
- `<output_dir>/instagram-reel.video.mp4` — skipped: mlx-audio not installed
```

End with one sentence reminding the user that the rendered videos use AI-generated visuals, narration, and music; quality varies by model, prompt, and tool version.

## Failure handling

| Situation | Action |
|---|---|
| No output directory found | Back out with the trigger-check failure message. |
| Multiple directories, ambiguous which | Ask the user to pick one. |
| Dependency missing | Tell the user the install command; offer a partial render where possible. |
| `generate_video.py` exits non-zero | Capture stderr; report which platform/lang failed and why; ask whether to continue or stop. |
| `ffmpeg` fails during mux | Surface the ffmpeg error and stop for that platform; offer to retry without audio. |

## Notes for the user

- Rendering is slow. Expect minutes per video on M-series Macs.
- First-time Bark and MusicGen runs download multi-GB model weights to HuggingFace cache.
- For dry-run / sanity-check, the user can pass `--dry-run` directly to `python3 scripts/generate_video.py …`. That bypasses this skill but is useful for debugging.
