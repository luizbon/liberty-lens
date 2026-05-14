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
