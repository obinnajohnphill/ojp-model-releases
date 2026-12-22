#!/usr/bin/env bash
# Download the authorised Muse Glimmer 1.5 oQe MLX checkpoint.
# The foundation is not bundled with OJP Model. This script retrieves it from
# Hugging Face and verifies the files recorded in BASE.sha256.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEFAULT_DEST="$ROOT/training/checkpoints/muse-glimmer-oqe"
DEST="${OJP_FOUNDATION_PATH:-$DEFAULT_DEST}"
REPO="PokeBench/Muse-Glimmer-1.5-30B-oQe-9.2G-MLX"
FORCE=0

usage() {
  cat <<'EOF'
Usage: scripts/download_foundation.sh [--dest PATH] [--force]

Downloads the authorised quantised foundation checkpoint from Hugging Face:
  PokeBench/Muse-Glimmer-1.5-30B-oQe-9.2G-MLX

Options:
  --dest PATH   Destination directory (default: training/checkpoints/muse-glimmer-oqe)
  --force       Re-download even when the destination appears complete
  -h, --help    Show this help

The checkpoint is approximately 9.23 GiB. Downloading it is subject to the
upstream Apache 2.0 licence and the Muse Glimmer Usage Policy.
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dest)
      DEST="${2:?--dest requires a path}"
      shift 2
      ;;
    --force)
      FORCE=1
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

if [[ -x "$ROOT/.venv/bin/python" ]]; then
  PYTHON="$ROOT/.venv/bin/python"
else
  PYTHON="${PYTHON:-python3}"
fi

if ! "$PYTHON" -c "import huggingface_hub" >/dev/null 2>&1; then
  echo "huggingface_hub is not installed in $PYTHON." >&2
  echo "Run ./scripts/install.sh first, or install huggingface_hub==2.8.0." >&2
  exit 1
fi

required=(
  config.json
  generation_config.json
  tokenizer.json
  tokenizer_config.json
  chat_template.jinja
  model.safetensors.index.json
  model-00001-of-00002.safetensors
  model-00002-of-00002.safetensors
  LICENSE
  USAGE_POLICY.md
)

needs_download=0
if [[ "$FORCE" -eq 1 ]]; then
  needs_download=1
else
  for file in "${required[@]}"; do
    if [[ ! -s "$DEST/$file" ]]; then
      needs_download=1
      break
    fi
  done
fi

if [[ "$needs_download" -eq 1 ]]; then
  echo "Downloading $REPO"
  echo "Destination: $DEST"
  mkdir -p "$DEST"
  "$PYTHON" - "$REPO" "$DEST" <<'PY'
import sys
from huggingface_hub import snapshot_download

repo_id, dest = sys.argv[1], sys.argv[2]
snapshot_download(
    repo_id=repo_id,
    local_dir=dest,
    allow_patterns=[
        "config.json",
        "generation_config.json",
        "tokenizer.json",
        "tokenizer_config.json",
        "chat_template.jinja",
        "model.safetensors.index.json",
        "model-00001-of-00002.safetensors",
        "model-00002-of-00002.safetensors",
        "LICENSE",
        "USAGE_POLICY.md",
        "README.md",
    ],
)
PY
else
  echo "Foundation checkpoint already present at $DEST"
fi

missing=0
for file in "${required[@]}"; do
  if [[ ! -s "$DEST/$file" ]]; then
    echo "Missing required file: $DEST/$file" >&2
    missing=1
  fi
done
if [[ "$missing" -ne 0 ]]; then
  exit 1
fi

# BASE.sha256 uses paths relative to the repository root.
if [[ "$DEST" == "$DEFAULT_DEST" ]]; then
  echo "Verifying foundation checksums..."
  (cd "$ROOT" && shasum -a 256 -c BASE.sha256)
else
  echo "Custom destination used: $DEST"
  echo "Skipping BASE.sha256 path verification. To verify, link it as"
  echo "  training/checkpoints/muse-glimmer-oqe"
  echo "or run shasum -a 256 on the files against BASE.sha256 manually."
fi

echo "Foundation checkpoint ready at $DEST"
