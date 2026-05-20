# Changelog

All notable changes to this project will be documented in this file.

The format is loosely based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.7.1] — 2026-05-21

### Fixed
- **`ltx-2-mlx generate` was failing without `--frame-rate`** — the v0.7.0 builder only emitted `--frames N`, but the dgrauet CLI requires both. `scripts/generate_clip.py` now passes `--frame-rate 24` (the existing `DEFAULT_FPS`) alongside `--frames`. Validation harness extended with a regression assertion.

### Documented
- **Gemma encoder auto-download (~7 GB).** `ltx-2-mlx generate` defaults its `--gemma` flag to `mlx-community/gemma-3-12b-it-4bit` and pulls it from HuggingFace on first run. Now called out in `scripts/README.md` under "First-run downloads"; combined LTX + Gemma footprint is ~62 GB.
- **PATH setup for the `ltx-2-mlx` CLI.** The binary lives inside the dgrauet repo's venv. `scripts/README.md` now documents the symlink-into-`~/.local/bin` recipe so the plugin can invoke it as a bare command. The alternative — patching `generate_clip.py` to do venv discovery — was considered and rejected as too invasive for v0.7.x.

## [0.7.0] — 2026-05-20

### Changed
- **LTX video backend swap: Blaizzy/mlx-video → dgrauet/ltx-2-mlx.** `scripts/generate_clip.py`'s `build_ltx2_command` now invokes the `ltx-2-mlx` CLI (from `github.com/dgrauet/ltx-2-mlx`) instead of `python -m mlx_video.models.ltx_2.generate`. The dgrauet package's loader handles quantized LTX-2.3 weights that fit on consumer Apple Silicon — the Blaizzy loader's smallest supported variant is too large for 36 GB Macs.
- **Default LTX model: `dgrauet/ltx-2.3-mlx-q4`** (~3 GB, fits 36 GB Macs without `--low-ram`). Override via `--ltx-model-repo` — power-user alternatives: `dgrauet/ltx-2.3-mlx-q8` (better quality, ~10 GB, may need `--ltx-low-ram` on 16–32 GB) or `dgrauet/ltx-2.3-mlx` (bf16, ~21 GB, needs `--ltx-low-ram` on 32 GB).
- **Default LTX pipeline mode: `distilled`** (fastest). Override via `--ltx-pipeline {distilled,two-stage,two-stages-hq,one-stage}`.
- **New flag `--ltx-low-ram`** — passes `--low-ram` to `ltx-2-mlx generate` for block streaming on tight RAM.
- The `liberty-lens-video` skill's dependency check now looks for the `ltx-2-mlx` binary on PATH instead of importing `mlx_video`.
- Validation harness updated to assert the new CLI shape (`ltx-2-mlx generate` invocation, `--frames` flag, `--distilled` pipeline default, `dgrauet/ltx-2.3-mlx-q4` model default).

