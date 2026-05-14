# Changelog

All notable changes to this project will be documented in this file.

The format is loosely based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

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
