#!/usr/bin/env bash
# Liberty Lens pipeline validation harness.
#
# Runs in two phases:
#   Phase 1 (always): dry-run assertions against every script. No model downloads, no GPU.
#                     Should take < 5 seconds. Catches regressions in argv construction,
#                     parsers, plan computation, and orchestrator wiring.
#   Phase 2 (optional, --real): exercises the actual generators end-to-end on a 1-shot
#                     fixture. Only runs the components whose Python deps are installed.
#                     Produces real artefacts under ${OUT_DIR}/clips/tiktok/.
#
# Usage:
#   scripts/tests/run_pipeline_test.sh           # Phase 1 only (fast)
#   scripts/tests/run_pipeline_test.sh --real    # Phase 1 + Phase 2 (slow, needs deps)
#
# Exit codes:
#   0 — everything that ran, passed
#   1 — at least one assertion failed
#   2 — usage error

set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "${HERE}/../.." && pwd)"
FIXTURE_DIR="${HERE}/fixture"
OUT_DIR="${1:-}"
REAL_MODE=0

case "${1:-}" in
    --real) REAL_MODE=1; OUT_DIR="" ;;
    --help|-h)
        sed -n '2,/^$/p' "$0" | sed 's/^# \{0,1\}//'
        exit 0
        ;;
    "") ;;
    *)
        echo "Unknown argument: $1" >&2
        exit 2
        ;;
esac

