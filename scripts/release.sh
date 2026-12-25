#!/usr/bin/env bash
# Validate and optionally publish a verified OJP Model release.
#
# Usage:
#   OJP_PACKAGED_DIR=/path/to/verified-packaged-assets \
#     scripts/release.sh [VERSION] [TAG] [--publish]
#
# Example:
#   OJP_PACKAGED_DIR=/path/to/packaged-assets scripts/release.sh 0.3.2-rc1 v0.3.2-rc1 --publish

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VERSION="${1:-0.3.2-rc1}"
TAG="${2:-v${VERSION}}"
PUBLISH=0

for arg in "$@"; do
  if [[ "$arg" == "--publish" ]]; then
    PUBLISH=1
  fi
done

cd "$ROOT"

if [[ -x "$ROOT/.venv/bin/python" ]]; then
  PYTHON="$ROOT/.venv/bin/python"
else
  PYTHON="${PYTHON:-python3}"
fi

echo "=== Verify release files and deterministic tests ==="
"$ROOT/scripts/verify.sh" --skip-foundation

echo "=== Verify release manifest and checksums ==="
"$PYTHON" "$ROOT/scripts/build_release.py" --verify --version "$VERSION" --tag "$TAG"

if [[ -z "${OJP_PACKAGED_DIR:-}" ]]; then
  if [[ "$PUBLISH" -eq 1 ]]; then
    echo "OJP_PACKAGED_DIR is required to stage and publish release assets." >&2
    exit 1
  fi
  echo "OJP_PACKAGED_DIR not set; verification only completed."
  exit 0
fi

echo "=== Stage verified release assets ==="
"$PYTHON" "$ROOT/scripts/build_release.py" --stage "$OJP_PACKAGED_DIR" --version "$VERSION" --tag "$TAG"

if [[ "$PUBLISH" -eq 1 ]]; then
  if ! command -v gh >/dev/null 2>&1; then
    echo "gh CLI is required for --publish" >&2
    exit 1
  fi
  if gh release view "$TAG" --repo obinnajohnphill/ojp-model-releases >/dev/null 2>&1; then
    echo "Release $TAG already exists; refusing to overwrite." >&2
    exit 1
  fi
  if [[ ! -f "$ROOT/RELEASE_NOTES.md" ]]; then
    echo "RELEASE_NOTES.md is required for --publish" >&2
    exit 1
  fi
  TITLE="$("$PYTHON" - "$ROOT/RELEASE_MANIFEST.json" <<'PY'
import json, sys
manifest = json.load(open(sys.argv[1], encoding="utf-8"))
print(manifest["release_title"])
PY
)"
  gh release create "$TAG" \
    "$ROOT"/dist/* \
    --repo obinnajohnphill/ojp-model-releases \
    --title "$TITLE" \
    --notes-file "$ROOT/RELEASE_NOTES.md" \
    --prerelease
fi
