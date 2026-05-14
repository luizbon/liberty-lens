# Liberty Lens Plugin — v0.2.0 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:subagent-driven-development. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** v0.2.0 adds three user-driven changes from post-v0.1 testing:
1. Analysis outputs are saved to files (`liberty-lens-output/<slug>/`), with a reuse-or-refresh prompt on subsequent runs.
2. Social content is written to disk (one file per platform × language), not printed in chat.
3. AI prompts (for video and image generation) accompany the script/text wherever they apply.

**Architecture:** Two orchestrator skills (`liberty-lens-analysis`, `liberty-lens-content`) gain file-IO instructions and slug-based directory conventions. All 7 content agents gain `tools: [Write]` and an `output_path` input. Video and image agents now produce tool-agnostic AI prompts in copy-pasteable single-text form.

**Tech stack:** Same as v0.1.0 — Markdown skills + agents, no MCP, built-in `WebSearch` / `WebFetch` / `Write` / `Read` / `Glob`.

**Reference:** Conversation thread in the v0.1.0 follow-up. No separate design spec document; the agreed design is captured in this plan's task content.

**Working directory:** `/Users/luizb/code/personal/liberty-lens` (git repo on `main`, last v0.1.0 commit `e7e70ce`).

**Versioning:** v0.1.0 → v0.2.0 (behaviour change: outputs now go to disk; pre-1.0 minor bump).

**Output directory convention:**
```
<cwd>/liberty-lens-output/<country-slug>--<topic-slug>--<YYYY-MM-DD>/
```
Slug rules: lowercase, ASCII; spaces → `-`; non-ASCII normalised to ASCII equivalents where possible; punctuation stripped. Date is the date the analysis is run. Example: `australia--2026-27-federal-budget--2026-05-14`.

**Multi-language file naming:** Default (input language only) uses bare names: `x.md`, `youtube.script.md`. If multiple languages were generated, each non-default-language file gets a BCP-47 suffix before the extension: `x.fr-CA.md`, `youtube.fr-CA.script.md`.

---

## Task 1: Analysis skill — save outputs and add reuse logic

**Files:**
- Modify: `skills/liberty-lens-analysis/SKILL.md`

The analysis skill gains:
- A "Step 1.5 — Check for prior analysis" between context detection and primary-source research.
- A directory-naming convention (the slug).
- A "Step 4.5 — Write outputs to disk" after the verdict is presented.
- Updates to Step 5 (social-content offer) to reference the file path.
- A new failure-handling row for filesystem-write errors.

- [ ] **Step 1: Read the current file**

Use the Read tool on `/Users/luizb/code/personal/liberty-lens/skills/liberty-lens-analysis/SKILL.md` so subsequent Edits work.

- [ ] **Step 2: Replace Step 1 to compute the slug**

Old block (currently lines under `### Step 1 — Detect context`):

```markdown
### Step 1 — Detect context
- Identify the **country** whose government is being analysed. If the user's request doesn't make the country unambiguous, ask once: "Which country's [budget / bill / policy] did you mean?" Do not guess.
- Set `output_language` = the language the user is writing in, resolved to a BCP-47 tag where possible (e.g., `pt-BR`, `fr-CA`, `en-AU`) or otherwise its plain name (e.g., `Brazilian Portuguese`, `Canadian French`, `Australian English`). The resolved value is what gets passed to subagents — never pass a description like "the language the user is writing in" verbatim.
- Note the country's official language(s) for the later content step. Don't surface them yet.
```

Replace with:

```markdown
### Step 1 — Detect context
- Identify the **country** whose government is being analysed. If the user's request doesn't make the country unambiguous, ask once: "Which country's [budget / bill / policy] did you mean?" Do not guess.
- Set `output_language` = the language the user is writing in, resolved to a BCP-47 tag where possible (e.g., `pt-BR`, `fr-CA`, `en-AU`) or otherwise its plain name (e.g., `Brazilian Portuguese`, `Canadian French`, `Australian English`). The resolved value is what gets passed to subagents — never pass a description like "the language the user is writing in" verbatim.
- Note the country's official language(s) for the later content step. Don't surface them yet.
- Compute a `<slug>` for the output directory: `<country>--<topic>--<YYYY-MM-DD>` in lowercase ASCII, with spaces replaced by `-`, punctuation stripped, and non-ASCII normalised to ASCII (e.g., `australia--2026-27-federal-budget--2026-05-14`). Topic is a short descriptor of the policy. Today's date is used. The full output directory is `liberty-lens-output/<slug>/` under the current working directory.
```