# Use a fresh temp workspace so each run is clean.
WORK_DIR="$(mktemp -d -t liberty-lens-test.XXXXXX)"
cp "${FIXTURE_DIR}"/*.md "${WORK_DIR}/"

trap 'echo ""; echo "Work dir preserved at: ${WORK_DIR}"' EXIT

PASS=0
FAIL=0
SKIP=0

pass() { printf "  \033[32m✓\033[0m %s\n" "$1"; PASS=$((PASS + 1)); }
fail() { printf "  \033[31m✗\033[0m %s\n" "$1"; FAIL=$((FAIL + 1)); }
skip() { printf "  \033[33m–\033[0m %s\n" "$1"; SKIP=$((SKIP + 1)); }

section() { printf "\n\033[1m== %s ==\033[0m\n" "$1"; }

assert_contains() {
    # $1 = label, $2 = file/output, $3 = pattern
    if grep -q -- "$3" "$2"; then
        pass "$1"
    else
        fail "$1 (expected to find '$3')"
    fi
}

assert_exit_zero() {
    # $1 = label, last_status from caller
    if [ "$2" -eq 0 ]; then
        pass "$1 (exit 0)"
    else
        fail "$1 (exit $2)"
    fi
}

assert_file_exists() {
    if [ -f "$2" ]; then
        pass "$1 ($(basename "$2") exists)"
    else
        fail "$1 ($2 missing)"
    fi
}

has_python_module() {
    python3 -c "import $1" >/dev/null 2>&1
}

run_capture() {
    # $1 = output file, rest = command. Captures stderr+stdout.
    local out="$1"
    shift
    "$@" >"${out}" 2>&1
    return $?
}

# ---------------------------------------------------------------------------
section "Phase 1 — dry-run assertions (no heavy deps)"
# ---------------------------------------------------------------------------

# 1. parse_prompts.py — should produce JSON with master_prompt + music_prompt + 1 shot.
run_capture "${WORK_DIR}/parse_prompts.out" python3 "${ROOT}/scripts/parse_prompts.py" "${WORK_DIR}/tiktok.video-prompts.md"
assert_exit_zero "parse_prompts.py runs" $?
assert_contains "parse_prompts.py extracts master_prompt" "${WORK_DIR}/parse_prompts.out" '"master_prompt"'
assert_contains "parse_prompts.py extracts music_prompt" "${WORK_DIR}/parse_prompts.out" '"music_prompt"'
assert_contains "parse_prompts.py extracts at least one shot" "${WORK_DIR}/parse_prompts.out" '"number": 1'
# Confirm master_prompt does NOT slurp the music block (regression test for v0.5.0 bug).
if python3 -c "
import json, sys
data = json.load(open('${WORK_DIR}/parse_prompts.out'))
assert 'Music prompt' not in data['master_prompt'], 'master_prompt leaks into music block'
assert 'Soft minimal' in data['music_prompt'], 'music_prompt missing expected text'
" 2>/dev/null; then
    pass "parse_prompts.py master/music separation"
else
    fail "parse_prompts.py master/music separation"
fi

# 2. parse_script.py — should produce JSON array with narration text.
run_capture "${WORK_DIR}/parse_script.out" python3 "${ROOT}/scripts/parse_script.py" "${WORK_DIR}/tiktok.script.md"
assert_exit_zero "parse_script.py runs" $?
assert_contains "parse_script.py extracts narration" "${WORK_DIR}/parse_script.out" 'Pipeline validation test'
assert_contains "parse_script.py extracts on-screen text" "${WORK_DIR}/parse_script.out" '"on_screen_text"'

# 3. generate_clip.py --dry-run — should print the correct mlx_video module path.
run_capture "${WORK_DIR}/generate_clip.out" python3 "${ROOT}/scripts/generate_clip.py" \
    --prompt "A simple test card." \
    --aspect 9:16 \
    --output "${WORK_DIR}/shot-01.mp4" \
    --dry-run
assert_exit_zero "generate_clip.py --dry-run runs" $?
assert_contains "generate_clip.py invokes ltx-2-mlx CLI" "${WORK_DIR}/generate_clip.out" 'ltx-2-mlx generate'
assert_contains "generate_clip.py uses --output flag (dgrauet style)" "${WORK_DIR}/generate_clip.out" '\-\-output'
assert_contains "generate_clip.py uses 576×1024 for 9:16" "${WORK_DIR}/generate_clip.out" '--width 576'
assert_contains "generate_clip.py uses 193 frames by default" "${WORK_DIR}/generate_clip.out" '--frames 193'
assert_contains "generate_clip.py passes --frame-rate 24 (required by ltx-2-mlx)" "${WORK_DIR}/generate_clip.out" '--frame-rate 24'
assert_contains "generate_clip.py defaults to dgrauet/ltx-2.3-mlx-q4" "${WORK_DIR}/generate_clip.out" 'dgrauet/ltx-2.3-mlx-q4'
assert_contains "generate_clip.py defaults to --distilled pipeline" "${WORK_DIR}/generate_clip.out" '--distilled'

# 4. generate_narration.py --dry-run — should map en (default) to af_heart.
run_capture "${WORK_DIR}/generate_narration.out" python3 "${ROOT}/scripts/generate_narration.py" \
    --script "${WORK_DIR}/tiktok.script.md" \
    --output-dir "${WORK_DIR}/clips/tiktok" \
    --dry-run
assert_exit_zero "generate_narration.py --dry-run runs" $?
assert_contains "generate_narration.py reports Kokoro model" "${WORK_DIR}/generate_narration.out" 'mlx-community/Kokoro-82M'
assert_contains "generate_narration.py defaults to af_heart" "${WORK_DIR}/generate_narration.out" 'Voice: af_heart'
assert_contains "generate_narration.py plans shot 01" "${WORK_DIR}/generate_narration.out" 'shot-01.narration.wav'

# 4b. generate_narration.py with --lang pt-BR — should switch to pf_dora.
run_capture "${WORK_DIR}/generate_narration_pt.out" python3 "${ROOT}/scripts/generate_narration.py" \
    --script "${WORK_DIR}/tiktok.script.md" \
    --output-dir "${WORK_DIR}/clips/tiktok" \
    --lang pt-BR --dry-run
assert_exit_zero "generate_narration.py pt-BR runs" $?
assert_contains "generate_narration.py pt-BR uses pf_dora" "${WORK_DIR}/generate_narration_pt.out" 'Voice: pf_dora'
assert_contains "generate_narration.py pt-BR uses Brazilian Portuguese lang_code" "${WORK_DIR}/generate_narration_pt.out" 'Brazilian Portuguese'

# 4c. generate_narration.py with --lang en-AU — should switch to bm_lewis.
run_capture "${WORK_DIR}/generate_narration_au.out" python3 "${ROOT}/scripts/generate_narration.py" \
    --script "${WORK_DIR}/tiktok.script.md" \
    --output-dir "${WORK_DIR}/clips/tiktok" \
    --lang en-AU --dry-run
assert_exit_zero "generate_narration.py en-AU runs" $?
assert_contains "generate_narration.py en-AU uses bm_lewis" "${WORK_DIR}/generate_narration_au.out" 'Voice: bm_lewis'

# 5. generate_music.py --dry-run — should plan 1 segment for 8s, 7 segments for 180s.
run_capture "${WORK_DIR}/generate_music_8.out" python3 "${ROOT}/scripts/generate_music.py" \
    --prompts "${WORK_DIR}/tiktok.video-prompts.md" \
    --output "${WORK_DIR}/clips/tiktok/music.wav" \
    --duration 8 --dry-run
assert_exit_zero "generate_music.py 8s runs" $?
assert_contains "generate_music.py 8s plan: 1 segment" "${WORK_DIR}/generate_music_8.out" '1 segments (1 initial'

run_capture "${WORK_DIR}/generate_music_180.out" python3 "${ROOT}/scripts/generate_music.py" \
    --prompts "${WORK_DIR}/tiktok.video-prompts.md" \
    --output "${WORK_DIR}/clips/tiktok/music.wav" \
    --duration 180 --dry-run
assert_exit_zero "generate_music.py 180s runs" $?
assert_contains "generate_music.py 180s plan includes a re-anchor" "${WORK_DIR}/generate_music_180.out" '1 re-anchor'

# 5b. generate_music.py error paths.
run_capture "${WORK_DIR}/generate_music_missing.out" python3 "${ROOT}/scripts/generate_music.py" \
    --prompts "${WORK_DIR}/nope.video-prompts.md" \
    --output /tmp/x.wav --duration 30 --dry-run
if [ $? -ne 0 ]; then
    if grep -q 'Prompts file not found' "${WORK_DIR}/generate_music_missing.out"; then
        pass "generate_music.py reports friendly error for missing prompts file"
    else
        fail "generate_music.py missing-file error message"
    fi
else
    fail "generate_music.py should exit non-zero on missing file"
fi

# 6. generate_video.py --dry-run — orchestrator runs every sub-script.
# Set up a directory layout the orchestrator expects.
mkdir -p "${WORK_DIR}/output_dir"
cp "${WORK_DIR}/tiktok.video-prompts.md" "${WORK_DIR}/output_dir/"
cp "${WORK_DIR}/tiktok.script.md" "${WORK_DIR}/output_dir/"
run_capture "${WORK_DIR}/generate_video.out" python3 "${ROOT}/scripts/generate_video.py" \
    --dir "${WORK_DIR}/output_dir" \
    --platform tiktok --dry-run
assert_exit_zero "generate_video.py --dry-run runs" $?
assert_contains "generate_video.py runs --- Shot 1 step" "${WORK_DIR}/generate_video.out" 'Shot 1'
assert_contains "generate_video.py runs --- Narration step" "${WORK_DIR}/generate_video.out" '\-\-\- Narration \-\-\-'
assert_contains "generate_video.py runs --- Music step" "${WORK_DIR}/generate_video.out" '\-\-\- Music \-\-\-'
assert_contains "generate_video.py ends with mux dry-run" "${WORK_DIR}/generate_video.out" 'would mux'

# ---------------------------------------------------------------------------
if [ "${REAL_MODE}" -eq 1 ]; then
    section "Phase 2 — real generation (slow; opt-in via --real)"
    # ---------------------------------------------------------------------------

    REAL_DIR="${WORK_DIR}/real_output"
    REAL_CLIPS="${REAL_DIR}/clips/tiktok"
    mkdir -p "${REAL_CLIPS}"
    cp "${WORK_DIR}/tiktok.video-prompts.md" "${REAL_DIR}/"
    cp "${WORK_DIR}/tiktok.script.md" "${REAL_DIR}/"

    # 2a. ltx-2-mlx / generate_clip.py — produce a real 8s clip.
    if command -v ltx-2-mlx >/dev/null 2>&1; then
        echo "  Running real ltx-2-mlx clip generation (first run downloads ~3-21 GB; subsequent runs 1-3 min on M-series)..."
        if python3 "${ROOT}/scripts/generate_clip.py" \
            --prompt "$(grep -A1 '^## Shot 1' "${REAL_DIR}/tiktok.video-prompts.md" | tail -1)" \
            --master-prompt "$(grep -A1 '^## Master prompt' "${REAL_DIR}/tiktok.video-prompts.md" | tail -1)" \
            --aspect 9:16 \
            --output "${REAL_CLIPS}/shot-01.mp4" \
            >"${WORK_DIR}/real_clip.log" 2>&1; then
            assert_file_exists "ltx-2-mlx produced shot-01.mp4" "${REAL_CLIPS}/shot-01.mp4"
        else
            fail "ltx-2-mlx clip generation failed (see ${WORK_DIR}/real_clip.log)"
        fi
    else
        skip "ltx-2-mlx not installed (clone github.com/dgrauet/ltx-2-mlx and run \`uv sync --all-extras\`)"
    fi

    # 2b. mlx-audio / generate_narration.py — produce a real narration WAV.
    if has_python_module mlx_audio; then
        echo "  Running real mlx-audio narration (may take 10-30s)..."
        if python3 "${ROOT}/scripts/generate_narration.py" \
            --script "${REAL_DIR}/tiktok.script.md" \
            --output-dir "${REAL_CLIPS}" \
            >"${WORK_DIR}/real_narration.log" 2>&1; then
            assert_file_exists "mlx-audio produced shot-01.narration.wav" "${REAL_CLIPS}/shot-01.narration.wav"
        else
            fail "mlx-audio narration failed (see ${WORK_DIR}/real_narration.log)"
        fi
    else
        skip "mlx-audio not installed (pip install mlx-audio scipy)"
    fi

    # 2c. transformers / generate_music.py — produce a real 8s music WAV.
    if has_python_module transformers; then
        echo "  Running real transformers MusicGen (may take 60-180s, downloads model on first run)..."
        if python3 "${ROOT}/scripts/generate_music.py" \
            --prompts "${REAL_DIR}/tiktok.video-prompts.md" \
            --output "${REAL_CLIPS}/music.full.wav" \
            --duration 8 \
            >"${WORK_DIR}/real_music.log" 2>&1; then
            assert_file_exists "transformers produced music.full.wav" "${REAL_CLIPS}/music.full.wav"
        else
            fail "transformers MusicGen failed (see ${WORK_DIR}/real_music.log)"
        fi
    else
        skip "transformers not installed (pip install transformers torch scipy)"
    fi

    # 2d. End-to-end generate_video.py — only if all three deps available.
    if command -v ltx-2-mlx >/dev/null 2>&1 && has_python_module mlx_audio && has_python_module transformers; then
        echo "  Running end-to-end generate_video.py (may take 2-5 minutes)..."
        if python3 "${ROOT}/scripts/generate_video.py" \
            --dir "${REAL_DIR}" \
            --platform tiktok \
            >"${WORK_DIR}/real_video.log" 2>&1; then
            assert_file_exists "end-to-end produced tiktok.video.mp4" "${REAL_DIR}/tiktok.video.mp4"
            assert_file_exists "end-to-end produced tiktok.video.no-audio.mp4" "${REAL_DIR}/tiktok.video.no-audio.mp4"
        else
            fail "End-to-end pipeline failed (see ${WORK_DIR}/real_video.log)"
        fi
    else
        skip "End-to-end skipped — at least one of ltx-2-mlx / mlx-audio / transformers is missing"
    fi
fi

# ---------------------------------------------------------------------------
section "Summary"
# ---------------------------------------------------------------------------
printf "Passed: %d\n" "${PASS}"
printf "Failed: %d\n" "${FAIL}"
printf "Skipped: %d\n" "${SKIP}"

if [ "${FAIL}" -gt 0 ]; then
    exit 1
fi
exit 0
