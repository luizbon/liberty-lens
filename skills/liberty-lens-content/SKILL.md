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

### Step 3 — Dispatch the platform agents in parallel
Single message with one Agent tool call per selected platform × language combination (e.g., two platforms × two languages = four parallel calls).

Each agent receives:

```
country: <country>
output_language: <chosen language for this call>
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

Tell each agent: output in `output_language`, plain everyday language, no figure or quote without a primary-source URL from `primary_source_urls`.

### Step 4 — Present the results
Group outputs under headings:

```
## <Platform name>
### <Language A>
<content from agent>
### <Language B>
<content from agent>
```

End with one sentence reminding the user that every number and quote in the posts is traceable to the cited primary sources.

## Failure handling

| Situation | Action |
|---|---|
| User names a platform that isn't supported | Tell them which platforms are supported; ask if they want one of those. |
| Content agent malformed output | Re-dispatch that one agent once with an explicit format reminder; if still malformed, surface the raw output. |
| User asks for content before an analysis exists | Do not fire. Suggest running the analysis first. |
