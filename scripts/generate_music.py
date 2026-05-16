"""Generate background music for a Liberty Lens video using transformers MusicGen.

v0.6.0 — backend is `transformers.MusicgenForConditionalGeneration` (was Audiocraft
in v0.5.x). Chains continuation calls so the output matches the requested duration
without loop seams; periodically re-anchors with a fresh generation to fight long-form
coherence drift; crossfades at segment boundaries; applies short start/end fades.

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
    ap.add_argument("--dry-run", action="store_true", help="Print the segment plan, do not load transformers/MusicGen or write the file")
    args = ap.parse_args()

    if not args.prompts.exists():
        print(
            f"Prompts file not found: {args.prompts}\n"
            f"  Working directory: {Path.cwd()}\n"
            f"  Check the path. Liberty Lens content normally lives under `liberty-lens-output/<slug>/` "
            f"or the project's configured output directory.",
            file=sys.stderr,
        )
        return 1

    try:
        parsed = parse(args.prompts)
    except ValueError as exc:
        print(
            f"Could not parse {args.prompts} as a Liberty Lens video-prompts file.\n"
            f"  Underlying error: {exc}\n"
            f"  Likely cause: the file was generated by Liberty Lens v0.2.0 or earlier "
            f"(single-paragraph `.video-prompt.txt` format). v0.5.0 requires the v0.3.0+ "
            f"`.video-prompts.md` structure (header + `## Master prompt` + `## Music prompt` + `## Shot N` blocks).\n"
            f"  Fix: re-run the `liberty-lens-content` skill against the analysis to regenerate the prompt files.",
            file=sys.stderr,
        )
        return 1

    if not parsed.music_prompt:
        print(
            f"No '## Music prompt' block in {args.prompts}; cannot generate music.\n"
            f"  Likely cause: the file was generated by Liberty Lens v0.3.0 (which had no Music prompt block).\n"
            f"  Fix: re-run the `liberty-lens-content` skill against the analysis to regenerate, "
            f"OR manually add a `## Music prompt — for MusicGen` block (one paragraph) after the `## Master prompt` block.",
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
        from scipy.io.wavfile import write as write_wav
        from transformers import AutoProcessor, MusicgenForConditionalGeneration
    except ImportError:
        print(
            "transformers + torch + scipy required. Install with:\n"
            "  pip install transformers torch scipy",
            file=sys.stderr,
        )
        return 2

    device = (
        "mps" if torch.backends.mps.is_available() else ("cuda" if torch.cuda.is_available() else "cpu")
    )
    print(f"Loading MusicGen model: {args.model} (device: {device})", file=sys.stderr)
    processor = AutoProcessor.from_pretrained(args.model)
    model = MusicgenForConditionalGeneration.from_pretrained(args.model).to(device)
    sr = int(model.config.audio_encoder.sampling_rate)

    # transformers MusicGen generates ~50 tokens per second of audio.
    TOKENS_PER_SECOND = 50

    # Set initial seed for reproducibility.
    torch.manual_seed(args.seed)
    random.seed(args.seed)

    def _generate_text(seconds: int) -> "np.ndarray":
        inputs = processor(
            text=[parsed.music_prompt],
            padding=True,
            return_tensors="pt",
        )
        inputs = {k: v.to(device) for k, v in inputs.items()}
        audio_values = model.generate(
            **inputs,
            do_sample=True,
            max_new_tokens=int(seconds * TOKENS_PER_SECOND),
        )
        # Shape: (batch, channels, samples). Take batch 0.
        return audio_values[0].cpu().numpy()

    def _generate_continuation(seed_audio: "np.ndarray", seconds: int) -> "np.ndarray":
        # seed_audio shape: (channels, samples) at `sr` Hz.
        # transformers expects (batch, channels, samples) or (channels, samples) depending on version.
        seed_tensor = torch.from_numpy(seed_audio).to(device)
        if seed_tensor.ndim == 2:
            seed_tensor = seed_tensor.unsqueeze(0)  # (1, channels, samples)
        inputs = processor(
            audio=seed_tensor.cpu().numpy(),
            sampling_rate=sr,
            text=[parsed.music_prompt],
            padding=True,
            return_tensors="pt",
        )
        inputs = {k: v.to(device) for k, v in inputs.items()}
        audio_values = model.generate(
            **inputs,
            do_sample=True,
            max_new_tokens=int(seconds * TOKENS_PER_SECOND),
        )
        # Output INCLUDES the seed audio at the start; caller trims it.
        return audio_values[0].cpu().numpy()

    music: "np.ndarray | None" = None
    n_cont_so_far = 0

    for i, seg in enumerate(plan):
        kind = seg["kind"]
        print(
            f"--- Segment {i + 1}/{len(plan)} ({kind}) ---",
            file=sys.stderr,
        )

        if kind == "initial":
            segment_audio = _generate_text(SEGMENT_S)
        elif kind == "reanchor":
            torch.manual_seed(args.seed + i)
            segment_audio = _generate_text(SEGMENT_S)
        elif kind == "continuation":
            n_cont_so_far += 1
            assert music is not None
            seed_samples = args.overlap_seconds * sr
            seed_audio = music[..., -seed_samples:]
            full = _generate_continuation(seed_audio, SEGMENT_S)
            # Trim the leading overlap (which is the seed we already have).
            if full.shape[-1] >= seed_samples:
                segment_audio = full[..., seed_samples:]
            else:
                # Defensive: if the model returned less than expected, take whatever new content exists.
                segment_audio = full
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