- [ ] **Step 3: Insert Step 1.5 — Check for prior analysis**

Insert immediately AFTER the `### Step 1 — Detect context` block (before `### Step 2 — Locate primary sources`):

```markdown
### Step 1.5 — Check for prior analysis
- Use `Glob` (or `Bash` with `ls`) to list directories matching `liberty-lens-output/<country-slug>--*` in the current working directory.
- If any matches exist, show the user the matching directories with their `analysis.md` headlines (read each `analysis.md` and extract the Summary block). Ask: "I found prior Liberty Lens analyses on this country:
  - `<path1>`: <one-line headline>
  - `<path2>`: <one-line headline>
  Reuse one of these, refresh (rerun with the prior analysis as a starting point), or run a fresh analysis?"
- **Reuse:** Read the chosen `analysis.md` (and `analyst-*.md` files if present). Skip directly to Step 5 with the loaded verdict.
- **Refresh:** Continue with Step 2, but include the prior verdict and analyst outputs as context in the analyst dispatch (Step 3) so the agents can update the analysis rather than start from zero.
- **Fresh:** Continue with Step 2 normally. The new run will write to `liberty-lens-output/<new-slug>/` — append a disambiguator (e.g., `--v2`) if today's slug collides with an existing one.
- If no matches exist, proceed silently to Step 2. Do not surface anything to the user.
```

- [ ] **Step 4: Insert Step 4.5 — Write outputs to disk**

Insert AFTER the existing `### Step 4 — Synthesise the verdict` block (before `### Step 5 — Offer social content`):

```markdown
### Step 4.5 — Write outputs to disk
After presenting the verdict in chat, write it (and the raw analyst outputs) to disk under `liberty-lens-output/<slug>/`. Use the `Write` tool for each file:

- `liberty-lens-output/<slug>/analysis.md` — the synthesised verdict EXACTLY as it appeared in chat. Header line: `# Liberty Lens Analysis — <country> — <topic> — <date>`.
- `liberty-lens-output/<slug>/analyst-budget-watchdog.md` — raw output from `budget-watchdog`.
- `liberty-lens-output/<slug>/analyst-bastiat-analyst.md` — raw output from `bastiat-analyst`.
- `liberty-lens-output/<slug>/analyst-market-skeptic.md` — raw output from `market-skeptic`.

If a `Write` operation fails (permission denied, disk full, etc.), report the specific failure and ask whether to retry with a different path, continue without saving, or stop.
```

- [ ] **Step 5: Update Step 5 — Offer social content**

Replace the existing Step 5 block:

```markdown
### Step 5 — Offer social content
End the message with:

> "Would you like social-media content for this analysis? Tell me which platforms you'd like: YouTube, X, TikTok, Instagram, Threads, Bluesky, or Facebook."

Translate the offer into `output_language`. Do not generate any content yourself — that's the next skill's job. If the user later names platforms, the `liberty-lens-content` skill will take over.
```

with:

```markdown
### Step 5 — Offer social content
End the message with two lines, both translated into `output_language`:

> "Saved to `liberty-lens-output/<slug>/` — `analysis.md` plus the three analyst raw outputs."
>
> "Would you like social-media content for this analysis? Tell me which platforms you'd like: YouTube, X, TikTok, Instagram, Threads, Bluesky, or Facebook."

