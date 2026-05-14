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
    music_prompt: str
    shots: list[Shot]


_SHOT_HEADING_RE = re.compile(r"^## Shot (\d+)\s*\(([^)]+)\)\s*$", re.MULTILINE)
_MASTER_RE = re.compile(
    r"^## Master prompt[^\n]*\n+(.+?)(?=^## Music prompt|^## Shot \d+|\Z)",
    re.MULTILINE | re.DOTALL,
)
_MUSIC_RE = re.compile(
    r"^## Music prompt[^\n]*\n+(.+?)(?=^## Shot \d+|^## Master prompt|\Z)",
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

    music_match = _MUSIC_RE.search(text)
    music_prompt = music_match.group(1).strip() if music_match else ""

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

    return PromptsFile(
        header=header,
        master_prompt=master_prompt,
        music_prompt=music_prompt,
        shots=shots,
    )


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
            "music_prompt": parsed.music_prompt,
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
