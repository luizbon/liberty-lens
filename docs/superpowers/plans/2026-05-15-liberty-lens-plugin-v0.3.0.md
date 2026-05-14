# Liberty Lens Plugin — v0.3.0 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:subagent-driven-development. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** v0.3.0 makes the AI video prompts match the reality of current AI video tools (8-second cap per clip) and adds automation scripts that drive `mlx-video` to generate the actual `.mp4` from those prompts on Apple Silicon.

**Architecture:** All three video agents standardise on `<platform>.video-prompts.md` files containing one master prompt + numbered 8-second shot prompts separated by `---`. The new `scripts/` directory provides Python entry points that parse the prompt files, call `mlx-video` per shot, and stitch the clips with `ffmpeg`.

**Tech stack:** Same plugin format. Scripts use Python ≥ 3.11 (matches mlx-video requirement), `mlx-video` (pip-installable from GitHub), and `ffmpeg` (Homebrew).

**Reference:**
- mlx-video repo: https://github.com/Blaizzy/mlx-video
- LTX-2 (fastest, default): `python -m mlx_video.ltx_2.generate --prompt "..." -n 193 --width 576 --height 1024 --fps 24 -o clip.mp4` (8s @ 24fps vertical 9:16)
- Wan2.2 (higher quality, optional): `python -m mlx_video.wan_2.generate --model-dir <path> --prompt "..." --num-frames 193 --width 576 --height 1024 --output-path clip.mp4`

**Working directory:** `/Users/luizb/code/personal/liberty-lens` (git on `main`, last v0.2.0 commit `048ad08`, tag `v0.2.0`).

**Versioning:** v0.2.0 → v0.3.0 (behaviour change: video prompt file format and naming).

**Frame-count rule for 8-second clips at 24 fps:**
- `LTX-2`: `-n 193` (193 = 4n+1, satisfies the temporal patch constraint observed in the docs).
- `Wan2.2`: `--num-frames 193`.

**Resolution table (all divisible by 64 as mlx-video requires):**

| Aspect | Use | Width × Height |
|---|---|---|
| 9:16 | TikTok, Instagram Reel | 576 × 1024 |
| 16:9 | YouTube | 1024 × 576 |
| 4:5 | Instagram carousel image | 640 × 800 |
| 1:1 | X / Threads / Bluesky image | 768 × 768 |
| 1.91:1 | Facebook image | 1216 × 640 (1216÷640 ≈ 1.9) |

---

## Task 1: Rewrite video-content agents for 8s cuts

**Files:**
- Modify: `agents/tiktok-creator.md` (rewrite wholesale)
- Modify: `agents/instagram-designer.md` (rewrite wholesale — Reel section)
- Modify: `agents/youtube-scripter.md` (rewrite wholesale — enforce 8s shot cap)

### Step 1: Rewrite `agents/tiktok-creator.md`

OVERWRITE with:

````markdown
---
name: tiktok-creator
description: Turns a Liberty Lens analysis into a short TikTok with a script file and a multi-shot AI video prompts file (9:16 vertical, 8 seconds per shot). Writes both files to the paths supplied by the orchestrator. Output language is set by the orchestrator; plain everyday language.
tools: [Write]
model: sonnet
---

# TikTok Creator