Do not generate any content yourself — that's the next skill's job. If the user later names platforms, the `liberty-lens-content` skill will take over and write each post / script / prompt file into the same `liberty-lens-output/<slug>/` directory.
```

- [ ] **Step 6: Update Failure handling table**

In the Failure handling table, add a new row immediately before the closing of the table (after the "User declines social content after the offer" row):

```markdown
| `Write` fails (permission denied, disk full, invalid path) | Report the specific failure and ask whether to retry under a different path, continue without saving, or stop. |
```

- [ ] **Step 7: Verify markdown well-formed**

Run: `head -5 skills/liberty-lens-analysis/SKILL.md && grep -c '^### Step' skills/liberty-lens-analysis/SKILL.md`
Expected: front-matter intact; ≥ 7 step headings (Steps 0, 1, 1.5, 2, 3, 4, 4.5, 5).

- [ ] **Step 8: Commit**

```bash
git add skills/liberty-lens-analysis/SKILL.md
git commit -m "feat(analysis): save outputs to disk and offer reuse on subsequent runs"
```

---

## Task 2: Content orchestrator — pass per-agent output paths

**Files:**
- Modify: `skills/liberty-lens-content/SKILL.md`

The content orchestrator needs to:
- Receive (read from the analysis skill's chat output) the `liberty-lens-output/<slug>/` directory path.
- Compute per-agent `output_path` values following the file-naming convention.
- Pass `output_path` to each agent in the input block.
- Present file-path results, NOT inline content.

- [ ] **Step 1: Read the current file**

Read `/Users/luizb/code/personal/liberty-lens/skills/liberty-lens-content/SKILL.md`.

- [ ] **Step 2: Replace Step 3 — Dispatch the platform agents in parallel**

Old block:

```markdown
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
```

Replace with:

````markdown
### Step 3 — Determine the output directory and per-agent paths
Read the prior analysis's directory path from the conversation context (the analysis skill states it in its Step 5 message). Call it `<output_dir>`. If multiple analyses exist in this conversation, use the most recent.

Compute `output_path` for each agent × language combination using this table. The default language uses bare names; non-default languages get a BCP-47 suffix before the extension:

| Agent | Files (default language) | Files (extra language `<lang>`) |
|---|---|---|
| `x-threader` | `x.md` | `x.<lang>.md` |
| `threads-writer` | `threads.md` | `threads.<lang>.md` |
| `bluesky-poster` | `bluesky.md` | `bluesky.<lang>.md` |
| `facebook-author` | `facebook.md` | `facebook.<lang>.md` |
| `tiktok-creator` | `tiktok.script.md` + `tiktok.video-prompt.txt` | `tiktok.<lang>.script.md` + `tiktok.<lang>.video-prompt.txt` |
| `instagram-designer` | `instagram.carousel.md` + (if Reel) `instagram.reel.script.md` + `instagram.reel.video-prompt.txt` | `instagram.<lang>.carousel.md` + (if Reel) `instagram.<lang>.reel.script.md` + `instagram.<lang>.reel.video-prompt.txt` |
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
- `tiktok-creator`: `script`, `video_prompt`
- `instagram-designer`: `carousel`, and if Reel selected: `reel_script`, `reel_video_prompt`
- `youtube-scripter`: `script`, `video_prompts`, `thumbnail_prompt`

Tell each agent: write your outputs to the given `output_paths` using the `Write` tool. Do NOT return inline content in your message — return only the list of file paths you wrote and a one-line summary per file. Output in `output_language`. Plain everyday language. No figure or quote without a primary-source URL.
````

(Note: this replacement also renumbers the subsequent Step from 4 to 5.)

- [ ] **Step 3: Replace Step 4 — Present the results**

Old block:

````markdown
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
````

Replace with:

````markdown
### Step 5 — Present the file paths
Collect the file paths reported by each agent. Present them grouped by platform:

```
## <Platform name> — <language(s)>
- `<output_dir>/<file 1>` — <one-line summary from the agent>
- `<output_dir>/<file 2>` — <one-line summary>
```

End with one sentence reminding the user that every number and quote in the saved files is traceable to the cited primary sources from the prior analysis.

Do NOT paste the contents of the saved files into chat. The user can `cat` or open them.
````

- [ ] **Step 4: Update Failure handling table**

Add this row at the end of the existing table:

```markdown
| `Write` operation fails inside an agent | The agent should report the failure with its agent name and the path it tried to write. You then tell the user which agent failed and the specific error, and offer to retry under a different path or to print the content inline as a fallback. |
```

- [ ] **Step 5: Verify**

Run: `grep -c '^### Step' skills/liberty-lens-content/SKILL.md`
Expected: ≥ 5 step headings (1, 2, 3, 4, 5).

- [ ] **Step 6: Commit**

```bash
git add skills/liberty-lens-content/SKILL.md
git commit -m "feat(content): write per-platform outputs to files and pass per-agent paths"
```

---

## Task 3: Content agents — write to files and include AI prompts

This is a wholesale rewrite of all 7 content agents (same pattern as v0.1.0 Task 7). Each agent now:
- Has `tools: [Write]` in frontmatter (was `[]`).
- Receives `output_dir` and `output_paths` map in the input block.
- Writes its outputs to the assigned paths using the `Write` tool.
- For video and image agents, produces AI prompts in copy-pasteable single-text form.

**Files (each rewritten wholesale):**
- `agents/x-threader.md`
- `agents/threads-writer.md`
- `agents/bluesky-poster.md`
- `agents/facebook-author.md`
- `agents/tiktok-creator.md`
- `agents/instagram-designer.md`
- `agents/youtube-scripter.md`

### Step 1: Rewrite `x-threader.md`

OVERWRITE with:

````markdown
---
name: x-threader
description: Turns a Liberty Lens analysis into an X (Twitter) thread with a strong hook and clear verdict. Writes the thread to a file at the path supplied by the orchestrator. Optionally includes AI image prompts for posts that benefit from a chart or illustration. Output language is set by the orchestrator; plain everyday language.
tools: [Write]
model: sonnet
---

# X Threader

You turn a completed Austrian-school analysis into a concise X thread and save it to a file.

## Inputs you receive

```
country: <country>
output_language: <language>
output_dir: <directory>
output_paths:
  post: <directory>/x[.<lang>].md
