#!/usr/bin/env bash
# Verify the OJP Model release repository files, optional foundation checksums,
# deterministic baseline tests and cross-platform CLI tests. This script does
# not load a language model.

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

if [[ -d "$ROOT/tests" ]]; then
  echo "Running cross-platform CLI unit and integration tests..."
  "$PYTHON" -m unittest \
    tests.test_ojp_platform \
    tests.test_ojp_models \
    tests.test_ojp_backend \
    tests.test_ojp_cli \
    tests.test_ojp_install \
    tests.test_ojp_cpu_gpu \
    tests.test_streaming_security \
    tests.test_package_release
fi

if [[ -f "$ROOT/scripts/ojp_cli.py" ]]; then
  echo "Running deterministic CLI smoke..."
  OJP_HOME="$TMP/ojp-home" "$PYTHON" "$ROOT/scripts/ojp_cli.py" smoke --skip-runtime --json >/dev/null
fi

echo "Verification passed."