### Reverted
- **v0.6.1's `notapalindrome/ltx23-mlx-av-q4` default for the Blaizzy backend** — that combination was structurally broken. The notapalindrome model has a flat weights layout that doesn't match Blaizzy/mlx-video's expected directory structure (no `text_encoder/` subdir, no `text_projections/*.safetensors`). With the Blaizzy loader, text conditioning would silently use uninitialised weights and the run would either crash trying to load the missing Gemma encoder or produce random output. v0.7.0 supersedes by switching loader rather than reverting; the notapalindrome model itself is replaced by dgrauet's published q4 (which uses dgrauet's own loader).

### Migration notes
- v0.6.x → v0.7.0 changes the video CLI backend. Uninstall `Blaizzy/mlx-video` is optional (the wan-2 backend in `generate_clip.py` still uses it). For the LTX path, install `dgrauet/ltx-2-mlx` per the README. Model weights from the previous default are not reused — the first `generate_clip.py` run downloads `dgrauet/ltx-2.3-mlx-q4` (~3 GB) to the HuggingFace cache.
- The `wan-2` backend path is unchanged.
- The shared CLI flags (`--prompt`, `--aspect`, `--num-frames`, `--seed`, `--output`) keep the same semantics. The LTX-specific flag `--ltx-pipeline` now accepts `{distilled, two-stage, two-stages-hq, one-stage}` instead of mlx-video's `{distilled, dev, dev-two-stage, dev-two-stage-hq}`.

## [0.6.1] — 2026-05-18

### Changed
- **Default LTX video model: `notapalindrome/ltx23-mlx-av-q4`** (was: mlx-video's built-in default, `Lightricks/LTX-2`). The new default is a pre-converted q4 LTX-2.3 weights snapshot (~3 GB) designed for fast inference on M-series. Override via `--ltx-model-repo` (e.g. `--ltx-model-repo prince-canuma/LTX-2-dev` for higher-quality `dev` weights). Validation harness extended with a regression assertion for the new default.

> **Known broken** — superseded by v0.7.0. The notapalindrome model is structurally incompatible with the Blaizzy/mlx-video loader (different weights layout). v0.7.0 switches the LTX backend to `dgrauet/ltx-2-mlx`, whose loader handles quantized LTX-2.3 weights on consumer Apple Silicon.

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

## [0.5.0] — 2026-05-16

### Added
- **MusicGen continuation** (`scripts/generate_music.py`) — chains `MusicGen.generate_continuation` calls so the output WAV matches the exact requested duration with no audible loop seams. 5 s seed overlap by default; configurable via `--overlap-seconds`.
- **Periodic re-anchoring** — every 6 continuation calls (configurable via `--re-anchor-every N`, set to 0 to disable), generates a fresh segment with a different seed and crossfades it in. Fights long-form coherence drift on multi-minute videos.
- **Crossfade between segments** — 50 ms at continuation boundaries; 500 ms at re-anchor boundaries (configurable via `--crossfade-ms` and `--re-anchor-crossfade-ms`).
- **Start/end fades** — 0.5 s fade-in, 1.5 s fade-out on the final music track.
- **Reproducible seed** — `--seed N` (default 42); each re-anchor uses `seed + segment_index`.
- **Pre-render duration warning** in `liberty-lens-video` — for videos > 60 s or > 2 music segments, the skill surfaces a one-line estimate and asks the user to confirm before starting.

### Changed
- `generate_music.py` no longer caps output at 30 s. The `--duration` flag now accepts any value; the script chains segments under the hood.
- `generate_video.py`'s music step is now a single subprocess call — no looping post-step. The `loop_music()` helper is **deleted**.
- Dry-run output for `generate_music.py` now prints a per-segment plan (kind, new_seconds, crossfade_in_ms) so users can inspect the plan before paying the render cost.

### Removed
- `scripts/generate_video.py`'s `loop_music()` function and the post-music ffmpeg loop step. Music produced by `generate_music.py` is consumed directly.

### Migration notes
- v0.4.0 → v0.5.0 changes the music pipeline but not the file shapes saved by the content agents. Existing `<platform>.video-prompts.md` files (with their `## Music prompt` block) work unchanged.
- If `audiocraft` is not installed, `generate_music.py` still exits with code 2 and a helpful install hint; pass `--no-music` to `generate_video.py` to render without music.
- Render times grow roughly linearly with target duration (continuation is per-call; M-series ~30–90 s per call). For a 5-minute YouTube video, expect ~7–13 minutes of music generation. The `liberty-lens-video` skill warns before kicking off long renders.

## [0.4.0] — 2026-05-15

### Added
- **New skill `liberty-lens-video`** — orchestrates the local video-rendering pipeline. Triggers when the user explicitly asks to render, generate, create, produce, or make actual video files for a Liberty Lens analysis whose prompts and scripts have been saved.
- **Narration via Bark** (`scripts/generate_narration.py`) — parses `Shot N:` blocks in `<platform>.script.md`, generates per-shot WAVs with a per-language default voice preset (overridable).
- **Music via Audiocraft MusicGen** (`scripts/generate_music.py`) — reads the new `## Music prompt` block in `<platform>.video-prompts.md` and produces one WAV per video, looped with `ffmpeg` to cover the full duration.
- **Per-platform mix defaults** — music at −10 dB under narration for TikTok and Instagram Reel; −20 dB for YouTube. Overridable via `--music-volume`.
- **Structured script parser** (`scripts/parse_script.py`) for the new `Shot N: { Narration, On-screen text, Direction }` format.

### Changed
- The three video content agents (`tiktok-creator`, `instagram-designer`, `youtube-scripter`) emit:
  - Structured `Shot N:` blocks with explicit `Narration:`, `On-screen text:`, and `Direction:` fields in the `.script.md` files.
  - A new `## Music prompt — for MusicGen` block in the `.video-prompts.md` files, placed between `## Master prompt` and `## Shot 1`.
- `scripts/generate_video.py` is now a full A/V pipeline: silent clips (`mlx-video`) → narration (Bark) → music (MusicGen, looped) → `ffmpeg` mux with per-platform mix levels. New flags: `--no-narration`, `--no-music`, `--voice-preset`, `--music-model`, `--music-volume`.
- `scripts/parse_prompts.py` now also extracts the Music prompt block.
- Three layers documented explicitly: analysis / content (prompts) / video-rendering (`.mp4`). The content agents stay tool-agnostic; the new skill + scripts handle the actual rendering.

### Migration notes
- v0.3.0 → v0.4.0 changes the structure of `.script.md` files. Old scripts (mixed `Shot N: <text>` lines) are still readable but won't be parsed by `generate_narration.py`. Re-run the content step to regenerate scripts in the new format.
- Bark and Audiocraft are optional. Users who don't install them can pass `--no-narration --no-music` to render silent videos, or skip the new skill entirely.
- The `liberty-lens-video` skill is opt-in: it only fires on an explicit "render/generate/make the actual videos" ask, not on the content offer.

## [0.3.0] — 2026-05-15

### Added
- Automation scripts under `scripts/` that read `.video-prompts.md` files and generate real `.mp4` videos using `mlx-video` on Apple Silicon. Entry point: `python scripts/generate_video.py --dir <output_dir> --platform tiktok|instagram-reel|youtube`. Supports LTX-2 (default) and Wan2.2 backends.

### Changed
- Video prompts now produce 4–8 shots of **8 seconds each** instead of one monolithic prompt. This reflects the per-call duration cap of current AI video tools (Sora, Veo, Runway, Pika, Kling, Hailuo, mlx-video LTX-2/Wan2.2).
- File renames:
  - `tiktok.video-prompt.txt` → `tiktok.video-prompts.md`
  - `instagram.reel.video-prompt.txt` → `instagram.reel.video-prompts.md`
- Each shot prompt is now its own `## Shot N (mm:ss – mm:ss)` block separated by `---`, with a single `## Master prompt — overall aesthetic` block at the top for consistency.
- Scripts in the agent's script file are now numbered by shot (`Shot 1: …`, `Shot 2: …`) so they map 1:1 to the prompts file.
- Content orchestrator's per-agent `output_paths` map updated for the new filenames.

### Migration notes
- v0.2.0 → v0.3.0 changes the AI video prompt filenames and structure. Any v0.2.0 prompts saved to disk remain readable but are not directly compatible with the new `scripts/generate_video.py` — re-run the content step to regenerate prompts in the 8s-shot format.
- The `scripts/` directory is optional. Users who only want prompts as text artefacts do not need to install `mlx-video` or `ffmpeg`.

## [0.2.0] — 2026-05-14

### Added
- Analysis outputs are now saved to `liberty-lens-output/<slug>/`:
  - `analysis.md` (synthesised verdict)
  - `analyst-budget-watchdog.md`, `analyst-bastiat-analyst.md`, `analyst-market-skeptic.md` (raw analyst outputs)
- Prior-analysis reuse: when a Liberty Lens run is requested for a country with prior runs in `liberty-lens-output/`, the plugin offers reuse / refresh / fresh.
- Social-media content now writes per-platform files into the same `liberty-lens-output/<slug>/` directory rather than printing in chat.
- AI prompts for AI generative tools accompany every visual artefact:
  - Video prompts: `youtube.video-prompts.md` (master + shot sequence), `tiktok.video-prompt.txt` (single paragraph), `instagram.reel.video-prompt.txt` (single paragraph). All tool-agnostic (Sora, Veo, Runway, Pika, Kling, etc.).
  - Image prompts: per-slide in `instagram.carousel.md`, required in `facebook.md` (1.91:1), optional in `x.md` and `threads.md`, new `youtube.thumbnail-prompt.txt`.
- All seven content agents now declare `tools: [Write]`.

### Changed
- The content orchestrator (`liberty-lens-content`) now passes per-agent `output_dir` and `output_paths` to each content agent and presents file paths in chat instead of inline content.
- The analysis orchestrator (`liberty-lens-analysis`) adds Steps 1.5 (prior-analysis check) and 4.5 (save outputs) to its workflow.
- Bluesky stays text-first; image prompts there remain rare by design.

### Migration notes
- v0.1.0 → v0.2.0 is a behaviour change: outputs now go to disk under the current working directory. There is no migration of prior chat-only outputs — they remain in whatever conversation they were created in.

## [0.1.0] — 2026-05-14

### Added
- Claude Code plugin manifest (`.claude-plugin/plugin.json`).
- Marketplace manifest (`.claude-plugin/marketplace.json`).
- Entry-point orchestrator skill `liberty-lens-analysis`.
- Content orchestrator skill `liberty-lens-content`.
- Five Austrian principle skills: `non-aggression-principle`, `knowledge-problem`, `seen-vs-unseen`, `time-preference`, `malinvestment`.
- Three analyst subagents migrated to plugin format: `budget-watchdog`, `bastiat-analyst`, `market-skeptic`.
- Seven content subagents migrated to plugin format: `youtube-scripter`, `x-threader`, `tiktok-creator`, `instagram-designer`, `threads-writer`, `bluesky-poster`, `facebook-author`.
- Manual trigger test scenarios at `tests/triggers.md`.
- Golden output example at `tests/golden-outputs/example-01-australia-budget.md`.

### Changed
- Generalised analysis scope: no longer Australia-only. Works for any country's government action.
- Output language now follows the user's input language (was: Australian English by default).
- All output (analysis and posts) is now produced in plain everyday language, with one-line explanations of Austrian-school terms on first use.

### Removed
- Pre-migration `AGENTS.md` (mandate moved into the entry-point skill).
- Pre-migration `skills/analyze-policy/SKILL.md` (replaced by `liberty-lens-analysis` and `liberty-lens-content`).
- All Gemini-flavoured tool names (`google_web_search`, `web_fetch`) — replaced with Claude Code built-ins (`WebSearch`, `WebFetch`).