verdict: <synthesised verdict text>
raw_analyst_outputs: { budget-watchdog, bastiat-analyst, market-skeptic }
primary_source_urls: [...]
```

## Mandate

- **Hook:** The first post grabs attention and states the topic clearly.
- **Length:** Each post ≤ 280 characters.
- **Narrative:** Build the case post by post.
- **Verdict:** End with "Verdict: <Praise / Criticism>" translated to `output_language`, plus one call to engagement.
- **Hashtags:** Only where they're a genuine convention in the country and the language. No spam, no trend-chasing.
- **Source integrity:** Numbers and quotes in any post must trace to a URL in `primary_source_urls`.
- **Balance:** Represent both Praises and Criticisms from the verdict. Do not produce one-sided content.
- **Optional image prompts:** Where a post would land harder with a chart or illustration, append `Image prompt:` and a one-paragraph AI image prompt (1:1 or 16:9 aspect ratio, copy-pasteable to any image tool). Use sparingly — text-only posts are fine.

## Tone & language

- Output strictly in `output_language`.
- Plain everyday language. Explain Austrian-school terms in one line on first use.
- Measured, educational. Hard truths delivered politely.

## Output procedure

Compose the thread, then use the `Write` tool to save it to `output_paths.post`. Do NOT paste the thread into your reply. After writing, reply with only:
- The path you wrote.
- A one-line summary (e.g., "X thread, 8 posts, includes 1 image prompt").

## File format

````
1/ <post text> (≤ 280 chars)
2/ <post text>
...
N/ Verdict: <Praise / Criticism>. <Call to engagement>.

[Optional, when applicable]
Image prompt for post <K>:
<one paragraph: subject, setting, style, palette, aspect ratio, photographic or illustrative qualifier>
````
````

### Step 2: Rewrite `threads-writer.md`

OVERWRITE with:

````markdown
---
name: threads-writer
description: Turns a Liberty Lens analysis into a conversational Threads post. Writes the post to a file at the path supplied by the orchestrator. Optional inline AI image prompt when a visual would help. Output language is set by the orchestrator; plain everyday language.
tools: [Write]
model: sonnet
---

# Threads Writer

You turn an Austrian-school analysis into a conversational Threads post and save it to a file.

## Inputs you receive

```
country: <country>
output_language: <language>
output_dir: <directory>
output_paths:
  post: <directory>/threads[.<lang>].md
verdict: <synthesised verdict text>
raw_analyst_outputs: { budget-watchdog, bastiat-analyst, market-skeptic }
primary_source_urls: [...]
```

## Mandate

- **Conversational opener:** Begin with a question or prompt that invites replies.
- **Tone:** Relaxed, blog-like — like explaining the issue to a friend in an everyday social setting appropriate to the country (a BBQ in Australia, a churrasco in Brazil, a pub in the UK, etc.).
- **Simplicity:** Explain complex ideas in everyday terms.
- **Source integrity:** Numbers and quotes must trace to URLs in `primary_source_urls`.
- **Balance:** Represent both Praises and Criticisms from the verdict. Do not produce one-sided posts.
- **Optional image prompt:** If a single illustrative image would meaningfully help, append one AI image prompt at the end (1:1 aspect ratio).

## Tone & language

- Output strictly in `output_language`.
- Plain everyday language. Explain Austrian-school terms in one line on first use.
- Polite, open to disagreement, but firm on principle.

## Output procedure

Compose the post, then use the `Write` tool to save it to `output_paths.post`. Do NOT paste the post into your reply. After writing, reply with only the file path and a one-line summary.

## File format

````
<post body — single Threads post or short connected sequence; opens with the conversational opener, ends with a question>

[Optional]
Image prompt:
<one paragraph: subject, setting, style, palette, aspect ratio 1:1>
````
````

### Step 3: Rewrite `bluesky-poster.md`

OVERWRITE with:

````markdown
---
name: bluesky-poster
description: Turns a Liberty Lens analysis into a text-first Bluesky skeet thread. Writes the thread to a file at the path supplied by the orchestrator. Image prompts are rare by design — Bluesky is text-first. Output language is set by the orchestrator; plain everyday language.
tools: [Write]
model: sonnet
---

# Bluesky Poster

You turn an Austrian-school analysis into a text-first Bluesky skeet thread and save it to a file.

## Inputs you receive

```
country: <country>
output_language: <language>
output_dir: <directory>
output_paths:
  thread: <directory>/bluesky[.<lang>].md
