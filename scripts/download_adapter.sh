#!/usr/bin/env bash
# Download the verified OJP Model v0.3.0-RC3 adapter release assets.
#
# The adapter weights and adapter configuration are distributed as release
# assets, not committed to the Git repository. The release archive already
# contains them; this script is for Git clones and manual installs.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ADAPTER_DIR="$ROOT/adapters/ojp-model-v0.3.0-rc1"
BASE_URL="https://github.com/obinnajohnphill/ojp-model-releases/releases/download/v0.3.0-rc3"
ADAPTER_SHA="6b86168bb8396cfa1f8798d0f9324f75906c012d473a44d9a26a32f991e40d0a"
CONFIG_SHA="2d6470445e4d0ae3c3f6d3c11ce865c7af72dc3df40f39220083747a8515a612"

usage() {
  cat <<'EOF'
Usage: scripts/download_adapter.sh

Downloads the verified RC3 adapter assets into
adapters/ojp-model-v0.3.0-rc1/ and verifies their SHA-256 checksums:

  ojp-model-v0.3.0-rc3-adapter.safetensors
  adapter_config.json

Existing files with the correct checksum are kept. Existing files with a
different checksum are never overwritten; the script stops with an error.
EOF
}

if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then
  usage
  exit 0
fi
if [[ $# -gt 0 ]]; then
  echo "Unknown option: $1" >&2
  usage >&2
  exit 2
fi

sha256() {
  shasum -a 256 "$1" | awk '{print $1}'
}

fetch_if_needed() {
  local url="$1" dest="$2" expected="$3" label="$4"
  if [[ -s "$dest" ]]; then
    if [[ "$(sha256 "$dest")" == "$expected" ]]; then
      echo "$label already present and verified"
      return 0
    fi
    echo "Existing $label has an unexpected checksum: $dest" >&2
    echo "Refusing to overwrite. Move it aside and re-run." >&2
    exit 1
  fi
  echo "Downloading $label ..."
  curl -fL --retry 3 --retry-delay 2 -o "$dest.part" "$url"
  local actual
  actual="$(sha256 "$dest.part")"
  if [[ "$actual" != "$expected" ]]; then
    rm -f "$dest.part"
    echo "Checksum mismatch for $label" >&2
    echo "Expected: $expected" >&2
    echo "Actual:   $actual" >&2
    exit 1
  fi
  mv "$dest.part" "$dest"
  echo "$label verified"
}

mkdir -p "$ADAPTER_DIR"
fetch_if_needed \
  "$BASE_URL/ojp-model-v0.3.0-rc3-adapter.safetensors" \
  "$ADAPTER_DIR/adapters.safetensors" \
  "$ADAPTER_SHA" \
  "adapter weights"
fetch_if_needed \
  "$BASE_URL/adapter_config.json" \
  "$ADAPTER_DIR/adapter_config.json" \
  "$CONFIG_SHA" \
  "adapter configuration"

echo "Adapter assets ready at $ADAPTER_DIR"
