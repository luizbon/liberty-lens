# Liberty Lens — Claude Code Plugin

Liberty Lens is a Claude Code plugin that analyses government actions of any country through the lens of the Austrian School of Economics and Libertarianism. It triggers automatically when you explicitly ask for an Austrian or Libertarian view of a specific government policy, budget, bill, regulation, or monetary decision.

- **No slash command.** Skills activate when your message asks for the analysis.
- **Output in your language.** The analysis is written in whichever language you used to ask.
- **Plain everyday language.** Designed for ordinary readers, not economists.
- **Primary sources only.** Every claim cites the original government document.
- **Balanced.** Praises what aligns with Austrian principles; criticises what does not.

## Install

```
/plugin marketplace add luizbon/liberty-lens
/plugin install liberty-lens@liberty-lens
```

## How to use

Just ask. Examples:

- "Give me an Austrian School view of the 2026-27 Australian Federal Budget."
- "Me dá uma visão libertária da nova lei de regulação de aplicativos de transporte no Brasil."
- "Apply the Austrian lens to the UK Online Safety Act 2023."

The plugin will:

1. Identify the country (asks once if ambiguous).
2. Fetch the primary government documents.
3. Run three specialist analyses in parallel — fiscal/monetary impact, opportunity cost, and regulatory/knowledge-problem effects.
4. Return a verdict with Praises, Criticisms grouped by Austrian principle, and a Sources list.
5. Offer to generate social-media content for any of seven platforms.

If you then say yes and name platforms — YouTube, X, TikTok, Instagram, Threads, Bluesky, Facebook — the plugin produces per-platform content in your chosen language(s). Content generation only activates after a policy analysis has been produced in the same conversation; asking for content out of the blue won't fire the plugin.

**Where the output goes.** Liberty Lens writes results to disk under your current working directory:

```
liberty-lens-output/<country>--<topic>--<YYYY-MM-DD>/
├── analysis.md
├── analyst-*.md
├── x.md
├── youtube.script.md                 # structured: Shot N { Narration, On-screen text, Direction }
├── youtube.video-prompts.md          # master + music + numbered 8s shot prompts
├── youtube.thumbnail-prompt.txt
├── tiktok.script.md                  # structured per-shot blocks
├── tiktok.video-prompts.md           # master + music + 4–8 8s shot prompts
├── ... (one file or set per platform you chose)
```

Re-running the analysis on the same country prompts you to reuse, refresh, or run a fresh analysis. Re-using a prior analysis skips straight to the social-content offer.

AI prompts in the saved files are tool-agnostic — paste them into Sora, Veo, Runway, Pika, Kling, DALL-E, Midjourney, Stable Diffusion, Imagen, Flux, or any equivalent tool.

**Generating the actual videos.** The plugin produces *prompts*; an optional `scripts/` directory turns them into `.mp4` files using [`mlx-video`](https://github.com/Blaizzy/mlx-video) on Apple Silicon. See [`scripts/README.md`](scripts/README.md) for the workflow: install `mlx-video` + `ffmpeg`, then run `python scripts/generate_video.py --dir <output_dir> --platform tiktok` (or `instagram-reel`, `youtube`).

**Narration and music.** Narration uses [mlx-audio](https://github.com/Blaizzy/mlx-audio) with the Kokoro-82M model (single install: `pip install mlx-audio scipy`); per-language voice defaults are documented in [`scripts/README.md`](scripts/README.md). Background music uses [`transformers`'](https://github.com/huggingface/transformers) MusicGen wrapper (`pip install transformers torch scipy`) and is generated from the `## Music prompt` block in `.video-prompts.md`. Per-platform mix defaults: music at −10 dB for TikTok and Reels, −20 dB for YouTube. To render the full pipeline, ask Claude Code to run the `liberty-lens-video` skill (it triggers on phrases like "render the videos", "make the actual videos"), or invoke `python scripts/generate_video.py --dir <output_dir> --platform tiktok` directly.

## What it analyses

- Budgets and budget measures.
- Bills, acts, and regulations.
- Monetary policy decisions.
- Tax changes.
- New agencies or expanded compliance regimes.

## What it does NOT do

- It does not fire on generic economics questions ("Why is inflation bad?").
- It does not fire on non-government topics ("What's the Austrian view of Bitcoin?").
- It does not fire when a different framework is requested ("Keynesian view of the budget").

## Components

| Type | Name | Purpose |
|---|---|---|
| Skill | `liberty-lens-analysis` | Entry-point orchestrator. |
| Skill | `liberty-lens-content` | Social-content orchestrator. |
| Skill | `non-aggression-principle` | NAP reasoning checklist. |
| Skill | `knowledge-problem` | Hayekian reasoning checklist. |
| Skill | `seen-vs-unseen` | Bastiat reasoning checklist. |
| Skill | `time-preference` | Capital and debt reasoning checklist. |
| Skill | `malinvestment` | Distortion-driven misallocation checklist. |
| Agent | `budget-watchdog` | Fiscal / monetary analyst. |
| Agent | `bastiat-analyst` | Seen-vs-Unseen analyst. |
| Agent | `market-skeptic` | Regulatory / knowledge-problem analyst. |
| Agent | `youtube-scripter` | YouTube script content. |
| Agent | `x-threader` | X thread content. |
| Agent | `tiktok-creator` | TikTok short-form content. |
| Agent | `instagram-designer` | Instagram carousel + Reel content. |
| Agent | `threads-writer` | Threads post content. |
| Agent | `bluesky-poster` | Bluesky skeets content. |
| Agent | `facebook-author` | Facebook long-form content. |

## License

MIT. See [LICENSE](LICENSE).

## Contributing

Issues and PRs welcome. Manual test cases live in [`tests/triggers.md`](tests/triggers.md); please add new cases when you add new behaviour.