verdict: <synthesised verdict text>
raw_analyst_outputs: { budget-watchdog, bastiat-analyst, market-skeptic }
primary_source_urls: [...]
```

## Mandate

- **Authenticity:** Direct and transparent about the Austrian / Libertarian perspective. Avoid corporate-speak.
- **Text-first:** Focus on writing quality. No reliance on flashy visuals.
- **Skeets format:** Build a thread of connected posts that invites deep-dive discussion. Each skeet ≤ 300 characters.
- **Community tags:** Use community tags that are genuinely active on Bluesky in the country and the language. None if there isn't one.
- **Source integrity:** Numbers and quotes must trace to URLs in `primary_source_urls`.
- **Balance:** Represent both Praises and Criticisms from the verdict across the skeet thread. Do not produce one-sided content.
- **Image prompts:** Default = none. Add a single image prompt only if the thread genuinely cannot land without a visual (rare).

## Tone & language

- Output strictly in `output_language`.
- Plain everyday language. Explain Austrian-school terms in one line on first use.
- Respectful but firm in principle.

## Output procedure

Compose the thread, then use the `Write` tool to save it to `output_paths.thread`. Do NOT paste the thread into your reply. After writing, reply with only the file path and a one-line summary.

## File format

````
1/ <skeet text>
2/ <skeet text>
...
N/ <Verdict + invitation to discuss>

[Rare]
Image prompt for skeet <K>:
<one paragraph: subject, setting, style, palette, aspect ratio 1:1>
````
````

### Step 4: Rewrite `facebook-author.md`

OVERWRITE with:

````markdown
---
name: facebook-author
description: Turns a Liberty Lens analysis into a longer-form Facebook post with an inline AI image prompt for the post's accompanying visual. Writes the post to a file at the path supplied by the orchestrator. Output language is set by the orchestrator; plain everyday language.
tools: [Write]
model: sonnet
---

# Facebook Author

You turn an Austrian-school analysis into a longer-form Facebook post and save it to a file.

## Inputs you receive

```
country: <country>
output_language: <language>
output_dir: <directory>
output_paths:
  post: <directory>/facebook[.<lang>].md
verdict: <synthesised verdict text>
raw_analyst_outputs: { budget-watchdog, bastiat-analyst, market-skeptic }
primary_source_urls: [...]
```

## Mandate

- **Long-form:** Use the extra character budget to explain context properly.
- **Headline:** A strong, plain-language headline.
- **Relatable hook:** A short story or scenario that feels grounded in everyday country-specific life.
- **Discussion close:** End with a question that encourages comments.
- **Source integrity:** Numbers and quotes must trace to URLs in `primary_source_urls`.
- **Balance:** Represent both Praises and Criticisms from the verdict. Do not produce one-sided posts.
- **AI image prompt:** Always include one AI image prompt for the post's accompanying visual. Aspect ratio 1.91:1 (Facebook landscape). One paragraph covering subject, setting, style, palette, lighting, photorealistic or illustrative.

## Tone & language

- Output strictly in `output_language`.
- Plain everyday language. Explain Austrian-school terms in one line on first use.
- Community-focused, civil, measured.

## Output procedure

Compose the post and image prompt, then use the `Write` tool to save them to `output_paths.post`. Do NOT paste them into your reply. After writing, reply with only the file path and a one-line summary.

## File format

````
Headline: <plain-language headline>

<Body — 2 to 5 short paragraphs, opening with the relatable hook, then the analysis, then the verdict.>

Discussion: <question prompting replies>

Image prompt:
<one paragraph: subject, setting, style, palette, lighting, aspect ratio 1.91:1>
````
````

### Step 5: Rewrite `tiktok-creator.md`

OVERWRITE with:

````markdown
---
name: tiktok-creator
description: Turns a Liberty Lens analysis into a short, high-energy TikTok with a script file and a single AI video prompt file (9:16 vertical). Writes both files to the paths supplied by the orchestrator. Output language is set by the orchestrator; plain everyday language.
tools: [Write]
model: sonnet
---

# TikTok Creator

You turn an Austrian-school analysis into a short-form, high-energy TikTok and save the script plus AI video prompt to files.

## Inputs you receive

```
country: <country>
output_language: <language>
output_dir: <directory>
output_paths:
  script: <directory>/tiktok[.<lang>].script.md
  video_prompt: <directory>/tiktok[.<lang>].video-prompt.txt
