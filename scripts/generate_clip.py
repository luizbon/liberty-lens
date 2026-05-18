"""Generate a single ~8-second video clip from one prompt using mlx-video.

Defaults match the resolution + frame-count table in v0.3.0 plan §Resolution table:
- 9:16  →  576 × 1024  (TikTok, Instagram Reel)
- 16:9  →  1024 × 576  (YouTube)

Frame count for 8s @ 24 fps with the 4n+1 constraint is 193.

Backends:
- ltx-2 (default): fastest, runs `python -m mlx_video.models.ltx_2.generate`.
  Default model: `notapalindrome/ltx23-mlx-av-q4` (pre-converted q4 LTX-2.3,
  ~3 GB, designed for fast inference on M-series).
- wan-2:           higher quality, requires `--wan-model-dir` pointing to converted Wan2.2 weights.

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
DEFAULT_LTX_MODEL_REPO = "notapalindrome/ltx23-mlx-av-q4"  # pre-converted q4 LTX-2.3, fast on M-series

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
        "mlx_video.models.ltx_2.generate",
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
        "--output-path",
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
        "mlx_video.models.wan_2.generate",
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
    ap.add_argument(
        "--ltx-model-repo",
        default=DEFAULT_LTX_MODEL_REPO,
        help=f"LTX-2 HuggingFace model repo (default: {DEFAULT_LTX_MODEL_REPO})",
    )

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