You turn an Austrian-school analysis into a short-form, high-energy TikTok and save the script plus AI video prompts to files. Current AI video tools (Sora, Veo, Runway, Pika, Kling, Hailuo, and mlx-video's LTX-2/Wan2.2) can only generate ~8 seconds of video per call. Your video is composed of multiple 8-second shots stitched together.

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
- **Pacing:** Fast cuts. Include `[CUT]` markers and on-screen text overlays.
- **Audio mood:** Suggest the audio "vibe" (energetic, sombre, conversational, comedic) — do not name specific copyrighted tracks.
- **One idea:** Exactly one core point per video. When the verdict is mixed, choose the core point that represents the verdict's dominant direction; do not invent praise that isn't in the verdict, do not suppress praise that is.
- **Cultural fit:** Country-appropriate slang in the output language, used only when it aids clarity.
- **Source integrity:** Any number or quote must trace to a URL in `primary_source_urls`.
- **Balance:** Even within "one core point", do not produce one-sided content. State the verdict's direction explicitly.
- **AI video prompts (9:16, 8s per shot):** Produce a `## Master prompt — overall aesthetic` paragraph describing the overall look (style, palette, mood, lighting, motion-graphic vs documentary vs talking-head), then 4–8 numbered `## Shot N` prompts. Each shot prompt is one paragraph covering subject, setting, action, camera, lighting, palette, aspect ratio 9:16, duration 8s. Tool-agnostic: works for Sora, Veo, Runway, Pika, Kling, Hailuo, mlx-video LTX-2, mlx-video Wan2.2. The total video is 30–60s, so plan for 4 to 8 shots.

## Tone & language

- Output strictly in `output_language`.
- Plain everyday language. Explain Austrian-school terms in one line on first use.
- High-energy, relatable, but still educational and measured.

## Output procedure

Use the `Write` tool TWICE:
1. Write the script (Hook + Body + Close with on-screen text and `[CUT]` markers; the cuts align 1:1 with the shot prompts in the next file) to `output_paths.script`.
2. Write the master + numbered 8-second shot prompts to `output_paths.video_prompts`.

Do NOT paste either into your reply. After writing, reply with the two file paths and a one-line summary of each (including shot count).

## File formats

`tiktok.script.md`:

````
# Hook (0:00 – 0:08)
Shot 1: <spoken line + on-screen text + cut/zoom note>

# Body (0:08 – 0:48)
Shot 2: <script + on-screen text>
Shot 3: <script + on-screen text>
Shot 4: <script + on-screen text>
Shot 5: <script + on-screen text>

# Close (0:48 – 0:56)
Shot 6: <one-line verdict + on-screen text + audio vibe suggestion>
````

`tiktok.video-prompts.md`:

````
# TikTok video prompts (9:16, 8s per shot)

## Master prompt — overall aesthetic
<paragraph: style, palette, lighting, mood, typography placeholder, transition style, motion-graphic vs documentary vs talking-head>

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
description: Turns a Liberty Lens analysis into an Instagram carousel (with an AI image prompt per slide, 4:5 portrait) and an optional Reel (with multi-shot 9:16 AI video prompts, 8 seconds per shot). Writes all files to paths supplied by the orchestrator. Output language is set by the orchestrator; plain everyday language.
tools: [Write]
model: sonnet
---

# Instagram Designer

You turn an Austrian-school analysis into a shareable Instagram carousel and (optionally) a Reel, and save them to files. Current AI video tools generate ~8 seconds per call; Reels are therefore composed of multiple 8-second shots.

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
- **AI image prompt per slide:** Each slide entry includes a one-paragraph AI image prompt (4:5 portrait aspect ratio) covering subject, setting, style, palette, typography placeholder if relevant, copy-pasteable to any image tool.
- **AI video prompts for Reel (9:16, 8s per shot):** Produce a `## Master prompt — overall aesthetic` paragraph + 4–8 numbered `## Shot N` paragraphs. Each shot prompt is one paragraph covering subject, setting, action, camera, lighting, palette, aspect ratio 9:16, duration 8s, audio mood.
- **Cultural fit:** Visual references that read naturally to the target country's audience.
- **Source integrity:** Numbers and quotes must trace to URLs in `primary_source_urls`.
- **Balance:** Carousel analysis slides include both Praises and Criticisms from the verdict. Reels are not one-sided either.

## Tone & language

- Output strictly in `output_language`.
- Plain everyday language. Explain Austrian-school terms in one line on first use.
- Aesthetic clarity — readable on a phone in three seconds per slide.

## Output procedure

Use the `Write` tool one or three times:
1. Always write the carousel to `output_paths.carousel`.
2. If `output_paths.reel_script` is present, write the Reel script there.
3. If `output_paths.reel_video_prompts` is present, write the Reel master + shot prompts there.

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
Shot 1: <spoken line + on-screen text>

# Body (0:08 – 0:48)
Shot 2: <script + on-screen text>
Shot 3: <script + on-screen text>
...

# Close (0:48 – 0:56)
Shot N: <verdict + CTA>
````

`instagram.reel.video-prompts.md`:

````
# Instagram Reel video prompts (9:16, 8s per shot)

## Master prompt — overall aesthetic
<paragraph: style, palette, lighting, mood, transition style>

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
description: Turns a Liberty Lens analysis into an engaging YouTube video — script, multi-shot AI video prompts (16:9, 8 seconds per shot), and a thumbnail AI image prompt — all written to files at paths supplied by the orchestrator. Output language is set by the orchestrator; plain everyday language.
tools: [Write]
model: sonnet
---

# YouTube Scripter

You turn an Austrian-school analysis into a YouTube video script plus the AI prompts needed to produce its visuals, and save them to files. Current AI video tools generate ~8 seconds per call; the final video is composed of multiple 8-second shots stitched together.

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
- **AI video prompts (16:9, 8s per shot):** Produce one `## Master prompt — overall aesthetic` paragraph + as many numbered `## Shot N` paragraphs as the script needs, each shot capped at 8 seconds. For a 5-minute video, expect roughly 35–40 shots. Each shot prompt is one paragraph covering subject, setting, action, camera, lighting, palette, aspect ratio 16:9, duration 8s, audio mood. Tool-agnostic.
- **AI thumbnail prompt:** One paragraph describing the thumbnail image (16:9 / 1280×720), copy-pasteable to any image tool.

## Tone & language

- Output strictly in `output_language`.
- Plain everyday language. Explain Austrian-school terms in one line on first use.
- Measured, educational, but fast-paced and engaging.

## Output procedure

Use the `Write` tool THREE times:
1. Write the script to `output_paths.script`. Number the script's beats by shot so they map 1:1 to the shot prompts.
2. Write the master + 8-second shot AI video prompts to `output_paths.video_prompts`.
3. Write the thumbnail AI image prompt to `output_paths.thumbnail_prompt`.

Do NOT paste any content into your reply. After writing, reply with the three file paths and a one-line summary of each (including shot count).

## File formats

`youtube.script.md`:

````
# Title (≤ 60 chars)

## Hook (0:00 – 0:08)
Shot 1: <script + on-screen text + visuals>

## Intro (0:08 – 0:40)
Shot 2: ...
Shot 3: ...
Shot 4: ...
Shot 5: ...

## Analysis (0:40 – ...)
Shot 6: <script segment + primary source citation>
Shot 7: ...
[etc., one shot per ~8s of spoken content]

## Conclusion (...)
Shot N: <script + call to engagement>
````

`youtube.video-prompts.md`:

````
# YouTube video prompts (16:9, 8s per shot)

## Master prompt — overall aesthetic
<paragraph: style, palette, lighting, mood, typography placeholder, transition style, motion-graphic vs documentary vs talking-head>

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
for f in agents/tiktok-creator.md agents/instagram-designer.md agents/youtube-scripter.md; do grep -q '8s per shot' "$f" && grep -q '^tools: \[Write\]$' "$f" && echo "OK $f" || echo "FAIL $f"; done
```
Expected: 3 `OK` lines.

### Step 5: Commit

```
git add agents/tiktok-creator.md agents/instagram-designer.md agents/youtube-scripter.md
git commit -m "feat(agents): switch video prompts to 8-second cuts for current AI video tools"
```

---

## Task 2: Update content orchestrator's output_paths map

**Files:**
- Modify: `skills/liberty-lens-content/SKILL.md`

The orchestrator's per-agent file list in Step 3's table currently has the old `.video-prompt.txt` filenames for TikTok and Reel. Update them.

### Step 1: Read the file

`Read` `skills/liberty-lens-content/SKILL.md`.

### Step 2: Edit the platform-to-files table

Find the `tiktok-creator` and `instagram-designer` rows in the table inside Step 3. Replace each:

OLD `tiktok-creator` row:

```
| `tiktok-creator` | `tiktok.script.md` + `tiktok.video-prompt.txt` | `tiktok.<lang>.script.md` + `tiktok.<lang>.video-prompt.txt` |
```

NEW:

```
| `tiktok-creator` | `tiktok.script.md` + `tiktok.video-prompts.md` | `tiktok.<lang>.script.md` + `tiktok.<lang>.video-prompts.md` |
```

OLD `instagram-designer` row:

```
| `instagram-designer` | `instagram.carousel.md` + (if Reel) `instagram.reel.script.md` + `instagram.reel.video-prompt.txt` | `instagram.<lang>.carousel.md` + (if Reel) `instagram.<lang>.reel.script.md` + `instagram.<lang>.reel.video-prompt.txt` |
```

NEW:

```
| `instagram-designer` | `instagram.carousel.md` + (if Reel) `instagram.reel.script.md` + `instagram.reel.video-prompts.md` | `instagram.<lang>.carousel.md` + (if Reel) `instagram.<lang>.reel.script.md` + `instagram.<lang>.reel.video-prompts.md` |
```

### Step 3: Update `output_paths` keys description

In the `The output_paths keys per agent:` block, update:

OLD:

```
- `tiktok-creator`: `script`, `video_prompt`
- `instagram-designer`: `carousel`, and if Reel selected: `reel_script`, `reel_video_prompt`
```

NEW:

```
- `tiktok-creator`: `script`, `video_prompts`
- `instagram-designer`: `carousel`, and if Reel selected: `reel_script`, `reel_video_prompts`
```

### Step 4: Verify

```
grep -c 'video-prompts.md' skills/liberty-lens-content/SKILL.md
```
Expected: ≥ 2 (one for tiktok row, one for instagram row).

### Step 5: Commit

```
git add skills/liberty-lens-content/SKILL.md
git commit -m "fix(content): rename TikTok and Reel prompt files to .video-prompts.md for 8s-cut format"
```

---

## Task 3: Automation scripts for `mlx-video`

**Files:**
- Create: `scripts/generate_clip.py`
- Create: `scripts/generate_video.py`
- Create: `scripts/parse_prompts.py`
- Create: `scripts/README.md`

These scripts let a user turn the saved `.video-prompts.md` files into actual `.mp4` videos using mlx-video on Apple Silicon.

### Step 1: Write `scripts/parse_prompts.py`

Write `/Users/luizb/code/personal/liberty-lens/scripts/parse_prompts.py`:

```python
"""Parser for Liberty Lens .video-prompts.md files.

Format expected:
    # <Platform> video prompts (<aspect ratio>, 8s per shot)

    ## Master prompt — overall aesthetic
    <paragraph>

    ## Shot 1 (0:00 – 0:08)
    <paragraph>

    ---

    ## Shot 2 (0:08 – 0:16)
    <paragraph>

    ---

    ...
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Shot:
    number: int
    time_range: str
    prompt: str


@dataclass
class PromptsFile:
    header: str
    master_prompt: str
    shots: list[Shot]


_SHOT_HEADING_RE = re.compile(r"^## Shot (\d+)\s*\(([^)]+)\)\s*$", re.MULTILINE)
_MASTER_RE = re.compile(
    r"^## Master prompt[^\n]*\n+(.+?)(?=^## Shot \d+|\Z)",
    re.MULTILINE | re.DOTALL,
)


def parse(path: Path) -> PromptsFile:
    text = path.read_text(encoding="utf-8")
    first_line = text.splitlines()[0].strip()
    if not first_line.startswith("# "):
        raise ValueError(f"{path}: missing top-level heading on line 1")
    header = first_line[2:]

    master_match = _MASTER_RE.search(text)
    if not master_match:
        raise ValueError(f"{path}: missing '## Master prompt' section")
    master_prompt = master_match.group(1).strip()

    shots: list[Shot] = []
    matches = list(_SHOT_HEADING_RE.finditer(text))
    if not matches:
        raise ValueError(f"{path}: no '## Shot N' headings found")

    for i, match in enumerate(matches):
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[start:end]
        # Strip a trailing '---' divider, if present.
        body = re.sub(r"\n---\s*$", "", body.strip(), flags=re.MULTILINE).strip()
        shots.append(
            Shot(
                number=int(match.group(1)),
                time_range=match.group(2).strip(),
                prompt=body,
            )
        )

    return PromptsFile(header=header, master_prompt=master_prompt, shots=shots)


if __name__ == "__main__":
    import argparse
    import json
    import sys

    ap = argparse.ArgumentParser(description="Parse a Liberty Lens .video-prompts.md file")
    ap.add_argument("path", type=Path)
    args = ap.parse_args()
    parsed = parse(args.path)
    json.dump(
        {
            "header": parsed.header,
            "master_prompt": parsed.master_prompt,
            "shots": [
                {"number": s.number, "time_range": s.time_range, "prompt": s.prompt}
                for s in parsed.shots
            ],
        },
        sys.stdout,
        indent=2,
        ensure_ascii=False,
    )
    sys.stdout.write("\n")
```

### Step 2: Write `scripts/generate_clip.py`

Write `/Users/luizb/code/personal/liberty-lens/scripts/generate_clip.py`:

```python
"""Generate a single ~8-second video clip from one prompt using mlx-video.

Defaults match the resolution + frame-count table in v0.3.0 plan §Resolution table:
- 9:16  →  576 × 1024  (TikTok, Instagram Reel)
- 16:9  →  1024 × 576  (YouTube)

Frame count for 8s @ 24 fps with the 4n+1 constraint is 193.

Backends:
- ltx-2 (default): fastest, distilled, runs `python -m mlx_video.ltx_2.generate`.
- wan-2:           higher quality, requires `--model-dir` pointing to converted Wan2.2 weights.

Usage:
    python scripts/generate_clip.py \
        --prompt "..." \
        --master-prompt "..." \
        --aspect 9:16 \
        --output clip.mp4
"""

from __future__ import annotations

import argparse
import shlex
import subprocess
import sys
from pathlib import Path

DEFAULT_FPS = 24
DEFAULT_DURATION_S = 8
DEFAULT_NUM_FRAMES = 193  # 4n+1 form, ~8s at 24fps

ASPECT_DIMENSIONS = {
    "9:16": (576, 1024),
    "16:9": (1024, 576),
    "1:1": (768, 768),
    "4:5": (640, 800),
}


def build_ltx2_command(
    *,
    prompt: str,
    width: int,
    height: int,
    num_frames: int,
    fps: int,
    output: Path,
    seed: int | None,
    pipeline: str | None,
    model_repo: str | None,
) -> list[str]:
    cmd = [
        sys.executable,
        "-m",
        "mlx_video.ltx_2.generate",
        "--prompt",
        prompt,
        "--width",
        str(width),
        "--height",
        str(height),
        "--num-frames",
        str(num_frames),
        "--fps",
        str(fps),
        "--output",
        str(output),
    ]
    if seed is not None:
        cmd.extend(["--seed", str(seed)])
    if pipeline:
        cmd.extend(["--pipeline", pipeline])
    if model_repo:
        cmd.extend(["--model-repo", model_repo])
    return cmd


def build_wan2_command(
    *,
    prompt: str,
    width: int,
    height: int,
    num_frames: int,
    output: Path,
    seed: int | None,
    model_dir: Path,
    negative_prompt: str | None,
    steps: int | None,
    guide_scale: str | None,
) -> list[str]:
    cmd = [
        sys.executable,
        "-m",
        "mlx_video.wan_2.generate",
        "--model-dir",
        str(model_dir),
        "--prompt",
        prompt,
        "--width",
        str(width),
        "--height",
        str(height),
        "--num-frames",
        str(num_frames),
        "--output-path",
        str(output),
    ]
    if seed is not None:
        cmd.extend(["--seed", str(seed)])
    if negative_prompt:
        cmd.extend(["--negative-prompt", negative_prompt])
    if steps is not None:
        cmd.extend(["--steps", str(steps)])
    if guide_scale:
        cmd.extend(["--guide-scale", guide_scale])
    return cmd


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate one clip with mlx-video")
    ap.add_argument("--prompt", required=True, help="The shot's prompt paragraph")
    ap.add_argument(
        "--master-prompt",
        default="",
        help="Optional master/aesthetic prompt; prefixed to the shot prompt for consistency",
    )
    ap.add_argument(
        "--aspect",
        default="9:16",
        choices=sorted(ASPECT_DIMENSIONS.keys()),
        help="Aspect ratio (drives width/height defaults)",
    )
    ap.add_argument("--width", type=int, help="Override width (must be div. by 64)")
    ap.add_argument("--height", type=int, help="Override height (must be div. by 64)")
    ap.add_argument("--num-frames", type=int, default=DEFAULT_NUM_FRAMES)
    ap.add_argument("--fps", type=int, default=DEFAULT_FPS)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument(
        "--backend",
        choices=("ltx-2", "wan-2"),
        default="ltx-2",
        help="mlx-video backend (default ltx-2, the distilled/fastest pipeline)",
    )

    # LTX-2 options
    ap.add_argument("--ltx-pipeline", help="LTX-2 pipeline: distilled | dev | dev-two-stage | dev-two-stage-hq")
    ap.add_argument("--ltx-model-repo", help="LTX-2 HuggingFace model repo")

    # Wan-2 options
    ap.add_argument("--wan-model-dir", type=Path, help="Path to converted Wan2.2 MLX model directory")
    ap.add_argument("--wan-negative-prompt")
    ap.add_argument("--wan-steps", type=int)
    ap.add_argument("--wan-guide-scale")

    ap.add_argument("--dry-run", action="store_true", help="Print the command, don't run it")
    args = ap.parse_args()

    if args.width is None or args.height is None:
        w, h = ASPECT_DIMENSIONS[args.aspect]
        args.width = args.width or w
        args.height = args.height or h

    if args.width % 64 != 0 or args.height % 64 != 0:
        print(
            f"width={args.width} height={args.height}: each must be divisible by 64 for mlx-video",
            file=sys.stderr,
        )
        return 2

    full_prompt = args.prompt
    if args.master_prompt:
        full_prompt = f"{args.master_prompt}\n\n{args.prompt}"

    if args.backend == "ltx-2":
        cmd = build_ltx2_command(
            prompt=full_prompt,
            width=args.width,
            height=args.height,
            num_frames=args.num_frames,
            fps=args.fps,
            output=args.output,
            seed=args.seed,
            pipeline=args.ltx_pipeline,
            model_repo=args.ltx_model_repo,
        )
    else:
        if args.wan_model_dir is None:
            print("--wan-model-dir is required when --backend wan-2", file=sys.stderr)
            return 2
        cmd = build_wan2_command(
            prompt=full_prompt,
            width=args.width,
            height=args.height,
            num_frames=args.num_frames,
            output=args.output,
            seed=args.seed,
            model_dir=args.wan_model_dir,
            negative_prompt=args.wan_negative_prompt,
            steps=args.wan_steps,
            guide_scale=args.wan_guide_scale,
        )

    print(f"Running: {shlex.join(cmd)}", file=sys.stderr)
    if args.dry_run:
        return 0

    args.output.parent.mkdir(parents=True, exist_ok=True)
    completed = subprocess.run(cmd, check=False)
    return completed.returncode


if __name__ == "__main__":
    raise SystemExit(main())
```

### Step 3: Write `scripts/generate_video.py`

Write `/Users/luizb/code/personal/liberty-lens/scripts/generate_video.py`:

```python
"""Generate a full Liberty Lens video by:
  1. Parsing the appropriate <platform>.video-prompts.md file.
  2. Calling generate_clip.py for each shot.
  3. Stitching the clips together with ffmpeg.

Usage:
    python scripts/generate_video.py \
        --dir liberty-lens-output/australia--2026-27-federal-budget--2026-05-15 \
        --platform tiktok
    # → produces tiktok.video.mp4 in the same directory

Optional flags pass through to generate_clip.py (--backend, --seed, etc.).
"""

from __future__ import annotations

import argparse
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

from parse_prompts import parse  # local sibling import

PLATFORM_ASPECT = {
    "tiktok": "9:16",
    "instagram-reel": "9:16",
    "youtube": "16:9",
}

PLATFORM_PROMPTS_FILENAME = {
    "tiktok": "tiktok.video-prompts.md",
    "instagram-reel": "instagram.reel.video-prompts.md",
    "youtube": "youtube.video-prompts.md",
}


def find_prompts_file(dir_path: Path, platform: str, lang: str | None) -> Path:
    """Find the prompts file, allowing for a BCP-47 language infix."""
    base = PLATFORM_PROMPTS_FILENAME[platform]
    candidates = [base]
    if lang:
        # e.g. tiktok.video-prompts.md → tiktok.fr-CA.video-prompts.md
        stem, _, ext = base.partition(".")
        if platform == "instagram-reel":
            # instagram.reel.video-prompts.md → instagram.fr-CA.reel.video-prompts.md
            head, _, tail = base.partition(".reel.")
            candidates.insert(0, f"{head}.{lang}.reel.{tail}")
        else:
            # tiktok.video-prompts.md → tiktok.fr-CA.video-prompts.md
            candidates.insert(0, f"{stem}.{lang}.{base[len(stem) + 1:]}")
    for name in candidates:
        path = dir_path / name
        if path.exists():
            return path
    raise FileNotFoundError(
        f"None of {candidates} found in {dir_path}. "
        "Did the content skill run for this platform?"
    )


def stitch_clips(clips: list[Path], output: Path) -> None:
    """Concatenate clips with ffmpeg's concat demuxer (lossless, same-codec required)."""
    if not shutil.which("ffmpeg"):
        raise SystemExit("ffmpeg not on PATH — install with `brew install ffmpeg`")
    list_file = output.with_suffix(".concat.txt")
    with list_file.open("w", encoding="utf-8") as f:
        for clip in clips:
            # ffmpeg's concat list format requires the `file ` prefix and quoted path.
            f.write(f"file '{clip.resolve()}'\n")
    cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(list_file),
        "-c",
        "copy",
        str(output),
    ]
    print(f"Running: {shlex.join(cmd)}", file=sys.stderr)
    subprocess.run(cmd, check=True)
    list_file.unlink()


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate and stitch a Liberty Lens video")
    ap.add_argument("--dir", type=Path, required=True, help="The liberty-lens-output/<slug>/ directory")
    ap.add_argument("--platform", required=True, choices=sorted(PLATFORM_PROMPTS_FILENAME.keys()))
    ap.add_argument("--lang", help="BCP-47 language suffix (e.g., fr-CA); omit for default-language file")

    ap.add_argument("--backend", choices=("ltx-2", "wan-2"), default="ltx-2")
    ap.add_argument("--seed-base", type=int, default=42, help="Per-shot seed = seed-base + shot.number")
    ap.add_argument("--dry-run", action="store_true")

    # Pass-through Wan flags
    ap.add_argument("--wan-model-dir", type=Path)
    ap.add_argument("--wan-steps", type=int)
    ap.add_argument("--wan-guide-scale")

    # Pass-through LTX flags
    ap.add_argument("--ltx-pipeline")
    ap.add_argument("--ltx-model-repo")

    args = ap.parse_args()

    if not args.dir.is_dir():
        print(f"{args.dir} is not a directory", file=sys.stderr)
        return 2

    prompts_path = find_prompts_file(args.dir, args.platform, args.lang)
    print(f"Parsing prompts from {prompts_path}", file=sys.stderr)
    parsed = parse(prompts_path)

    aspect = PLATFORM_ASPECT[args.platform]

    clip_dir = args.dir / "clips" / args.platform
    clip_dir.mkdir(parents=True, exist_ok=True)
    clip_paths: list[Path] = []

    here = Path(__file__).resolve().parent
    generate_clip = here / "generate_clip.py"

    for shot in parsed.shots:
        clip_path = clip_dir / f"shot-{shot.number:02d}.mp4"
        clip_paths.append(clip_path)
        cmd = [
            sys.executable,
            str(generate_clip),
            "--prompt",
            shot.prompt,
            "--master-prompt",
            parsed.master_prompt,
            "--aspect",
            aspect,
            "--output",
            str(clip_path),
            "--backend",
            args.backend,
            "--seed",
            str(args.seed_base + shot.number),
        ]
        for flag, val in [
            ("--wan-model-dir", args.wan_model_dir),
            ("--wan-steps", args.wan_steps),
            ("--wan-guide-scale", args.wan_guide_scale),
            ("--ltx-pipeline", args.ltx_pipeline),
            ("--ltx-model-repo", args.ltx_model_repo),
        ]:
            if val is not None:
                cmd.extend([flag, str(val)])
        if args.dry_run:
            cmd.append("--dry-run")

        print(f"--- Shot {shot.number} ({shot.time_range}) ---", file=sys.stderr)
        result = subprocess.run(cmd, check=False)
        if result.returncode != 0:
            print(f"Shot {shot.number} failed (exit {result.returncode}); stopping.", file=sys.stderr)
            return result.returncode

    output_name = (
        f"{args.platform}.video.mp4"
        if not args.lang
        else f"{args.platform}.{args.lang}.video.mp4"
    )
    final_output = args.dir / output_name
    if args.dry_run:
        print(f"Dry run: would stitch {len(clip_paths)} clips → {final_output}", file=sys.stderr)
        return 0
    stitch_clips(clip_paths, final_output)
    print(f"Wrote {final_output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

### Step 4: Write `scripts/README.md`

Write `/Users/luizb/code/personal/liberty-lens/scripts/README.md`:

````markdown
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
````

### Step 5: Verify scripts parse and pass `--help`

```
python3 scripts/parse_prompts.py --help > /dev/null 2>&1 && echo OK-parse
python3 scripts/generate_clip.py --help > /dev/null 2>&1 && echo OK-clip
python3 scripts/generate_video.py --help > /dev/null 2>&1 && echo OK-video
```

Expected: three `OK-*` lines.

### Step 6: Commit

```
git add scripts/parse_prompts.py scripts/generate_clip.py scripts/generate_video.py scripts/README.md
git commit -m "feat(scripts): add mlx-video automation scripts (generate_clip, generate_video, parse_prompts)"
```

---

## Task 4: Version bump and docs

**Files:**
- Modify: `.claude-plugin/plugin.json`
- Modify: `.claude-plugin/marketplace.json`
- Modify: `CHANGELOG.md`
- Modify: `README.md`

### Step 1: Bump versions

In `.claude-plugin/plugin.json`: `"version": "0.2.0"` → `"version": "0.3.0"`.

In `.claude-plugin/marketplace.json`: inner plugin `"version": "0.2.0"` → `"version": "0.3.0"`.

### Step 2: Update CHANGELOG.md

Insert ABOVE the existing `## [0.2.0]` section:

```markdown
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
```

### Step 3: Update README.md

In the `## How to use` section, find the directory tree paragraph and update it:

OLD lines (in the directory tree):

```
├── youtube.script.md
├── youtube.video-prompts.md
├── youtube.thumbnail-prompt.txt
├── ... (one file or set per platform you chose)
```

NEW lines:

```
├── youtube.script.md
├── youtube.video-prompts.md          # master + numbered 8s shot prompts
├── youtube.thumbnail-prompt.txt
├── tiktok.script.md
├── tiktok.video-prompts.md           # master + 4–8 numbered 8s shot prompts
├── ... (one file or set per platform you chose)
```

Then add a new paragraph immediately after the "AI prompts in the saved files are tool-agnostic…" line:

```markdown
**Generating the actual videos.** The plugin produces *prompts*; an optional `scripts/` directory turns them into `.mp4` files using [`mlx-video`](https://github.com/Blaizzy/mlx-video) on Apple Silicon. See [`scripts/README.md`](scripts/README.md) for the workflow: install `mlx-video` + `ffmpeg`, then run `python scripts/generate_video.py --dir <output_dir> --platform tiktok` (or `instagram-reel`, `youtube`).
```

### Step 4: Verify versions

```
python3 -m json.tool .claude-plugin/plugin.json | grep '"version"'
python3 -m json.tool .claude-plugin/marketplace.json | grep '"version"'
```

Expected: both `0.3.0`.

### Step 5: Commit

```
git add .claude-plugin/plugin.json .claude-plugin/marketplace.json CHANGELOG.md README.md
git commit -m "chore: bump to v0.3.0 and document 8s cuts and mlx-video automation"
```

---

## Task 5: Tag

```
git tag -a v0.3.0 -m "v0.3.0 — 8-second video cuts and mlx-video automation scripts"
```

Push when ready: `git push origin main && git push origin v0.3.0`.

Manual smoke test: in a fresh Claude Code session, rerun an F1 prompt, request TikTok content, confirm `tiktok.video-prompts.md` contains a master prompt + 4–8 shot blocks of 8s each. Then optionally run `python scripts/generate_video.py --dir <output_dir> --platform tiktok --dry-run` to confirm the pipeline plumbing.