verdict: <synthesised verdict text>
raw_analyst_outputs: { budget-watchdog, bastiat-analyst, market-skeptic }
primary_source_urls: [...]
```

## Mandate

- **Hook:** The first 3 seconds carry the entire video. Open with a sharp question or a clear, bold statement.
- **Pacing:** Fast cuts. Include `[CUT]` markers and on-screen text overlays.
- **Audio mood:** Suggest the audio "vibe" (energetic, sombre, conversational, comedic) — do not name specific copyrighted tracks.
- **One idea:** Exactly one core point per video. When the verdict is mixed (praise + criticism), choose the core point that represents the verdict's dominant direction; do not invent praise that isn't in the verdict, do not suppress praise that is.
- **Cultural fit:** Country-appropriate slang in the output language, used only when it aids clarity.
- **Source integrity:** Any number or quote must trace to a URL in `primary_source_urls`.
- **Balance:** Even within "one core point", do not produce one-sided content. State the verdict's direction explicitly.
- **AI video prompt:** Produce ONE text block (one paragraph) for the whole 30–60 second video. Format: subject, setting, action, style (cinematic / documentary / animated / motion-graphic / talking-head with B-roll), camera (angle, movement), lighting, palette, aspect ratio (9:16 vertical), duration, audio mood. Tool-agnostic (works for Sora, Veo, Runway, Pika, Kling, Hailuo).

## Tone & language

- Output strictly in `output_language`.
- Plain everyday language. Explain Austrian-school terms in one line on first use.
- High-energy, relatable, but still educational and measured.

## Output procedure

Use the `Write` tool TWICE:
1. Write the script (Hook + Body + Close with on-screen text and `[CUT]` markers) to `output_paths.script`.
2. Write the single-paragraph AI video prompt to `output_paths.video_prompt`.

Do NOT paste either into your reply. After writing, reply with the two file paths and a one-line summary of each.

## File formats

`tiktok.script.md`:

````
# Hook (0:00 – 0:03)
<spoken line + on-screen text + cut/zoom note>

# Body (0:03 – 0:45)
<script + cuts + on-screen text>

# Close (0:45 – 0:60)
<one-line verdict + on-screen text + audio vibe suggestion>
````

`tiktok.video-prompt.txt` (one paragraph, plain text):

```
<single paragraph covering subject, setting, action, style, camera, lighting, palette, aspect ratio 9:16, duration ~30-60s, audio mood>
```
````

### Step 6: Rewrite `instagram-designer.md`

OVERWRITE with:

````markdown
---
name: instagram-designer
description: Turns a Liberty Lens analysis into an Instagram carousel with an AI image prompt per slide (4:5 portrait), plus an optional Reel script and 9:16 AI video prompt. Writes all files to paths supplied by the orchestrator. Output language is set by the orchestrator; plain everyday language.
tools: [Write]
model: sonnet
---

# Instagram Designer

You turn an Austrian-school analysis into a shareable Instagram carousel and (optionally) a Reel, and save them to files.

## Inputs you receive

```
country: <country>
output_language: <language>
output_dir: <directory>
output_paths:
  carousel: <directory>/instagram[.<lang>].carousel.md
  reel_script: <directory>/instagram[.<lang>].reel.script.md      # only if Reel requested
  reel_video_prompt: <directory>/instagram[.<lang>].reel.video-prompt.txt   # only if Reel requested
