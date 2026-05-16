# Liberty Lens Plugin — v0.5.0 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:subagent-driven-development. Steps use checkbox (`- [ ]`) syntax.

**Goal:** v0.5.0 replaces v0.4.0's 30 s loop with **MusicGen continuation** so background music matches arbitrary video durations without audible loop seams. Adds **periodic re-anchoring** to fight long-form coherence drift, **crossfading** at segment boundaries, and **start/end fades**. Adds a **render-time warning** in the `liberty-lens-video` skill before long renders kick off.

**Key change from v0.4.0:**
- `generate_music.py` now produces a single WAV at the exact requested duration via chained `MusicGen.generate_continuation` calls.
- `generate_video.py` no longer loops — `loop_music()` is **deleted**.
- The music step fails cleanly if continuation cannot run; user can pass `--no-music` to skip and render with narration only.

**Working directory:** `/Users/luizb/code/personal/liberty-lens` (git on `main`, last v0.4.0 commit `741275f`, tag `v0.4.0`).

**Versioning:** v0.4.0 → v0.5.0 (behaviour change: music generation algorithm + loop helper removed).

---

## Algorithm — continuation with re-anchoring

```
function generate_long_music(model, text_prompt, target_s,
                              overlap_s=5,
                              cont_crossfade_ms=50,
                              reanchor_crossfade_ms=500,
                              re_anchor_every=6,
                              seed=42):
    sr = model.sample_rate
    segment_s = 30                       # MusicGen-small per-call max
    new_per_cont_s = segment_s - overlap_s   # = 25 s of new audio per continuation

    seed(0) = seed
    segments[0] = generate(text_prompt, duration=segment_s, seed=seed(0))  # 30 s
    accumulated_s = segment_s
    n_cont = 0

    while accumulated_s < target_s:
        n_cont += 1
        re_anchor = (re_anchor_every > 0) and (n_cont % re_anchor_every == 0)

        if re_anchor:
            seed(n_cont) = seed + n_cont
            seg = generate(text_prompt, duration=segment_s, seed=seed(n_cont))  # fresh 30 s
            crossfade_ms = reanchor_crossfade_ms
            new_s = segment_s
        else:
            seed_audio = segments[-1][last overlap_s seconds]
            full = generate_continuation(seed_audio, duration=segment_s, text=text_prompt)
            seg = full[after overlap_s seconds]   # 25 s of new
            crossfade_ms = cont_crossfade_ms
            new_s = new_per_cont_s

        segments.append((seg, crossfade_ms))
        accumulated_s += new_s

    music = segments[0]
    for (next_seg, xfade_ms) in segments[1:]:
        music = crossfade_concat(music, next_seg, xfade_ms, sr)

    music = trim_to(music, target_s)
    music = apply_fade_in(music, 0.5 s, sr)
    music = apply_fade_out(music, 1.5 s, sr)
    return music
```

**Behaviour by video length (defaults: `overlap=5s`, `re_anchor_every=6`):**

| Video duration | Continuation calls | Re-anchor calls | Total segments | Approx render time on M-series |
|---|---|---|---|---|
| 30 s (TikTok min) | 0 | 0 | 1 | ~30–60 s |
| 60 s (TikTok max) | 2 | 0 | 3 | ~1.5–3 min |
| 120 s | 4 | 0 | 5 | ~3–5 min |
| 180 s | 7 | 1 | 9 | ~5–9 min |
| 300 s (YouTube short) | 11 | 1 | 13 | ~7–13 min |
| 600 s (YouTube long) | 23 | 3 | 27 | ~15–30 min |

(Re-anchor count = ⌊cont calls / 6⌋.)

---

## Task 1: Refactor `generate_music.py` for continuation + re-anchoring + crossfade

**Files:**
- Modify: `scripts/generate_music.py` (wholesale-rewrite is fine — most of the file changes)

### Step 1: Read the current file

`Read` `scripts/generate_music.py`.

### Step 2: Replace the file with the v0.5.0 version

OVERWRITE `/Users/luizb/code/personal/liberty-lens/scripts/generate_music.py` with:

