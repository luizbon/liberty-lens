# Changelog

All notable changes to this project will be documented in this file.

The format is loosely based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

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