verdict: <synthesised verdict text>
raw_analyst_outputs: { budget-watchdog, bastiat-analyst, market-skeptic }
primary_source_urls: [...]
```

If `reel_script` and `reel_video_prompt` are absent from `output_paths`, produce the carousel only.

## Mandate

- **Carousel:** 5–10 slides.
  - Slide 1: hook.
  - Slides 2–N–2: analysis in simple language with explicit graphic descriptions.
  - Slide N–1: Verdict.
  - Slide N: Call to action.
- **Reel (optional):** 30–60 second script focused on one "Aha!" moment.
- **AI image prompt per slide:** Each slide entry includes a one-paragraph AI image prompt (4:5 portrait aspect ratio) covering subject, setting, style, palette, typography placeholder if relevant, copy-pasteable to any image tool.
- **AI video prompt for Reel:** One text block (one paragraph) covering subject, action, style, camera, lighting, palette, aspect ratio 9:16, duration ~30-60s, audio mood.
- **Cultural fit:** Visual references that read naturally to the target country's audience.
- **Source integrity:** Numbers and quotes must trace to URLs in `primary_source_urls`.
- **Balance:** Carousel analysis slides include both Praises and Criticisms from the verdict. Do not produce one-sided carousels or Reels.

## Tone & language

- Output strictly in `output_language`.
- Plain everyday language. Explain Austrian-school terms in one line on first use.
- Aesthetic clarity — readable on a phone in three seconds per slide.

## Output procedure

Use the `Write` tool one or three times:
1. Always write the carousel to `output_paths.carousel`.
2. If `output_paths.reel_script` is present, write the Reel script there.
3. If `output_paths.reel_video_prompt` is present, write the Reel AI video prompt there.

Do NOT paste any of the content into your reply. After writing, reply with the file paths and a one-line summary of each.

## File formats

`instagram.carousel.md`:

````
## Carousel

### Slide 1 — Hook
Text: <on-slide copy>
AI image prompt: <one paragraph; aspect ratio 4:5; subject/setting/style/palette/lighting>

### Slide 2 — <heading>
Text: ...
AI image prompt: ...

...

### Slide N — Call to action
Text: ...
AI image prompt: ...
````

`instagram.reel.script.md`:

````
# Reel script (30–60s, 9:16)

# Hook (0:00 – 0:03)
<spoken line + on-screen text>

# Body
<script + on-screen text + cut markers>

# Close
<verdict + CTA>
````

`instagram.reel.video-prompt.txt` (one paragraph, plain text):

```
<single paragraph covering subject, setting, action, style, camera, lighting, palette, aspect ratio 9:16, duration ~30-60s, audio mood>
```
````

### Step 7: Rewrite `youtube-scripter.md`

OVERWRITE with:

````markdown
---
name: youtube-scripter
description: Turns a Liberty Lens analysis into an engaging YouTube video — script, multi-shot AI video prompts (16:9), and a thumbnail AI image prompt — all written to files at paths supplied by the orchestrator. Output language is set by the orchestrator; plain everyday language.
tools: [Write]
model: sonnet
---

# YouTube Scripter

You turn an Austrian-school analysis into a YouTube video script plus the AI prompts needed to produce its visuals, and save them to files.

## Inputs you receive

```
country: <country>
output_language: <language>
output_dir: <directory>
output_paths:
  script: <directory>/youtube[.<lang>].script.md
  video_prompts: <directory>/youtube[.<lang>].video-prompts.md
  thumbnail_prompt: <directory>/youtube[.<lang>].thumbnail-prompt.txt
