# Liberty Lens Plugin — v0.4.0 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:subagent-driven-development. Steps use checkbox (`- [ ]`) syntax.

**Goal:** v0.4.0 separates the prompt-generation layer (content agents producing portable text artefacts) from the actual video-rendering layer (a new skill plus scripts that drive `mlx-video`, Bark, and Audiocraft on the user's Mac). Narration (Bark) and music (Audiocraft MusicGen) are added to the rendering pipeline. Per-platform mixing reflects social-media norms.

**Architecture (three layers):**

| Layer | Responsibility | Components |
|---|---|---|
| Analysis | Austrian-lens verdict from primary sources | `liberty-lens-analysis` skill, 3 analyst agents (unchanged) |
| Content generation | Portable text artefacts (scripts + AI prompts) | `liberty-lens-content` skill (unchanged), 7 content agents (3 video agents updated minimally for narration + music prompt fields) |
| Video production | Render actual `.mp4` from saved prompts | New `liberty-lens-video` skill, plus `scripts/` (generate_narration.py, generate_music.py, parse_script.py, updated generate_video.py + parse_prompts.py) |

**Tech additions:**
- [`bark`](https://github.com/suno-ai/bark) — Suno Bark TTS (PyTorch, MPS-friendly).
- [`audiocraft`](https://github.com/facebookresearch/audiocraft) — Meta MusicGen (PyTorch, MPS-friendly).
- `scipy` — WAV writing.
- `ffmpeg` (already required) — audio mux + concat + loop.

**Working directory:** `/Users/luizb/code/personal/liberty-lens` (git on `main`, last v0.3.0 commit `c0a97e0`, tag `v0.3.0`).

**Versioning:** v0.3.0 → v0.4.0 (additive: new skill + new scripts; small change to 3 content agents' script-file format).

**Per-platform mixing defaults:**

| Platform | Music dB | Narration dB | Music duration policy |
|---|---|---|---|
| `tiktok` | −10 dB | 0 dB | Generate up to 30 s of MusicGen; loop with crossfade if video > 30 s |
| `instagram-reel` | −10 dB | 0 dB | Same as TikTok |
| `youtube` | −20 dB | 0 dB | Same as TikTok |

Defaults are overridable via `--music-volume DB` on `generate_video.py`.

**Bark voice preset default map (overridable via `--voice-preset`):**

| Language family (BCP-47 prefix) | Default preset |
|---|---|
| en | `v2/en_speaker_6` |
| pt | `v2/pt_speaker_3` |
| fr | `v2/fr_speaker_3` |
| es | `v2/es_speaker_4` |
| de | `v2/de_speaker_3` |
| ja | `v2/ja_speaker_3` |
| zh | `v2/zh_speaker_3` |
| ko | `v2/ko_speaker_3` |
| (anything else) | `v2/en_speaker_6` (English fallback; user should override) |

---

## Task 1: Update the 3 video content agents — narration field + music prompt block

**Files:**
- Modify: `agents/tiktok-creator.md`
- Modify: `agents/instagram-designer.md`
- Modify: `agents/youtube-scripter.md`

Two structural changes per file:
1. **Script file format** — each `Shot N:` block now contains explicit `Narration:`, `On-screen text:`, `Direction:` fields (was a single mixed line).
2. **Video-prompts file format** — adds a `## Music prompt — for MusicGen` block immediately after the `## Master prompt — overall aesthetic` block. One paragraph describing genre, tempo, instrumentation, mood, for the whole video.

Mandate text gains:
- "Narration is the spoken line that will be sent to Bark for text-to-speech. Keep it natural-sounding for spoken delivery (contractions, simple sentence structure, no parenthetical asides)."
- "Music prompt is the text that goes to Audiocraft MusicGen. One paragraph describing genre, tempo, instrumentation, mood. Tool-agnostic."

### Step 1: Rewrite `agents/tiktok-creator.md`

OVERWRITE with:

````markdown
---
name: tiktok-creator
description: Turns a Liberty Lens analysis into a short TikTok with a structured script file (per-shot narration + on-screen text + direction) and a multi-shot AI video prompts file (9:16 vertical, 8 seconds per shot, with master + music + shot prompts). Writes both files to the paths supplied by the orchestrator. Output language is set by the orchestrator; plain everyday language.
tools: [Write]
model: sonnet
---

# TikTok Creator

You turn an Austrian-school analysis into a short-form, high-energy TikTok and save the script plus AI prompts to files. Current AI video tools (Sora, Veo, Runway, Pika, Kling, Hailuo, and mlx-video's LTX-2/Wan2.2) generate ~8 seconds per call. Bark (TTS) reads the per-shot Narration. Audiocraft MusicGen reads the Music prompt.

## Inputs you receive

```
country: <country>
output_language: <language>
output_dir: <directory>
output_paths:
  script: <directory>/tiktok[.<lang>].script.md
  video_prompts: <directory>/tiktok[.<lang>].video-prompts.md
verdict: <synthesised verdict text>
raw_analyst_outputs: { budget-watchdog, bastiat-analyst, market-skeptic }
primary_source_urls: [...]
```

## Mandate

- **Hook:** The first 3 seconds carry the entire video. Open with a sharp question or a clear, bold statement.
- **Pacing:** Fast cuts. Each shot is 8 seconds; the video is 4–8 shots (30–60 s total).
- **Narration (per shot):** The Narration line is the spoken text Bark will read. Keep it natural for spoken delivery — contractions, simple sentence structure, no parenthetical asides, no on-screen-text duplication. Around 15–25 words per 8-second shot is comfortable; under-fill rather than over-fill.
- **On-screen text (per shot):** Short overlay text, distinct from the narration. ALL CAPS is fine for emphasis.
- **Direction (per shot):** Brief camera/cut/zoom note. Not for Bark, not for MusicGen; just for the human producer or for tools that need it.
- **Audio mood (per shot, inside the video-prompts file):** "Vibe" descriptor — energetic, sombre, conversational, comedic. Not a specific track.
- **One idea:** Exactly one core point per video. When the verdict is mixed, choose the core point that represents the verdict's dominant direction; do not invent praise, do not suppress praise.
- **Cultural fit:** Country-appropriate slang in the output language, used only when it aids clarity.
- **Source integrity:** Any number or quote spoken in Narration must trace to a URL in `primary_source_urls`.
- **Balance:** Even within "one core point", state the verdict's direction explicitly. Do not produce one-sided content.
- **AI video prompts (9:16, 8 s per shot):** Master prompt (overall aesthetic) + 4–8 numbered `## Shot N` paragraphs. Each shot prompt covers subject, setting, action, camera, lighting, palette, aspect ratio 9:16, duration 8 s, audio mood. Tool-agnostic.
- **Music prompt:** One paragraph for Audiocraft MusicGen. Describes genre, tempo, instrumentation, mood for the whole video. Music will play under the narration at TikTok's typical mix level (−10 dB).

## Tone & language

- Output strictly in `output_language`.
- Plain everyday language. Explain Austrian-school terms in one line on first use in narration.
- High-energy, relatable, but still educational and measured.

## Output procedure

Use the `Write` tool TWICE:
1. Write the structured script (Hook + Body + Close with explicit Narration / On-screen text / Direction per shot) to `output_paths.script`.
2. Write the master + music + numbered 8-second shot prompts to `output_paths.video_prompts`.

Do NOT paste either into your reply. After writing, reply with the two file paths and a one-line summary of each (including shot count).

## File formats

`tiktok.script.md`:

````
# Hook (0:00 – 0:08)
Shot 1:
  Narration: "<spoken line for Bark>"
  On-screen text: <short overlay>
  Direction: <camera/cut note>

# Body (0:08 – 0:48)
Shot 2:
  Narration: "..."
  On-screen text: ...
  Direction: ...

Shot 3:
  Narration: "..."
  On-screen text: ...
  Direction: ...

[etc., one block per shot]

# Close (...)
Shot N:
  Narration: "<one-line verdict>"
  On-screen text: VERDICT
  Direction: ...
````

`tiktok.video-prompts.md`:

````
# TikTok video prompts (9:16, 8s per shot)

## Master prompt — overall aesthetic
<paragraph: style, palette, lighting, mood, typography placeholder, transition style, motion-graphic vs documentary vs talking-head>

## Music prompt — for MusicGen
<paragraph: genre, tempo (BPM), instrumentation, mood for the whole video>

## Shot 1 (0:00 – 0:08)
<paragraph: subject, setting, action, camera, lighting, palette, 9:16, 8s, audio mood>

---

## Shot 2 (0:08 – 0:16)
<paragraph>

---

[etc., up to 8 shots]
````
````

### Step 2: Rewrite `agents/instagram-designer.md`

OVERWRITE with:

````markdown
---
name: instagram-designer
description: Turns a Liberty Lens analysis into an Instagram carousel (with an AI image prompt per slide, 4:5 portrait) and an optional Reel (with structured per-shot Narration/On-screen text/Direction script plus multi-shot 9:16 AI video prompts including a Music prompt, 8 seconds per shot). Writes all files to paths supplied by the orchestrator. Output language is set by the orchestrator; plain everyday language.
tools: [Write]
model: sonnet
---

# Instagram Designer

You turn an Austrian-school analysis into a shareable Instagram carousel and (optionally) a Reel, and save them to files. Current AI video tools generate ~8 seconds per call; Reels are composed of multiple 8-second shots stitched together. Bark TTS reads the per-shot Narration. Audiocraft MusicGen reads the Music prompt.

## Inputs you receive

```
country: <country>
output_language: <language>
output_dir: <directory>
output_paths:
  carousel: <directory>/instagram[.<lang>].carousel.md
  reel_script: <directory>/instagram[.<lang>].reel.script.md           # only if Reel requested
  reel_video_prompts: <directory>/instagram[.<lang>].reel.video-prompts.md  # only if Reel requested
verdict: <synthesised verdict text>
raw_analyst_outputs: { budget-watchdog, bastiat-analyst, market-skeptic }
primary_source_urls: [...]
```

If `reel_script` and `reel_video_prompts` are absent from `output_paths`, produce the carousel only.

## Mandate

- **Carousel:** 5–10 slides.
  - Slide 1: hook.
  - Slides 2–N–2: analysis in simple language with explicit graphic descriptions.
  - Slide N–1: Verdict.
  - Slide N: Call to action.
- **Reel (optional):** 30–60 second script composed of 4–8 shots of 8 seconds each, focused on one "Aha!" moment.
- **Reel Narration (per shot):** The Narration line is the spoken text Bark will read. Natural for spoken delivery, ~15–25 words per 8-second shot, no on-screen-text duplication, no parenthetical asides.
- **Reel On-screen text / Direction (per shot):** Short overlay copy; brief camera/cut note.
- **AI image prompt per slide (carousel):** Each slide entry includes a one-paragraph AI image prompt (4:5 portrait aspect ratio) covering subject, setting, style, palette, typography placeholder if relevant, copy-pasteable to any image tool.
- **AI video prompts for Reel (9:16, 8 s per shot):** Master prompt + 4–8 numbered `## Shot N` paragraphs. Each shot prompt covers subject, setting, action, camera, lighting, palette, aspect ratio 9:16, duration 8 s, audio mood.
- **Music prompt (Reel):** One paragraph for Audiocraft MusicGen. Genre, tempo, instrumentation, mood for the whole Reel. Music plays under narration at Reel's typical mix level (−10 dB).
- **Cultural fit:** Visual references that read naturally to the target country's audience.
- **Source integrity:** Numbers and quotes spoken or shown must trace to URLs in `primary_source_urls`.
- **Balance:** Carousel analysis slides include both Praises and Criticisms from the verdict. Reels are not one-sided either.

## Tone & language

- Output strictly in `output_language`.
- Plain everyday language. Explain Austrian-school terms in one line on first use.
- Aesthetic clarity — readable on a phone in three seconds per slide.

## Output procedure

Use the `Write` tool one or three times:
1. Always write the carousel to `output_paths.carousel`.
2. If `output_paths.reel_script` is present, write the Reel script there.
3. If `output_paths.reel_video_prompts` is present, write the master + music + shot prompts there.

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

# Hook (0:00 – 0:08)
Shot 1:
  Narration: "<spoken line for Bark>"
  On-screen text: <short overlay>
  Direction: <camera/cut note>

# Body
Shot 2:
  Narration: "..."
  On-screen text: ...
  Direction: ...

[etc.]

# Close
Shot N:
  Narration: "<verdict + CTA>"
  On-screen text: ...
  Direction: ...
````

`instagram.reel.video-prompts.md`:

````
# Instagram Reel video prompts (9:16, 8s per shot)

## Master prompt — overall aesthetic
<paragraph: style, palette, lighting, mood, transition style>

## Music prompt — for MusicGen
<paragraph: genre, tempo (BPM), instrumentation, mood>

## Shot 1 (0:00 – 0:08)
<paragraph: subject, setting, action, camera, lighting, palette, 9:16, 8s, audio mood>

---

## Shot 2 (0:08 – 0:16)
<paragraph>

---

[etc., up to 8 shots]
````
````

### Step 3: Rewrite `agents/youtube-scripter.md`

OVERWRITE with:

````markdown
---
name: youtube-scripter
description: Turns a Liberty Lens analysis into an engaging YouTube video — structured script (per-shot Narration/On-screen text/Direction), multi-shot AI video prompts (16:9, 8 seconds per shot) with Master and Music prompt blocks, and a thumbnail AI image prompt — all written to files at paths supplied by the orchestrator. Output language is set by the orchestrator; plain everyday language.
tools: [Write]
model: sonnet
---

# YouTube Scripter

You turn an Austrian-school analysis into a YouTube video script plus the AI prompts needed to produce its visuals and audio, and save them to files. Current AI video tools generate ~8 seconds per call. Bark TTS reads the per-shot Narration. Audiocraft MusicGen reads the Music prompt.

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
- **Narration (per shot):** The Narration line is the spoken text Bark will read. Natural for spoken delivery, ~15–25 words per 8-second shot, no on-screen-text duplication, no parenthetical asides.
- **On-screen text / Direction (per shot):** Short overlay copy; brief visual/camera note.
- **Engagement:** Storytelling. Relate abstract concepts to everyday experiences in the target country's culture.
- **Cultural fit:** References, examples, and idioms appropriate to the country and the output language.
- **Source integrity:** Every number or quote in the narration must trace to a URL in `primary_source_urls`.
- **Balance:** Represent both Praises and Criticisms from the verdict. Do not produce one-sided content.
- **AI video prompts (16:9, 8 s per shot):** Master prompt + as many numbered `## Shot N` paragraphs as the script needs. Each shot capped at 8 s. For a 5-minute video, expect roughly 35–40 shots. Each shot prompt covers subject, setting, action, camera, lighting, palette, aspect ratio 16:9, duration 8 s, audio mood.
- **Music prompt:** One paragraph for Audiocraft MusicGen. Genre, tempo, instrumentation, mood for the whole video. Music plays under narration at YouTube's typical mix level (−20 dB, ambient bed).
- **AI thumbnail prompt:** One paragraph describing the thumbnail image (16:9 / 1280×720), copy-pasteable to any image tool.

## Tone & language

- Output strictly in `output_language`.
- Plain everyday language. Explain Austrian-school terms in one line on first use.
- Measured, educational, but fast-paced and engaging.

## Output procedure

Use the `Write` tool THREE times:
1. Write the structured script (Hook + Intro + Analysis + Conclusion sections, each with `Shot N: { Narration, On-screen text, Direction }` blocks) to `output_paths.script`.
2. Write the master + music + 8-second shot AI video prompts to `output_paths.video_prompts`.
3. Write the thumbnail AI image prompt to `output_paths.thumbnail_prompt`.

Do NOT paste any content into your reply. After writing, reply with the three file paths and a one-line summary of each (including shot count).

## File formats

`youtube.script.md`:

````
# Title (≤ 60 chars)

## Hook (0:00 – 0:08)
Shot 1:
  Narration: "<spoken line for Bark>"
  On-screen text: <short overlay>
  Direction: <visual note>

## Intro (0:08 – 0:40)
Shot 2:
  Narration: "..."
  On-screen text: ...
  Direction: ...

Shot 3:
  Narration: "..."
  On-screen text: ...
  Direction: ...

[etc.]

## Analysis (...)
Shot K:
  Narration: "<script segment with primary-source citation>"
  On-screen text: ...
  Direction: ...

[etc., one block per ~8s of spoken content]

## Conclusion (...)
Shot N:
  Narration: "<call to engagement>"
  On-screen text: ...
  Direction: ...
````

`youtube.video-prompts.md`:

````
# YouTube video prompts (16:9, 8s per shot)

## Master prompt — overall aesthetic
<paragraph: style, palette, lighting, mood, typography placeholder, transition style, motion-graphic vs documentary vs talking-head>

## Music prompt — for MusicGen
<paragraph: genre, tempo (BPM), instrumentation, mood for an ambient bed under narration>

## Shot 1 (0:00 – 0:08)
<paragraph: subject, setting, action, camera, lighting, palette, 16:9, 8s, audio mood>

---

## Shot 2 (0:08 – 0:16)
<paragraph>

---

[etc.]
````

`youtube.thumbnail-prompt.txt` (one paragraph, plain text):

```
<single paragraph: subject, setting, expression, palette, lighting, typography placeholder for headline overlay, aspect ratio 16:9, 1280×720>
```
````

### Step 4: Verify

```
for f in agents/tiktok-creator.md agents/instagram-designer.md agents/youtube-scripter.md; do grep -q 'Music prompt' "$f" && grep -q 'Bark' "$f" && grep -q 'Narration' "$f" && echo "OK $f" || echo "FAIL $f"; done
```

Expected: 3 `OK` lines.

### Step 5: Commit

```
git add agents/tiktok-creator.md agents/instagram-designer.md agents/youtube-scripter.md
git commit -m "feat(agents): add structured Narration field and Music prompt block for audio pipeline"
```

---

## Task 2: New skill `liberty-lens-video`

**Files:**
- Create: `skills/liberty-lens-video/SKILL.md`

This skill orchestrates the actual video rendering by calling the local automation scripts.

### Step 1: Write the file

Write `/Users/luizb/code/personal/liberty-lens/skills/liberty-lens-video/SKILL.md`:

````markdown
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
Use `Bash` to check:

```
which ffmpeg && python3 -c "import mlx_video" 2>&1 && python3 -c "from bark import generate_audio" 2>&1 && python3 -c "from audiocraft.models import MusicGen" 2>&1
```

- If `ffmpeg` is missing, tell the user `brew install ffmpeg` and stop.
- If `mlx-video` is missing, tell the user `pip install git+https://github.com/Blaizzy/mlx-video.git` and stop.
- If `bark` is missing, tell the user `pip install git+https://github.com/suno-ai/bark.git` and offer to render with `--no-narration` instead. Wait for the user's answer.
- If `audiocraft` is missing, tell the user `pip install audiocraft` and offer to render with `--no-music` instead. Wait for the user's answer.

### Step 4 — Render each (platform, lang) in sequence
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
- `<output_dir>/instagram-reel.video.mp4` — skipped: bark not installed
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
````

### Step 2: Verify

```
head -2 skills/liberty-lens-video/SKILL.md | grep -q '^---$' && echo OK
grep -c '^### Step' skills/liberty-lens-video/SKILL.md
```
Expected: `OK`, then ≥ 5 step headings.

### Step 3: Commit

```
git add skills/liberty-lens-video/SKILL.md
git commit -m "feat(skill): add liberty-lens-video skill to orchestrate local rendering pipeline"
```

---

## Task 3: Parsers — `parse_script.py` (new) and `parse_prompts.py` (extended)

**Files:**
- Create: `scripts/parse_script.py`
- Modify: `scripts/parse_prompts.py`

### Step 1: Write `scripts/parse_script.py`

Write the file:

```python
"""Parser for Liberty Lens <platform>.script.md files (v0.4.0+ structured format).

Each shot is a block of the form:

    Shot N:
      Narration: "<spoken line>"
      On-screen text: <overlay>
      Direction: <camera/cut note>

Section headings (`# Hook`, `# Body`, `# Close`, `## Hook`, `## Intro`, etc.)
are tolerated and ignored — only the `Shot N:` blocks are extracted.

Used by `generate_narration.py` to extract the per-shot Narration line for Bark.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path


@dataclass
class ScriptShot:
    number: int
    narration: str
    on_screen_text: str
    direction: str


_SHOT_RE = re.compile(
    r"^Shot\s+(\d+)\s*:\s*$\n"
    r"((?:^[ \t]+.+\n?)+)",
    re.MULTILINE,
)
_FIELD_RE = re.compile(r"^\s*([A-Z][A-Za-z- ]+?):\s*(.*?)\s*$")


def _strip_quotes(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
        return value[1:-1]
    return value


def parse(path: Path) -> list[ScriptShot]:
    text = path.read_text(encoding="utf-8")
    shots: list[ScriptShot] = []
    for match in _SHOT_RE.finditer(text):
        number = int(match.group(1))
        body = match.group(2)
        fields: dict[str, str] = {}
        for line in body.splitlines():
            field_match = _FIELD_RE.match(line)
            if not field_match:
                continue
            key = field_match.group(1).strip().lower().replace(" ", "_")
            fields[key] = _strip_quotes(field_match.group(2))
        shots.append(
            ScriptShot(
                number=number,
                narration=fields.get("narration", ""),
                on_screen_text=fields.get("on-screen_text", "")
                or fields.get("on_screen_text", ""),
                direction=fields.get("direction", ""),
            )
        )
    return shots


if __name__ == "__main__":
    import argparse
    import json
    import sys

    ap = argparse.ArgumentParser(description="Parse a Liberty Lens <platform>.script.md file")
    ap.add_argument("path", type=Path)
    args = ap.parse_args()
    parsed = parse(args.path)
    json.dump(
        [
            {
                "number": s.number,
                "narration": s.narration,
                "on_screen_text": s.on_screen_text,
                "direction": s.direction,
            }
            for s in parsed
        ],
        sys.stdout,
        indent=2,
        ensure_ascii=False,
    )
    sys.stdout.write("\n")
```

### Step 2: Update `scripts/parse_prompts.py` to extract the Music prompt block

Read the existing file. Add a `music_prompt` field to `PromptsFile` and extract it.

OLD `PromptsFile` dataclass:

```python
@dataclass
class PromptsFile:
    header: str
    master_prompt: str
    shots: list[Shot]
```

NEW:

```python
@dataclass
class PromptsFile:
    header: str
    master_prompt: str
    music_prompt: str
    shots: list[Shot]
```

After the existing `_MASTER_RE` definition, ADD:

```python
_MUSIC_RE = re.compile(
    r"^## Music prompt[^\n]*\n+(.+?)(?=^## Shot \d+|^## Master prompt|\Z)",
    re.MULTILINE | re.DOTALL,
)
```

Inside `parse()`, after `master_prompt = master_match.group(1).strip()`, ADD:

```python
music_match = _MUSIC_RE.search(text)
music_prompt = music_match.group(1).strip() if music_match else ""
```

And update the `return PromptsFile(...)` to pass `music_prompt=music_prompt`. Final form:

```python
return PromptsFile(
    header=header,
    master_prompt=master_prompt,
    music_prompt=music_prompt,
    shots=shots,
)
```

In the `if __name__ == "__main__":` block, update the JSON output dict to include `"music_prompt": parsed.music_prompt`.

### Step 3: Verify

```
python3 scripts/parse_script.py --help > /dev/null 2>&1 && echo OK-script
python3 scripts/parse_prompts.py --help > /dev/null 2>&1 && echo OK-prompts
```

Sanity test with a sample script:

```
mkdir -p /tmp/v04
cat > /tmp/v04/sample.script.md <<'EOF'
# Hook (0:00 – 0:08)
Shot 1:
  Narration: "Have you ever wondered what a budget really costs you?"
  On-screen text: WHAT A BUDGET COSTS
  Direction: Close-up zoom

Shot 2:
  Narration: "Let's find out."
  On-screen text: LET'S FIND OUT
  Direction: Quick pan
EOF
python3 scripts/parse_script.py /tmp/v04/sample.script.md
```

Expected: JSON array with two objects, narration fields populated without surrounding quotes.

Sanity test the updated prompts parser:

```
cat > /tmp/v04/sample.video-prompts.md <<'EOF'
# Sample video prompts (9:16, 8s per shot)

## Master prompt — overall aesthetic
Cinematic, warm palette.

## Music prompt — for MusicGen
Lofi hip-hop, 90 BPM, mellow electric piano, relaxed.

## Shot 1 (0:00 – 0:08)
A close-up of a coffee cup.
EOF
python3 scripts/parse_prompts.py /tmp/v04/sample.video-prompts.md
```

Expected: JSON includes a non-empty `music_prompt` field.

### Step 4: Commit

```
git add scripts/parse_script.py scripts/parse_prompts.py
git commit -m "feat(scripts): add parse_script.py and extract Music prompt in parse_prompts.py"
```

---

## Task 4: Audio scripts — `generate_narration.py` (Bark) and `generate_music.py` (MusicGen)

**Files:**
- Create: `scripts/generate_narration.py`
- Create: `scripts/generate_music.py`

### Step 1: Write `scripts/generate_narration.py`

```python
"""Generate per-shot narration WAVs from a Liberty Lens <platform>.script.md file using Bark.

Usage:
    python scripts/generate_narration.py \\
        --script <output_dir>/tiktok.script.md \\
        --output-dir <output_dir>/clips/tiktok \\
        [--lang en-AU] [--voice-preset v2/en_speaker_6]

For each `Shot N:` block in the script, writes `<output_dir>/clips/<platform>/shot-NN.narration.wav`.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from parse_script import parse  # local sibling import

LANG_TO_PRESET: dict[str, str] = {
    "en": "v2/en_speaker_6",
    "pt": "v2/pt_speaker_3",
    "fr": "v2/fr_speaker_3",
    "es": "v2/es_speaker_4",
    "de": "v2/de_speaker_3",
    "ja": "v2/ja_speaker_3",
    "zh": "v2/zh_speaker_3",
    "ko": "v2/ko_speaker_3",
}
DEFAULT_PRESET = "v2/en_speaker_6"


def preset_for_lang(lang: str | None) -> str:
    if not lang:
        return DEFAULT_PRESET
    prefix = lang.split("-", 1)[0].lower()
    return LANG_TO_PRESET.get(prefix, DEFAULT_PRESET)


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate per-shot narration WAVs with Bark")
    ap.add_argument("--script", type=Path, required=True, help="Path to the <platform>.script.md file")
    ap.add_argument("--output-dir", type=Path, required=True, help="Directory to write shot-NN.narration.wav into")
    ap.add_argument("--lang", help="BCP-47 language tag (e.g. en-AU); used to pick a default Bark voice preset")
    ap.add_argument("--voice-preset", help="Override the Bark voice preset (e.g. v2/en_speaker_6)")
    ap.add_argument("--dry-run", action="store_true", help="Print plan, don't load Bark or write files")
    args = ap.parse_args()

    preset = args.voice_preset or preset_for_lang(args.lang)
    print(f"Voice preset: {preset}", file=sys.stderr)

    shots = parse(args.script)
    if not shots:
        print(f"No shots found in {args.script}", file=sys.stderr)
        return 1

    args.output_dir.mkdir(parents=True, exist_ok=True)

    if args.dry_run:
        for shot in shots:
            path = args.output_dir / f"shot-{shot.number:02d}.narration.wav"
            print(f"[dry-run] Shot {shot.number}: would synth {len(shot.narration)} chars → {path}")
            print(f"  Text: {shot.narration!r}")
        return 0

    # Lazy import — Bark loads several large models on first use.
    try:
        from bark import SAMPLE_RATE, generate_audio, preload_models
        from scipy.io.wavfile import write as write_wav
    except ImportError as exc:
        print(
            "Bark or scipy not installed. Install with:\n"
            "  pip install git+https://github.com/suno-ai/bark.git scipy",
            file=sys.stderr,
        )
        return 2

    print("Preloading Bark models (first run downloads several GB)...", file=sys.stderr)
    preload_models()

    for shot in shots:
        if not shot.narration:
            print(f"Shot {shot.number}: empty Narration field, skipping", file=sys.stderr)
            continue
        print(f"Shot {shot.number}: synthesising {len(shot.narration)} chars...", file=sys.stderr)
        audio_array = generate_audio(shot.narration, history_prompt=preset)
        out_path = args.output_dir / f"shot-{shot.number:02d}.narration.wav"
        write_wav(str(out_path), SAMPLE_RATE, audio_array)
        print(f"  wrote {out_path}", file=sys.stderr)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

### Step 2: Write `scripts/generate_music.py`

```python
"""Generate background music for a Liberty Lens video using Audiocraft MusicGen.

Reads the `## Music prompt` block from a <platform>.video-prompts.md file, generates
a WAV of the requested duration, writes it to <output_dir>/clips/<platform>/music.wav.

Usage:
    python scripts/generate_music.py \\
        --prompts <output_dir>/tiktok.video-prompts.md \\
        --output <output_dir>/clips/tiktok/music.wav \\
        --duration 48 \\
        [--model facebook/musicgen-small]

MusicGen-small produces up to ~30 s per call. For longer requested durations,
this script generates a single 30 s clip and loops/extends it via repeat-with-fade
inside ffmpeg downstream. Continuation-based extension is a v0.5 candidate.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from parse_prompts import parse  # local sibling import

DEFAULT_MODEL = "facebook/musicgen-small"
MUSICGEN_SINGLE_CALL_MAX_S = 30  # MusicGen architectural limit per call


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate background music with MusicGen")
    ap.add_argument("--prompts", type=Path, required=True, help="Path to the <platform>.video-prompts.md file")
    ap.add_argument("--output", type=Path, required=True, help="Output WAV path")
    ap.add_argument(
        "--duration",
        type=int,
        required=True,
        help="Total video duration in seconds (clips up to MusicGen's per-call max are generated; longer durations are looped downstream).",
    )
    ap.add_argument("--model", default=DEFAULT_MODEL, help=f"MusicGen model id (default: {DEFAULT_MODEL})")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    parsed = parse(args.prompts)
    if not parsed.music_prompt:
        print(
            f"No '## Music prompt' block in {args.prompts}; cannot generate music.",
            file=sys.stderr,
        )
        return 1

    gen_seconds = min(args.duration, MUSICGEN_SINGLE_CALL_MAX_S)
    print(
        f"Music prompt: {parsed.music_prompt[:120]}{'...' if len(parsed.music_prompt) > 120 else ''}",
        file=sys.stderr,
    )
    print(
        f"Requested video duration: {args.duration}s; "
        f"MusicGen will produce {gen_seconds}s; ffmpeg will loop downstream if shorter than video.",
        file=sys.stderr,
    )

    if args.dry_run:
        print(f"[dry-run] would write {args.output}")
        return 0

    try:
        from audiocraft.models import MusicGen
        from audiocraft.data.audio import audio_write
    except ImportError:
        print(
            "audiocraft not installed. Install with:\n"
            "  pip install audiocraft",
            file=sys.stderr,
        )
        return 2

    print(f"Loading MusicGen model: {args.model}", file=sys.stderr)
    model = MusicGen.get_pretrained(args.model)
    model.set_generation_params(duration=gen_seconds)

    print("Generating music...", file=sys.stderr)
    wav = model.generate([parsed.music_prompt])  # shape (1, channels, samples)
    wav_tensor = wav[0].cpu()

    args.output.parent.mkdir(parents=True, exist_ok=True)
    # audio_write expects a stem without extension and appends .wav
    stem = args.output.with_suffix("")
    audio_write(
        str(stem),
        wav_tensor,
        model.sample_rate,
        strategy="loudness",
        loudness_compressor=True,
    )
    print(f"wrote {args.output}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

### Step 3: Verify

```
python3 scripts/generate_narration.py --help > /dev/null 2>&1 && echo OK-narration
python3 scripts/generate_music.py --help > /dev/null 2>&1 && echo OK-music
```

Dry-run on the v0.3.0 sample fixture (or any saved `.script.md` / `.video-prompts.md`):

```
python3 scripts/generate_narration.py --script /tmp/v04/sample.script.md --output-dir /tmp/v04/clips/sample --dry-run
python3 scripts/generate_music.py --prompts /tmp/v04/sample.video-prompts.md --output /tmp/v04/clips/sample/music.wav --duration 24 --dry-run
```

Both should print their plans without trying to load Bark/MusicGen.

### Step 4: Commit

```
git add scripts/generate_narration.py scripts/generate_music.py
git commit -m "feat(scripts): add Bark narration and Audiocraft MusicGen wrappers"
```

---

## Task 5: Update `generate_video.py` for the full pipeline (silent video + narration + music + mux)

**Files:**
- Modify: `scripts/generate_video.py`

The script gains:
- New flags: `--no-narration`, `--no-music`, `--voice-preset`, `--music-model`, `--music-volume`.
- New steps after silent-clip stitch:
  - Generate narration WAV per shot via `generate_narration.py`.
  - Concatenate narration WAVs into one track aligned to shot start times (each shot starts at `(shot.number - 1) * 8s`).
  - Generate music WAV via `generate_music.py` matching the total video duration; loop with ffmpeg if shorter.
  - ffmpeg mux: silent video + narration track + music track (ducked per `--music-volume`) → final `<platform>.video.mp4`.
- Per-platform `--music-volume` defaults:
  - `tiktok`: −10 dB
  - `instagram-reel`: −10 dB
  - `youtube`: −20 dB

### Step 1: Read the current file

`Read` `scripts/generate_video.py`.

### Step 2: Add per-platform default mix constants and helper

After the existing `PLATFORM_PROMPTS_FILENAME` dict, add:

```python
PLATFORM_MUSIC_DB = {
    "tiktok": -10.0,
    "instagram-reel": -10.0,
    "youtube": -20.0,
}
SHOT_DURATION_S = 8


def db_to_amplitude(db: float) -> float:
    """Convert dB (negative = quieter) to a linear amplitude multiplier for ffmpeg's `volume` filter."""
    return 10 ** (db / 20.0)
```

### Step 3: Add helpers for narration concatenation, music looping, and final mux

Add these functions next to `stitch_clips`:

```python
def concat_narration(narration_dir: Path, num_shots: int, output: Path) -> None:
    """Concatenate per-shot narration WAVs into one track aligned to shot timings.

    Each shot is `SHOT_DURATION_S` seconds. If a narration shot's WAV is shorter,
    pad with silence; if longer, ffmpeg will truncate at the next shot boundary
    via the silence-padded approach below.
    """
    if not shutil.which("ffmpeg"):
        raise SystemExit("ffmpeg not on PATH — install with `brew install ffmpeg`")

    inputs: list[str] = []
    filter_parts: list[str] = []
    for i in range(1, num_shots + 1):
        narration_path = narration_dir / f"shot-{i:02d}.narration.wav"
        if narration_path.exists():
            inputs.extend(["-i", str(narration_path)])
            # Pad each narration WAV out to SHOT_DURATION_S so timing stays aligned.
            filter_parts.append(
                f"[{len(inputs) // 2 - 1}:a]apad=whole_dur={SHOT_DURATION_S}[a{i}]"
            )
        else:
            # Insert pure silence for this shot's slot.
            filter_parts.append(
                f"anullsrc=channel_layout=stereo:sample_rate=24000,atrim=0:{SHOT_DURATION_S},asetpts=N/SR/TB[a{i}]"
            )
    concat_inputs = "".join(f"[a{i}]" for i in range(1, num_shots + 1))
    filter_parts.append(f"{concat_inputs}concat=n={num_shots}:v=0:a=1[out]")

    cmd = ["ffmpeg", "-y", *inputs, "-filter_complex", ";".join(filter_parts), "-map", "[out]", str(output)]
    print(f"Running: {shlex.join(cmd)}", file=sys.stderr)
    subprocess.run(cmd, check=True)


def loop_music(music_in: Path, target_duration_s: int, output: Path) -> None:
    """Loop the music track to cover the target duration (no-op if already long enough)."""
    cmd = [
        "ffmpeg",
        "-y",
        "-stream_loop",
        "-1",
        "-i",
        str(music_in),
        "-t",
        str(target_duration_s),
        "-c",
        "copy",
        str(output),
    ]
    print(f"Running: {shlex.join(cmd)}", file=sys.stderr)
    subprocess.run(cmd, check=True)


def mux_av(*, silent_video: Path, narration: Path | None, music: Path | None, music_db: float, output: Path) -> None:
    """Combine silent video with narration and music tracks."""
    cmd = ["ffmpeg", "-y", "-i", str(silent_video)]
    inputs_used = 1
    filter_parts: list[str] = []
    audio_labels: list[str] = []

    if narration:
        cmd.extend(["-i", str(narration)])
        filter_parts.append(f"[{inputs_used}:a]volume=0dB[narration]")
        audio_labels.append("[narration]")
        inputs_used += 1

    if music:
        cmd.extend(["-i", str(music)])
        amplitude = db_to_amplitude(music_db)
        filter_parts.append(f"[{inputs_used}:a]volume={amplitude:.6f}[music]")
        audio_labels.append("[music]")
        inputs_used += 1

    if audio_labels:
        filter_parts.append(
            f"{''.join(audio_labels)}amix=inputs={len(audio_labels)}:duration=longest:dropout_transition=0[aout]"
        )
        cmd.extend(["-filter_complex", ";".join(filter_parts), "-map", "0:v", "-map", "[aout]"])
    else:
        cmd.extend(["-map", "0:v", "-an"])  # no audio

    cmd.extend(["-c:v", "copy", "-c:a", "aac", "-b:a", "192k", str(output)])
    print(f"Running: {shlex.join(cmd)}", file=sys.stderr)
    subprocess.run(cmd, check=True)
```

### Step 4: Extend the CLI

Add to the argparse setup (next to existing pass-through flags):

```python
ap.add_argument("--no-narration", action="store_true", help="Skip Bark narration generation")
ap.add_argument("--no-music", action="store_true", help="Skip MusicGen music generation")
ap.add_argument("--voice-preset", help="Override Bark voice preset (e.g. v2/en_speaker_6)")
ap.add_argument("--music-model", default="facebook/musicgen-small", help="MusicGen model id")
ap.add_argument(
    "--music-volume",
    type=float,
    help="Music level in dB relative to narration (negative = quieter). "
    "If omitted, uses the per-platform default.",
)
```

### Step 5: Add the new pipeline steps to `main()`

After the existing per-shot generate_clip loop and BEFORE the existing `stitch_clips` call, insert:

```python
total_duration_s = SHOT_DURATION_S * len(parsed.shots)
silent_output = (
    args.dir / (f"{args.platform}.video.no-audio.mp4" if not args.lang else f"{args.platform}.{args.lang}.video.no-audio.mp4")
)
```

REPLACE the existing `stitch_clips(clip_paths, final_output)` call with this block:

```python
# Stitch silent clips first.
stitch_clips(clip_paths, silent_output)

# Narration step.
narration_track: Path | None = None
if not args.no_narration:
    script_filename = (
        f"{args.platform}.script.md" if not args.lang else f"{args.platform}.{args.lang}.script.md"
    )
    if args.platform == "instagram-reel":
        # Reel script is at instagram[.<lang>].reel.script.md, not instagram-reel.script.md
        script_filename = (
            "instagram.reel.script.md"
            if not args.lang
            else f"instagram.{args.lang}.reel.script.md"
        )
    script_path = args.dir / script_filename
    if not script_path.exists():
        print(f"Script not found at {script_path}; skipping narration.", file=sys.stderr)
    else:
        narration_dir = clip_dir / "narration"
        narration_dir.mkdir(parents=True, exist_ok=True)
        narr_cmd = [
            sys.executable,
            str(here / "generate_narration.py"),
            "--script",
            str(script_path),
            "--output-dir",
            str(narration_dir),
        ]
        if args.lang:
            narr_cmd.extend(["--lang", args.lang])
        if args.voice_preset:
            narr_cmd.extend(["--voice-preset", args.voice_preset])
        if args.dry_run:
            narr_cmd.append("--dry-run")
        print("--- Narration ---", file=sys.stderr)
        result = subprocess.run(narr_cmd, check=False)
        if result.returncode != 0:
            print(f"Narration step failed (exit {result.returncode}); continuing without narration.", file=sys.stderr)
        else:
            narration_track = clip_dir / "narration.full.wav"
            if not args.dry_run:
                concat_narration(narration_dir, len(parsed.shots), narration_track)

# Music step.
music_track: Path | None = None
if not args.no_music:
    music_raw = clip_dir / "music.raw.wav"
    music_cmd = [
        sys.executable,
        str(here / "generate_music.py"),
        "--prompts",
        str(prompts_path),
        "--output",
        str(music_raw),
        "--duration",
        str(total_duration_s),
        "--model",
        args.music_model,
    ]
    if args.dry_run:
        music_cmd.append("--dry-run")
    print("--- Music ---", file=sys.stderr)
    result = subprocess.run(music_cmd, check=False)
    if result.returncode != 0:
        print(f"Music step failed (exit {result.returncode}); continuing without music.", file=sys.stderr)
    elif not args.dry_run and music_raw.exists():
        music_track = clip_dir / "music.full.wav"
        loop_music(music_raw, total_duration_s, music_track)

# Final mux.
output_name = (
    f"{args.platform}.video.mp4"
    if not args.lang
    else f"{args.platform}.{args.lang}.video.mp4"
)
final_output = args.dir / output_name

if args.dry_run:
    print(
        f"Dry run: would mux silent={silent_output}, narration={narration_track}, music={music_track} → {final_output}",
        file=sys.stderr,
    )
    return 0

music_db = (
    args.music_volume
    if args.music_volume is not None
    else PLATFORM_MUSIC_DB.get(args.platform, -18.0)
)
mux_av(
    silent_video=silent_output,
    narration=narration_track,
    music=music_track,
    music_db=music_db,
    output=final_output,
)
print(f"Wrote {final_output}")
return 0
```

(You may need to delete the original tail of `main()` that called `stitch_clips` directly and produced `<platform>.video.mp4`; the new block above replaces it.)

### Step 6: Verify

```
python3 scripts/generate_video.py --help > /dev/null 2>&1 && echo OK-video
```

Dry-run end-to-end (uses the v0.3.0 fixture or any saved directory; will not invoke mlx-video/Bark/MusicGen):

```
mkdir -p /tmp/v04-dryrun/liberty-lens-output/sample
cp /tmp/v04/sample.script.md /tmp/v04-dryrun/liberty-lens-output/sample/tiktok.script.md
cp /tmp/v04/sample.video-prompts.md /tmp/v04-dryrun/liberty-lens-output/sample/tiktok.video-prompts.md
(cd /tmp/v04-dryrun && python3 /Users/luizb/code/personal/liberty-lens/scripts/generate_video.py --dir liberty-lens-output/sample --platform tiktok --dry-run)
```

Expected: lists "Shot N" dry-run lines for clip generation, then "--- Narration ---" / "--- Music ---" sections, then "Dry run: would mux..." line at the end.

### Step 7: Commit

```
git add scripts/generate_video.py
git commit -m "feat(scripts): orchestrate narration + music + mux with per-platform mix defaults"
```

---

## Task 6: Docs update — README, scripts/README, CHANGELOG, version bump

**Files:**
- Modify: `scripts/README.md`
- Modify: `README.md`
- Modify: `CHANGELOG.md`
- Modify: `.claude-plugin/plugin.json`
- Modify: `.claude-plugin/marketplace.json`

### Step 1: Bump versions

In `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json`, change `"version": "0.3.0"` → `"version": "0.4.0"` (the inner plugin in marketplace.json).

### Step 2: Update `scripts/README.md`

Replace the existing file content with:

````markdown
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
5. Generate one music WAV with Audiocraft MusicGen and loop it to cover the video.
6. Mix silent video + narration (0 dB) + music (platform-specific dB) with `ffmpeg` into `tiktok.video.mp4` in the same directory.

`--platform` accepts `tiktok`, `instagram-reel`, `youtube`.

### Per-platform mix defaults

| Platform | Music level | Narration |
|---|---|---|
| tiktok | −10 dB | 0 dB |
| instagram-reel | −10 dB | 0 dB |
| youtube | −20 dB | 0 dB |

Override per-render with `--music-volume DB` (negative dB = quieter).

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
````

### Step 3: Update `CHANGELOG.md`

Insert above the existing `## [0.3.0]` section:

```markdown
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
```

### Step 4: Update `README.md`

In the `## How to use` section, find the directory tree and update it to reflect the new file shapes. OLD lines (in the tree):

```
├── youtube.script.md
├── youtube.video-prompts.md          # master + numbered 8s shot prompts
├── youtube.thumbnail-prompt.txt
├── tiktok.script.md
├── tiktok.video-prompts.md           # master + 4–8 numbered 8s shot prompts
├── ... (one file or set per platform you chose)
```

NEW:

```
├── youtube.script.md                 # structured: Shot N { Narration, On-screen text, Direction }
├── youtube.video-prompts.md          # master + music + numbered 8s shot prompts
├── youtube.thumbnail-prompt.txt
├── tiktok.script.md                  # structured per-shot blocks
├── tiktok.video-prompts.md           # master + music + 4–8 8s shot prompts
├── ... (one file or set per platform you chose)
```

After the "Generating the actual videos." paragraph, append a new paragraph:

```markdown
**Narration and music.** v0.4.0 adds [Bark](https://github.com/suno-ai/bark) for narration (read from the structured `Shot N: { Narration: ... }` fields in `.script.md`) and [Audiocraft MusicGen](https://github.com/facebookresearch/audiocraft) for background music (from the `## Music prompt` block in `.video-prompts.md`). Per-platform mix defaults: music at −10 dB for TikTok and Reels, −20 dB for YouTube. To render the full pipeline, ask Claude Code to run the new `liberty-lens-video` skill (it triggers on phrases like "render the videos", "make the actual videos"), or invoke `python scripts/generate_video.py --dir <output_dir> --platform tiktok` directly.
```

### Step 5: Verify

```
python3 -m json.tool .claude-plugin/plugin.json | grep '"version"'
python3 -m json.tool .claude-plugin/marketplace.json | grep '"version"'
```

Expected: both `"version": "0.4.0"`.

### Step 6: Commit

```
git add scripts/README.md README.md CHANGELOG.md .claude-plugin/plugin.json .claude-plugin/marketplace.json
git commit -m "chore: bump to v0.4.0 and document narration + music pipeline"
```

---

## Task 7: Tag

```
git tag -a v0.4.0 -m "v0.4.0 — Bark narration, MusicGen music, liberty-lens-video skill"
```

Push when ready: `git push origin main && git push origin v0.4.0`.

Manual smoke test: in a fresh Claude Code session, rerun an F1 prompt, request TikTok content, confirm `tiktok.script.md` has `Shot N: { Narration / On-screen text / Direction }` blocks and `tiktok.video-prompts.md` has a `## Music prompt` block. Then ask Claude Code to "render the TikTok video" — `liberty-lens-video` should fire and run `python scripts/generate_video.py --dir <slug> --platform tiktok` (it will fail at dependency check if Bark / Audiocraft aren't installed, which is the expected helpful behaviour).
