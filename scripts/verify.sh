#!/usr/bin/env bash
# Verify the OJP Model v0.3.0-RC3 release files, foundation checksums and
# deterministic tests. This script does not load the language model.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SKIP_FOUNDATION=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --skip-foundation)
      SKIP_FOUNDATION=1
      shift
      ;;
    -h|--help)
      echo "Usage: scripts/verify.sh [--skip-foundation]"
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      exit 2
      ;;
  esac
done

if [[ -x "$ROOT/.venv/bin/python" ]]; then
  PYTHON="$ROOT/.venv/bin/python"
else
  PYTHON="${PYTHON:-python3}"
fi

cd "$ROOT"

echo "Verifying release checksums..."
shasum -a 256 -c SHA256SUMS

if [[ -f "$ROOT/training/checkpoints/muse-glimmer-oqe/config.json" ]]; then
  echo "Verifying foundation checksums..."
  shasum -a 256 -c BASE.sha256
elif [[ "$SKIP_FOUNDATION" -eq 1 ]]; then
  echo "Skipping foundation checksum verification (--skip-foundation)."
else
  echo "Foundation checkpoint not found at training/checkpoints/muse-glimmer-oqe." >&2
  echo "Run ./scripts/download_foundation.sh or use --skip-foundation." >&2
  exit 1
fi

echo "Compiling runtime scripts..."
"$PYTHON" -m compileall -q "$ROOT/scripts"

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$TMP/benchmarks"

for test in test_ojp_compute.py test_ojp_tool_registry.py test_ojp_atem.py; do
  echo "Running $test ..."
  (cd "$TMP" && PYTHONPATH="$ROOT/scripts" "$PYTHON" "$ROOT/scripts/$test") >/dev/null
done

echo "Verification passed."