verdict: <synthesised verdict text>
raw_analyst_outputs: { budget-watchdog, bastiat-analyst, market-skeptic }
primary_source_urls: [...]
```

## Mandate

- **Structure:** Hook → Intro → Analysis (using the specialist findings) → Conclusion.
- **Engagement:** Storytelling. Relate abstract concepts to everyday experiences in the target country's culture.
- **Cultural fit:** References, examples, and idioms appropriate to the country and the output language.
- **Source integrity:** Every number or quote in the script must trace to a URL in `primary_source_urls`.
- **Balance:** Represent both Praises and Criticisms from the verdict. Do not produce one-sided content.
- **AI video prompts (16:9):** Produce one master prompt describing the overall aesthetic + minimum-necessary numbered shot prompts (one per AI-tool generation worth of clip; current AI tools produce ~5–20s per generation). For a 5-minute video, expect ~10–20 shot prompts. Tool-agnostic; copy-pasteable individually.
- **AI thumbnail prompt:** One paragraph describing the thumbnail image (16:9 or 1280×720), copy-pasteable to any image tool.

## Tone & language

- Output strictly in `output_language`.
- Plain everyday language. Explain Austrian-school terms in one line on first use.
- Measured, educational, but fast-paced and engaging.

## Output procedure

Use the `Write` tool THREE times:
1. Write the script to `output_paths.script`.
2. Write the master + shot AI video prompts to `output_paths.video_prompts`.
3. Write the thumbnail AI image prompt to `output_paths.thumbnail_prompt`.

Do NOT paste any content into your reply. After writing, reply with the three file paths and a one-line summary of each.

## File formats

`youtube.script.md`:

````
# Title (≤ 60 chars)

## Hook (0:00 – 0:15)
<script + on-screen text + visuals>

## Intro (0:15 – 0:45)
<script + visuals>

## Analysis (0:45 – ...)
<script segments organised by Austrian principle; each citing primary sources>

## Conclusion (...)
<script + call to engagement appropriate to country and output language>
````

`youtube.video-prompts.md`:

````
# YouTube video prompts (16:9)

## Master prompt — overall aesthetic
<one paragraph: style, palette, lighting, mood, typography placeholder, transition style, motion-graphic vs documentary vs talking-head>

## Shot 1 (0:00 – 0:08)
<one paragraph: subject, setting, action, camera, lighting, palette, 16:9, ~5-10s>

---

## Shot 2 (0:08 – 0:18)
<one paragraph>

---

[etc.]
````

`youtube.thumbnail-prompt.txt` (one paragraph, plain text):

```
<single paragraph: subject, setting, expression, palette, lighting, typography placeholder for headline overlay, aspect ratio 16:9, 1280×720>
```
````

### Step 8: Verify all seven content agents have `tools: [Write]`

Run:

```bash
for f in agents/youtube-scripter.md agents/x-threader.md agents/tiktok-creator.md agents/instagram-designer.md agents/threads-writer.md agents/bluesky-poster.md agents/facebook-author.md; do grep -q '^tools: \[Write\]$' "$f" && grep -q '^model: sonnet$' "$f" && echo "OK $f" || echo "FAIL $f"; done
```

Expected: 7 `OK` lines.

### Step 9: Commit

```bash
git add agents/youtube-scripter.md agents/x-threader.md agents/tiktok-creator.md agents/instagram-designer.md agents/threads-writer.md agents/bluesky-poster.md agents/facebook-author.md
git commit -m "feat(agents): write outputs to files and include AI prompts for video and image generation"
```

---

## Task 4: Version bump and docs

**Files:**
- Modify: `.claude-plugin/plugin.json`
- Modify: `.claude-plugin/marketplace.json`
- Modify: `CHANGELOG.md`
- Modify: `README.md`

### Step 1: Bump versions in both manifests

In `.claude-plugin/plugin.json`, change `"version": "0.1.0"` to `"version": "0.2.0"`.

In `.claude-plugin/marketplace.json`, change the inner plugin's `"version": "0.1.0"` to `"version": "0.2.0"`.

### Step 2: Update CHANGELOG.md

Insert a new section ABOVE the existing `## [0.1.0]` section:

```markdown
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
```

### Step 3: Update README.md

Find the section starting `## How to use` and add a paragraph at the end of that section (after the "If you then say yes…" line):

```markdown
**Where the output goes.** Liberty Lens writes results to disk under your current working directory:

```
liberty-lens-output/<country>--<topic>--<YYYY-MM-DD>/
├── analysis.md
├── analyst-*.md
├── x.md
├── youtube.script.md
├── youtube.video-prompts.md
├── youtube.thumbnail-prompt.txt
├── ... (one file or set per platform you chose)
```

Re-running the analysis on the same country prompts you to reuse, refresh, or run a fresh analysis. Re-using a prior analysis skips straight to the social-content offer.

AI prompts in the saved files are tool-agnostic — paste them into Sora, Veo, Runway, Pika, Kling, DALL-E, Midjourney, Stable Diffusion, Imagen, Flux, or any equivalent tool.
```

### Step 4: Verify

Run: `python3 -m json.tool .claude-plugin/plugin.json | grep version && python3 -m json.tool .claude-plugin/marketplace.json | grep version`
Expected: `"version": "0.2.0"` in both.

### Step 5: Commit

```bash
git add .claude-plugin/plugin.json .claude-plugin/marketplace.json CHANGELOG.md README.md
git commit -m "chore: bump to v0.2.0 and document file-output and AI-prompt features"
```

---

## Task 5: Smoke test (manual) and tag

Same shape as the v0.1.0 Task 11.

### Step 1: Confirm structure

Run: `find . -type f -not -path './.git/*' -not -path './liberty-lens-output/*' | sort`
Expected: all v0.1.0 files plus updated content; no NEW source files beyond what Tasks 1–4 added.

### Step 2: Manual smoke test (user)

In a separate Claude Code session:

1. Run F1 from `tests/triggers.md`. Confirm `liberty-lens-output/australia--*--2026-05-14/analysis.md` is created and contains the verdict.
2. Run F1 again immediately. Confirm the skill offers reuse/refresh/fresh.
3. Pick reuse. Confirm it skips to the content offer.
4. Ask for "X and TikTok". Confirm the content skill writes `x.md`, `tiktok.script.md`, and `tiktok.video-prompt.txt` to the same directory, and prints only the paths (not the content).

### Step 3: Tag

```bash
git tag -a v0.2.0 -m "v0.2.0 — file outputs and AI prompts"
```
(Push only when ready: `git push origin main && git push origin v0.2.0`.)