```python
"""Generate background music for a Liberty Lens video using Audiocraft MusicGen.

v0.5.0 — chains `MusicGen.generate_continuation` calls so the output matches
the requested duration without loop seams. Periodically re-anchors with a fresh
generation to fight long-form coherence drift; crossfades at segment boundaries;
applies short start/end fades.

Usage:
    python scripts/generate_music.py \\
        --prompts <output_dir>/tiktok.video-prompts.md \\
        --output <output_dir>/clips/tiktok/music.wav \\
        --duration 48

The output WAV will be exactly `--duration` seconds long.
"""

from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

from parse_prompts import parse  # local sibling import

DEFAULT_MODEL = "facebook/musicgen-small"
SEGMENT_S = 30  # MusicGen-small per-call architectural max
DEFAULT_OVERLAP_S = 5
DEFAULT_CONT_XFADE_MS = 50
DEFAULT_REANCHOR_XFADE_MS = 500
DEFAULT_RE_ANCHOR_EVERY = 6
DEFAULT_FADE_IN_S = 0.5
DEFAULT_FADE_OUT_S = 1.5
DEFAULT_SEED = 42


def crossfade_concat(a, b, crossfade_ms: int, sr: int):
    """Concatenate two numpy arrays (..., samples) with a linear crossfade."""
    import numpy as np

    xfade_samples = int(round(crossfade_ms / 1000.0 * sr))
    if xfade_samples <= 0:
        return np.concatenate([a, b], axis=-1)
    xfade_samples = min(xfade_samples, a.shape[-1], b.shape[-1])
    fade_out = np.linspace(1.0, 0.0, xfade_samples, dtype=a.dtype)
    fade_in = np.linspace(0.0, 1.0, xfade_samples, dtype=a.dtype)
    a_tail = a[..., -xfade_samples:] * fade_out
    b_head = b[..., :xfade_samples] * fade_in
    overlap = a_tail + b_head
    return np.concatenate([a[..., :-xfade_samples], overlap, b[..., xfade_samples:]], axis=-1)


def apply_fades(audio, fade_in_s: float, fade_out_s: float, sr: int):
    import numpy as np

    n_in = int(round(fade_in_s * sr))
    n_out = int(round(fade_out_s * sr))
    audio = audio.copy()
    if n_in > 0:
        n_in = min(n_in, audio.shape[-1])
        ramp_in = np.linspace(0.0, 1.0, n_in, dtype=audio.dtype)
        audio[..., :n_in] *= ramp_in
    if n_out > 0:
        n_out = min(n_out, audio.shape[-1])
        ramp_out = np.linspace(1.0, 0.0, n_out, dtype=audio.dtype)
        audio[..., -n_out:] *= ramp_out
    return audio


def plan_segments(target_duration_s: int, overlap_s: int, re_anchor_every: int):
    """Compute the segment plan (kinds + cumulative duration) without running the model.

    Returns a list of dicts: [{kind, new_seconds, crossfade_ms_to_prev}].
    """
    new_per_cont = SEGMENT_S - overlap_s
    plan = [{"kind": "initial", "new_seconds": SEGMENT_S, "crossfade_ms_to_prev": 0}]
    accumulated = SEGMENT_S
    n_cont = 0
    while accumulated < target_duration_s:
        n_cont += 1
        is_reanchor = re_anchor_every > 0 and n_cont % re_anchor_every == 0
        if is_reanchor:
            plan.append(
                {
                    "kind": "reanchor",
                    "new_seconds": SEGMENT_S,
                    "crossfade_ms_to_prev": DEFAULT_REANCHOR_XFADE_MS,
                }
            )
            accumulated += SEGMENT_S
        else:
            plan.append(
                {
                    "kind": "continuation",
                    "new_seconds": new_per_cont,
                    "crossfade_ms_to_prev": DEFAULT_CONT_XFADE_MS,
                }
            )
            accumulated += new_per_cont
    return plan, accumulated


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate background music with MusicGen continuation")
    ap.add_argument("--prompts", type=Path, required=True, help="Path to the <platform>.video-prompts.md file")
    ap.add_argument("--output", type=Path, required=True, help="Output WAV path (exact target duration)")
    ap.add_argument("--duration", type=int, required=True, help="Total video duration in seconds (target output length)")
    ap.add_argument("--model", default=DEFAULT_MODEL, help=f"MusicGen model id (default: {DEFAULT_MODEL})")
    ap.add_argument("--overlap-seconds", type=int, default=DEFAULT_OVERLAP_S, help=f"Seed audio length for each continuation (default: {DEFAULT_OVERLAP_S})")
    ap.add_argument(
        "--crossfade-ms",
        type=int,
        default=DEFAULT_CONT_XFADE_MS,
        help=f"Crossfade between continuation boundaries (default: {DEFAULT_CONT_XFADE_MS} ms)",
    )
    ap.add_argument(
        "--re-anchor-crossfade-ms",
        type=int,
        default=DEFAULT_REANCHOR_XFADE_MS,
        help=f"Crossfade between re-anchor boundaries (default: {DEFAULT_REANCHOR_XFADE_MS} ms)",
    )
    ap.add_argument(
        "--re-anchor-every",
        type=int,
        default=DEFAULT_RE_ANCHOR_EVERY,
        help=f"Re-anchor (fresh generation) every N continuation calls; 0 disables (default: {DEFAULT_RE_ANCHOR_EVERY})",
    )
    ap.add_argument("--fade-in-seconds", type=float, default=DEFAULT_FADE_IN_S)
    ap.add_argument("--fade-out-seconds", type=float, default=DEFAULT_FADE_OUT_S)
    ap.add_argument("--seed", type=int, default=DEFAULT_SEED, help="Random seed for reproducibility")
    ap.add_argument("--dry-run", action="store_true", help="Print the segment plan, do not load Audiocraft or write the file")
    args = ap.parse_args()

    parsed = parse(args.prompts)
    if not parsed.music_prompt:
        print(
            f"No '## Music prompt' block in {args.prompts}; cannot generate music.",
            file=sys.stderr,
        )
        return 1

    plan, planned_duration = plan_segments(args.duration, args.overlap_seconds, args.re_anchor_every)
    n_cont = sum(1 for s in plan if s["kind"] == "continuation")
    n_reanchor = sum(1 for s in plan if s["kind"] == "reanchor")
    print(
        f"Music prompt: {parsed.music_prompt[:120]}{'...' if len(parsed.music_prompt) > 120 else ''}",
        file=sys.stderr,
    )
    print(
        f"Target duration: {args.duration}s. Plan: {len(plan)} segments "
        f"({1} initial, {n_cont} continuation, {n_reanchor} re-anchor). "
        f"Planned coverage: {planned_duration}s.",
        file=sys.stderr,
    )

    if args.dry_run:
        for i, seg in enumerate(plan):
            print(
                f"  Segment {i + 1}: kind={seg['kind']}, new={seg['new_seconds']}s, "
                f"crossfade_in_ms={seg['crossfade_ms_to_prev']}",
                file=sys.stderr,
            )
        print(f"[dry-run] would write {args.output}", file=sys.stderr)
        return 0

    try:
        import numpy as np  # noqa: F401  (used inside the helpers)
        import torch
        from audiocraft.models import MusicGen
        from scipy.io.wavfile import write as write_wav
    except ImportError:
        print(
            "Audiocraft + scipy + torch required. Install with:\n"
            "  pip install audiocraft scipy",
            file=sys.stderr,
        )
        return 2

    print(f"Loading MusicGen model: {args.model}", file=sys.stderr)
    model = MusicGen.get_pretrained(args.model)

    sr = model.sample_rate

    # Set initial seed for reproducibility.
    torch.manual_seed(args.seed)
    random.seed(args.seed)

    music: "np.ndarray | None" = None
    n_cont_so_far = 0

    for i, seg in enumerate(plan):
        kind = seg["kind"]
        print(
            f"--- Segment {i + 1}/{len(plan)} ({kind}) ---",
            file=sys.stderr,
        )
        model.set_generation_params(duration=SEGMENT_S)

        if kind == "initial":
            wav = model.generate([parsed.music_prompt])[0].cpu().numpy()
            segment_audio = wav  # 30 s
        elif kind == "reanchor":
            # Fresh generate with a different seed.
            torch.manual_seed(args.seed + i)
            wav = model.generate([parsed.music_prompt])[0].cpu().numpy()
            segment_audio = wav  # 30 s
        elif kind == "continuation":
            n_cont_so_far += 1
            assert music is not None
            seed_samples = args.overlap_seconds * sr
            seed_tensor = torch.from_numpy(music[..., -seed_samples:]).unsqueeze(0).to("cpu")
            full = model.generate_continuation(
                prompt=seed_tensor,
                prompt_sample_rate=sr,
                descriptions=[parsed.music_prompt],
            )[0].cpu().numpy()
            # Trim the leading overlap (the seed we already had).
            segment_audio = full[..., seed_samples:]
        else:
            raise AssertionError(f"unknown segment kind: {kind}")

        if music is None:
            music = segment_audio
        else:
            xfade_ms = (
                args.re_anchor_crossfade_ms
                if kind == "reanchor"
                else args.crossfade_ms
            )
            music = crossfade_concat(music, segment_audio, xfade_ms, sr)

    assert music is not None
    target_samples = int(args.duration * sr)
    if music.shape[-1] > target_samples:
        music = music[..., :target_samples]
    elif music.shape[-1] < target_samples:
        # Pad with zeros if we somehow undershot (shouldn't happen, but defensive).
        import numpy as np

        pad = np.zeros((music.shape[0], target_samples - music.shape[-1]), dtype=music.dtype)
        music = np.concatenate([music, pad], axis=-1)

    music = apply_fades(music, args.fade_in_seconds, args.fade_out_seconds, sr)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    # Convert (channels, samples) → (samples, channels) for scipy. If mono, flatten.
    if music.shape[0] == 1:
        wav_out = music[0]
    else:
        wav_out = music.T
    # scipy expects float32 in [-1, 1] or int16; MusicGen returns float32.
    write_wav(str(args.output), sr, wav_out.astype("float32"))
    print(f"wrote {args.output} ({music.shape[-1] / sr:.1f}s)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

### Step 3: Verify CLI + dry-run plan

```
python3 scripts/generate_music.py --help > /dev/null 2>&1 && echo OK-music
```

Plus a dry-run plan check at the v0.5.0 boundary cases:

```
mkdir -p /tmp/v05
cat > /tmp/v05/sample.video-prompts.md <<'EOF'
# Sample video prompts (9:16, 8s per shot)

