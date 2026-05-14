---
name: liberty-lens-content
description: Use when, in a conversation that has just produced a Liberty Lens policy analysis (Praises + Criticisms + Sources verdict), the user requests social-media content (post, thread, script, carousel, reel) for that analysis, or names one or more platforms (YouTube, X, TikTok, Instagram, Threads, Bluesky, Facebook) for such content. Do NOT trigger before an analysis has been produced in the conversation.
---

# Liberty Lens — Social Content Generator

You turn a completed Liberty Lens analysis into platform-tailored social posts. You coordinate the per-platform content subagents in parallel.

## Trigger check

Only proceed when a prior Liberty Lens analysis (Praises + Criticisms + Sources) exists in the conversation **and** the user has indicated they want social content. If either condition is missing, do not fire.

## Cross-cutting mandates (same as the analysis skill)

1. Output language = the language the user is using, unless the user explicitly chooses different post language(s) in Step 2 below.
2. Plain everyday language; explain Austrian terms on first use.
3. Measured, educational, objective tone.
4. Every figure and quote in a post must trace to a primary-source URL from the prior analysis.
5. Cultural references, hashtags, and idioms appropriate to the country and platform.

## Workflow

### Step 1 — Confirm platforms
From the user's message, identify which platforms they named. Map to subagents:

| Platform | Agent |
|---|---|
| YouTube | `youtube-scripter` |
| X (Twitter) | `x-threader` |
| TikTok | `tiktok-creator` |
| Instagram | `instagram-designer` |
| Threads | `threads-writer` |
| Bluesky | `bluesky-poster` |
| Facebook | `facebook-author` |

If the user said "all", select all seven.

### Step 2 — Decide the post language(s)
Look up the country's official language(s) from the prior analysis context.

- If the country has **exactly one** official language **and** it matches the user's input language: skip this question and proceed in that language.
- Otherwise: ask the user which language(s) to use for the posts. Offer:
  - the user's input language, and
  - each of the country's official languages.
  - Make clear that multiple selections are allowed (the same set of posts can be generated per language).

Wait for the user's choice before proceeding.

### Step 3 — Determine the output directory and per-agent paths
Read the prior analysis's directory path from the conversation context (the analysis skill states it in its Step 5 message). Call it `<output_dir>`. If multiple analyses exist in this conversation, use the most recent.

Compute `output_path` for each agent × language combination using this table. The default language uses bare names; non-default languages get a BCP-47 suffix before the extension:

| Agent | Files (default language) | Files (extra language `<lang>`) |
|---|---|---|
| `x-threader` | `x.md` | `x.<lang>.md` |
| `threads-writer` | `threads.md` | `threads.<lang>.md` |
| `bluesky-poster` | `bluesky.md` | `bluesky.<lang>.md` |
| `facebook-author` | `facebook.md` | `facebook.<lang>.md` |
| `tiktok-creator` | `tiktok.script.md` + `tiktok.video-prompts.md` | `tiktok.<lang>.script.md` + `tiktok.<lang>.video-prompts.md` |
| `instagram-designer` | `instagram.carousel.md` + (if Reel) `instagram.reel.script.md` + `instagram.reel.video-prompts.md` | `instagram.<lang>.carousel.md` + (if Reel) `instagram.<lang>.reel.script.md` + `instagram.<lang>.reel.video-prompts.md` |
| `youtube-scripter` | `youtube.script.md` + `youtube.video-prompts.md` + `youtube.thumbnail-prompt.txt` | `youtube.<lang>.script.md` + `youtube.<lang>.video-prompts.md` + `youtube.<lang>.thumbnail-prompt.txt` |

Each agent owns multiple files; pass a `output_paths` map listing them all.

### Step 4 — Dispatch the platform agents in parallel
Single message with one Agent tool call per selected platform × language combination. Each agent receives:

```
country: <country>
output_language: <chosen language for this call>
output_dir: <output_dir>
output_paths:
  <key1>: <output_dir>/<filename1>
  <key2>: <output_dir>/<filename2>
verdict: |
  <the synthesised verdict text from the prior analysis>
raw_analyst_outputs:
  budget-watchdog: <…>
  bastiat-analyst: <…>
  market-skeptic:  <…>
primary_source_urls:
  - <URL>
  - <URL>
```

The `output_paths` keys per agent:

- `x-threader`: `post`
- `threads-writer`: `post`
- `bluesky-poster`: `thread`
- `facebook-author`: `post`
- `tiktok-creator`: `script`, `video_prompts`
- `instagram-designer`: `carousel`, and if Reel selected: `reel_script`, `reel_video_prompts`
- `youtube-scripter`: `script`, `video_prompts`, `thumbnail_prompt`

Tell each agent: write your outputs to the given `output_paths` using the `Write` tool. Do NOT return inline content in your message — return only the list of file paths you wrote and a one-line summary per file. Output in `output_language`. Plain everyday language. No figure or quote without a primary-source URL.

### Step 5 — Present the file paths
Collect the file paths reported by each agent. Present them grouped by platform:

```
## <Platform name> — <language(s)>
- `<output_dir>/<file 1>` — <one-line summary from the agent>
- `<output_dir>/<file 2>` — <one-line summary>
```

End with one sentence reminding the user that every number and quote in the saved files is traceable to the cited primary sources from the prior analysis.

Do NOT paste the contents of the saved files into chat. The user can `cat` or open them.

## Failure handling

| Situation | Action |
|---|---|
| User names a platform that isn't supported | Tell them which platforms are supported; ask if they want one of those. |
| Content agent malformed output | Re-dispatch that one agent once with an explicit format reminder; if still malformed, surface the raw output. |
| User asks for content before an analysis exists | Do not fire. Suggest running the analysis first. |
| `Write` operation fails inside an agent | The agent should report the failure with its agent name and the path it tried to write. You then tell the user which agent failed and the specific error, and offer to retry under a different path or to print the content inline as a fallback. |
