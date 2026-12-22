#!/usr/bin/env bash
# Reproducible local installation for OJP Model v0.3.0-RC3.
# Creates a virtual environment, installs pinned dependencies, downloads the
# authorised foundation checkpoint (unless skipped) and verifies the release.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEFAULT_FOUNDATION="$ROOT/training/checkpoints/muse-glimmer-oqe"
FOUNDATION_PATH="${OJP_FOUNDATION_PATH:-}"
SKIP_FOUNDATION=0
SKIP_PLATFORM=0
LOCKED=0

usage() {
  cat <<'EOF'
Usage: scripts/install.sh [options]

Options:
  --skip-foundation        Do not download the foundation checkpoint
  --foundation-path PATH   Use an existing foundation checkpoint at PATH
  --locked                 Install the full verified environment lock file
  --skip-platform-check    Skip the macOS Apple Silicon check
  -h, --help               Show this help

Environment:
  OJP_FOUNDATION_PATH      Alternative to --foundation-path

The foundation checkpoint is not bundled. Without --skip-foundation the
installer downloads PokeBench/Muse-Glimmer-1.5-30B-oQe-9.2G-MLX from Hugging
Face (approximately 9.23 GiB) and verifies it against BASE.sha256.
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --skip-foundation)
      SKIP_FOUNDATION=1
      shift
      ;;
    --foundation-path)
      FOUNDATION_PATH="${2:?--foundation-path requires a path}"
      shift 2
      ;;
    --locked)
      LOCKED=1
      shift
      ;;
    --skip-platform-check)
      SKIP_PLATFORM=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

if [[ "$SKIP_PLATFORM" -eq 0 ]]; then
  if [[ "$(uname -s)" != "Darwin" ]]; then
    echo "OJP Model v0.3.0-RC3 requires macOS on Apple Silicon." >&2
    echo "Use --skip-platform-check only for packaging or test environments." >&2
    exit 1
  fi
  if [[ "$(uname -m)" != "arm64" ]]; then
    echo "OJP Model v0.3.0-RC3 requires arm64 Apple Silicon." >&2
    exit 1
  fi
fi

find_python() {
  for candidate in python3.12 /opt/homebrew/bin/python3.12 /usr/local/bin/python3.12 python3; do
    if command -v "$candidate" >/dev/null 2>&1; then
      if "$candidate" -c 'import sys; raise SystemExit(0 if sys.version_info[:2] == (3, 12) else 1)' >/dev/null 2>&1; then
        command -v "$candidate"
        return 0
      fi
    fi
  done
  return 1
}

if ! PYTHON="$(find_python)"; then
  echo "Python 3.12 is required. Install Python 3.12 and re-run." >&2
  exit 1
fi

echo "Using Python: $PYTHON"
"$PYTHON" --version

if [[ ! -x "$ROOT/.venv/bin/python" ]]; then
  echo "Creating virtual environment at $ROOT/.venv"
  "$PYTHON" -m venv "$ROOT/.venv"
fi

VENV_PY="$ROOT/.venv/bin/python"
"$VENV_PY" -m pip install --disable-pip-version-check --quiet --upgrade pip

if [[ "$LOCKED" -eq 1 ]]; then
  echo "Installing verified environment lock..."
  "$VENV_PY" -m pip install --disable-pip-version-check --quiet -r "$ROOT/requirements-lock.txt"
else
  echo "Installing pinned direct dependencies..."
  "$VENV_PY" -m pip install --disable-pip-version-check --quiet -r "$ROOT/requirements.txt"
  echo "Installing Hugging Face download tool..."
  "$VENV_PY" -m pip install --disable-pip-version-check --quiet "huggingface_hub==2.8.0"
fi

echo "Ensuring verified adapter assets are present..."
"$ROOT/scripts/download_adapter.sh"

if [[ "$SKIP_FOUNDATION" -eq 0 ]]; then
  DEST="${FOUNDATION_PATH:-$DEFAULT_FOUNDATION}"
  "$ROOT/scripts/download_foundation.sh" --dest "$DEST"
  if [[ "$DEST" != "$DEFAULT_FOUNDATION" ]]; then
    mkdir -p "$ROOT/training/checkpoints"
    if [[ -e "$DEFAULT_FOUNDATION" && ! -L "$DEFAULT_FOUNDATION" ]]; then
      echo "A real directory exists at $DEFAULT_FOUNDATION; leaving it in place." >&2
    else
      ln -sfn "$DEST" "$DEFAULT_FOUNDATION"
      echo "Linked $DEFAULT_FOUNDATION -> $DEST"
    fi
  fi
else
  if [[ -n "$FOUNDATION_PATH" && "$FOUNDATION_PATH" != "$DEFAULT_FOUNDATION" ]]; then
    mkdir -p "$ROOT/training/checkpoints"
    if [[ -e "$DEFAULT_FOUNDATION" && ! -L "$DEFAULT_FOUNDATION" ]]; then
      echo "A real directory exists at $DEFAULT_FOUNDATION; leaving it in place." >&2
    else
      ln -sfn "$FOUNDATION_PATH" "$DEFAULT_FOUNDATION"
      echo "Linked $DEFAULT_FOUNDATION -> $FOUNDATION_PATH"
    fi
  fi
  echo "Skipping foundation download as requested."
fi

if [[ -f "$ROOT/training/checkpoints/muse-glimmer-oqe/config.json" ]]; then
  echo "Running release verification..."
  "$ROOT/scripts/verify.sh"
else
  echo "Running release verification without the foundation checkpoint..."
  "$ROOT/scripts/verify.sh" --skip-foundation
fi

cat <<EOF

Installation complete.

Next steps:
  source .venv/bin/activate
  python scripts/ojp_runtime_rc3_optimised.py "Calculate 4 * 7" --max-tokens 96 --diagnostics

Read INSTALLATION.md and MODEL_CARD.md before use. This is an experimental
public pre-release, not a production system.
EOF