## Master prompt — overall aesthetic
Cinematic, warm palette.

## Music prompt — for MusicGen
Lofi hip-hop, 90 BPM, mellow electric piano, relaxed.

## Shot 1 (0:00 – 0:08)
A close-up of a coffee cup.
EOF

# 30 s — single segment, no continuation needed.
python3 scripts/generate_music.py --prompts /tmp/v05/sample.video-prompts.md --output /tmp/v05/m30.wav --duration 30 --dry-run

# 48 s (TikTok-ish) — initial + 1 continuation.
python3 scripts/generate_music.py --prompts /tmp/v05/sample.video-prompts.md --output /tmp/v05/m48.wav --duration 48 --dry-run

# 180 s (YouTube short) — initial + multiple continuations + 1 re-anchor.
python3 scripts/generate_music.py --prompts /tmp/v05/sample.video-prompts.md --output /tmp/v05/m180.wav --duration 180 --dry-run

# 600 s (long YouTube) — initial + many continuations + multiple re-anchors.
python3 scripts/generate_music.py --prompts /tmp/v05/sample.video-prompts.md --output /tmp/v05/m600.wav --duration 600 --dry-run
```

Expected from the 180 s case: `Plan: 9 segments (1 initial, 7 continuation, 1 re-anchor)`. From the 600 s case: `Plan: 27 segments (1 initial, 23 continuation, 3 re-anchor)`. (Numbers match the table above.)

### Step 4: Commit

```
git add scripts/generate_music.py
git commit -m "feat(scripts): MusicGen continuation with periodic re-anchor, crossfade, and fades"
```

---

## Task 2: Update `generate_video.py` — remove `loop_music()`, simplify music step

**Files:**
- Modify: `scripts/generate_video.py`

The music step in `generate_video.py` currently:
1. Runs `generate_music.py` with `--duration <total>` (which outputs ≤30 s).
2. Calls `loop_music(music_raw, total_duration_s, music_track)` via ffmpeg `-stream_loop -1`.

After v0.5.0, `generate_music.py` outputs exactly the requested duration; no loop step needed. Delete `loop_music()` and remove the post-music-loop step from `main()`.

### Step 1: Read the current file

`Read` `scripts/generate_video.py`.

### Step 2: Delete the `loop_music` function

Find and delete the entire `loop_music(music_in: Path, target_duration_s: int, output: Path) -> None:` function and its docstring (≈10 lines).

### Step 3: Replace the music step in `main()`

OLD music step (current state in `main()`):

```python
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
```

NEW music step:

```python
# Music step (v0.5.0: generate_music.py emits exact-duration output via continuation).
music_track: Path | None = None
if not args.no_music:
    music_out = clip_dir / "music.full.wav"
    music_cmd = [
        sys.executable,
        str(here / "generate_music.py"),
        "--prompts",
        str(prompts_path),
        "--output",
        str(music_out),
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
        print(
            f"Music step failed (exit {result.returncode}); continuing without music.",
            file=sys.stderr,
        )
    elif not args.dry_run and music_out.exists():
        music_track = music_out
```

(Net difference: rename `music_raw` → `music_out`; drop the `loop_music()` call; drop the `music.full.wav` second path.)

### Step 4: Verify

```
python3 scripts/generate_video.py --help > /dev/null 2>&1 && echo OK-video
grep -c '^def loop_music' scripts/generate_video.py
grep -c 'loop_music(' scripts/generate_video.py
```

Expected: `OK-video`, then `0`, then `0`.

End-to-end dry-run (same fixture as v0.4.0):

```
mkdir -p /tmp/v05-dryrun/liberty-lens-output/sample
cp /tmp/v05/sample.video-prompts.md /tmp/v05-dryrun/liberty-lens-output/sample/tiktok.video-prompts.md
cat > /tmp/v05-dryrun/liberty-lens-output/sample/tiktok.script.md <<'EOF'
Shot 1:
  Narration: "Test"
  On-screen text: TEST
  Direction: pan

Shot 2:
  Narration: "Test 2"
  On-screen text: TEST2
  Direction: zoom
EOF
(cd /tmp/v05-dryrun && python3 /Users/luizb/code/personal/liberty-lens/scripts/generate_video.py --dir liberty-lens-output/sample --platform tiktok --dry-run)
```

Expected output should still include `--- Music ---` followed by the new dry-run plan from `generate_music.py` (`Plan: 1 segments ...` for a 16 s total) and end with `Dry run: would mux silent=... narration=... music=None → ...tiktok.video.mp4`. (`music=None` because dry-run doesn't write a real file.)

### Step 5: Commit

```
git add scripts/generate_video.py
git commit -m "refactor(scripts): remove loop_music; rely on exact-duration MusicGen output"
```

---

## Task 3: Update `liberty-lens-video` skill — pre-render warning

**Files:**
- Modify: `skills/liberty-lens-video/SKILL.md`

Add a duration estimation paragraph in Step 4 before kicking off each render. The skill should:
- Read the prompt file (just count `## Shot N` headings via `Bash`) to estimate total video duration.
- Compute approximate music time (~30–90 s per MusicGen call on M-series; segments ≈ 1 + max(0, ceil((total − 30) / 25))).
- Warn the user if any platform's video > 60 s (especially YouTube) before starting.

### Step 1: Read the current file

`Read` `skills/liberty-lens-video/SKILL.md`.

### Step 2: Insert a duration-estimate block at the start of Step 4

Find the line `### Step 4 — Render each (platform, lang) in sequence` and insert the following BEFORE the "For each pair, invoke the local script:" line:

```markdown
Before kicking off the renders, estimate total duration and surface a warning for slow ones.

For each `(platform, lang)` pair you'll render:
- Count `## Shot \d+` headings in the corresponding `.video-prompts.md` via `Bash` (`grep -cE '^## Shot [0-9]+' <path>`).
- Total video duration in seconds = `shot_count × 8`.
- Music segments = `1 + max(0, ceil((total - 30) / 25))`. Each segment takes ~30–90 s on M-series Macs; budget more for `musicgen-medium` or `musicgen-large`.

If any pair's video duration > 60 s OR music segments > 2, surface a one-line warning:

> "This render will produce ~`<total_s>`s of video. Music generation alone needs `<music_segments>` MusicGen calls (~`<low>`–`<high>` minutes on Apple Silicon). Total wall time per platform: roughly `<estimate>` minutes. Continue?"

Wait for the user's "yes" before proceeding. For short videos (≤ 60 s, ≤ 2 segments), proceed silently.
```

### Step 3: Verify

```
grep -q 'estimate total duration' skills/liberty-lens-video/SKILL.md && echo OK
```

### Step 4: Commit

```
git add skills/liberty-lens-video/SKILL.md
git commit -m "feat(skill): pre-render duration estimate and warning for long renders"
```

---

## Task 4: Docs + version bump

**Files:**
- Modify: `.claude-plugin/plugin.json`
- Modify: `.claude-plugin/marketplace.json`
- Modify: `CHANGELOG.md`
- Modify: `scripts/README.md`

### Step 1: Bump versions

- `.claude-plugin/plugin.json`: `"version": "0.4.0"` → `"version": "0.5.0"`.
- `.claude-plugin/marketplace.json`: inner plugin `"version": "0.4.0"` → `"version": "0.5.0"`.

### Step 2: Update `CHANGELOG.md`

Insert ABOVE the existing `## [0.4.0]` section:

```markdown
## [0.5.0] — 2026-05-16

### Added
- **MusicGen continuation** (`scripts/generate_music.py`) — chains `MusicGen.generate_continuation` calls so the output WAV matches the exact requested duration with no audible loop seams. 5 s seed overlap by default; configurable via `--overlap-seconds`.
- **Periodic re-anchoring** — every 6 continuation calls (configurable via `--re-anchor-every N`, set to 0 to disable), generates a fresh segment with a different seed and crossfades it in. Fights long-form coherence drift on multi-minute videos.
- **Crossfade between segments** — 50 ms at continuation boundaries; 500 ms at re-anchor boundaries (configurable via `--crossfade-ms` and `--re-anchor-crossfade-ms`).
- **Start/end fades** — 0.5 s fade-in, 1.5 s fade-out on the final music track.
- **Reproducible seed** — `--seed N` (default 42); each re-anchor uses `seed + segment_index`.
- **Pre-render duration warning** in `liberty-lens-video` — for videos > 60 s or > 2 music segments, the skill surfaces a one-line estimate and asks the user to confirm before starting.

### Changed
- `generate_music.py` no longer caps output at 30 s. The `--duration` flag now accepts any value; the script chains segments under the hood.
- `generate_video.py`'s music step is now a single subprocess call — no looping post-step. The `loop_music()` helper is **deleted**.
- Dry-run output for `generate_music.py` now prints a per-segment plan (kind, new_seconds, crossfade_in_ms) so users can inspect the plan before paying the render cost.

### Removed
- `scripts/generate_video.py`'s `loop_music()` function and the post-music ffmpeg loop step. Music produced by `generate_music.py` is consumed directly.

### Migration notes
- v0.4.0 → v0.5.0 changes the music pipeline but not the file shapes saved by the content agents. Existing `<platform>.video-prompts.md` files (with their `## Music prompt` block) work unchanged.
- If `audiocraft` is not installed, `generate_music.py` still exits with code 2 and a helpful install hint; pass `--no-music` to `generate_video.py` to render without music.
- Render times grow roughly linearly with target duration (continuation is per-call; M-series ~30–90 s per call). For a 5-minute YouTube video, expect ~7–13 minutes of music generation. The `liberty-lens-video` skill warns before kicking off long renders.
```

### Step 3: Update `scripts/README.md`

In the "Workflow" section, replace the existing "Generate one music WAV with Audiocraft MusicGen and loop it to cover the video." bullet with:

```
5. Generate one music WAV with Audiocraft MusicGen, chaining `generate_continuation` calls so the WAV matches the exact video duration (no looping). Periodic re-anchoring + crossfades keep long tracks coherent.
```

Add a new subsection AFTER "Per-platform mix defaults":

```markdown
### Music continuation (v0.5.0+)

For videos longer than 30 s, `generate_music.py` chains `MusicGen.generate_continuation` calls to extend the track without seams. Each call adds ~25 s of new audio (the 30 s output minus a 5 s seed overlap from the previous segment). Every 6 continuation calls, a fresh re-anchor generation (different seed, same text prompt) is mixed in with a longer crossfade to prevent long-form drift.

Tunables (passed to `generate_music.py` directly, not exposed at the `generate_video.py` level by default):

| Flag | Default | Meaning |
|---|---|---|
| `--overlap-seconds` | 5 | Seed audio length for each continuation. |
| `--crossfade-ms` | 50 | Crossfade at continuation boundaries. |
| `--re-anchor-crossfade-ms` | 500 | Crossfade at re-anchor boundaries. |
| `--re-anchor-every` | 6 | Re-anchor (fresh generation) every N continuation calls; 0 disables. |
| `--fade-in-seconds` | 0.5 | Fade-in at the start of the track. |
| `--fade-out-seconds` | 1.5 | Fade-out at the end of the track. |
| `--seed` | 42 | Random seed; re-anchors use `seed + segment_index`. |

Render cost: ~30–90 s per MusicGen call on M-series. Plan ahead for long YouTube videos.
```

### Step 4: Verify

```
python3 -m json.tool .claude-plugin/plugin.json | grep '"version"'
python3 -m json.tool .claude-plugin/marketplace.json | grep '"version"'
```

Expected: both `"version": "0.5.0"`.

### Step 5: Commit

```
git add .claude-plugin/plugin.json .claude-plugin/marketplace.json CHANGELOG.md scripts/README.md
git commit -m "chore: bump to v0.5.0 and document MusicGen continuation"
```

---

## Task 5: Tag

```
git tag -a v0.5.0 -m "v0.5.0 — MusicGen continuation, re-anchoring, crossfade, render-time warning"
```

Push when ready: `git push origin main && git push origin v0.5.0`.

---

## Manual smoke test (user)

In a fresh Claude Code session, after content has been saved:

1. Run `python3 scripts/generate_music.py --prompts <output_dir>/tiktok.video-prompts.md --output /tmp/test30.wav --duration 30 --dry-run`. Expect: `Plan: 1 segments (1 initial, 0 continuation, 0 re-anchor)`.

2. Run `python3 scripts/generate_music.py --prompts <output_dir>/tiktok.video-prompts.md --output /tmp/test180.wav --duration 180 --dry-run`. Expect: `Plan: 9 segments (1 initial, 7 continuation, 1 re-anchor)`.

3. Ask Claude Code to render the TikTok video. The `liberty-lens-video` skill should:
   - Estimate the duration.
   - For a 48 s TikTok: skip the warning, render directly.
   - For a 5-minute YouTube: surface the warning and ask "Continue?" before starting.

4. End-to-end (only if Audiocraft is installed): `python3 scripts/generate_music.py --prompts <output_dir>/tiktok.video-prompts.md --output /tmp/test48.wav --duration 48`. Listen — the output should be 48 s of music with no audible 30 s loop seam. There should be a soft fade-in at 0 s and a soft fade-out near 48 s.
