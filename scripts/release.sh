#!/usr/bin/env bash
# Build, verify and optionally publish a verified OJP Model release.
#
# Usage:
#   scripts/release.sh [VERSION] [TAG] [--publish]
#
# Example:
#   scripts/release.sh 0.3.0-rc3 v0.3.0-rc3

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VERSION="${1:-0.3.0-rc3}"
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

echo "=== Verify release files ==="
"$ROOT/scripts/verify.sh" --skip-foundation

echo "=== Build release package ==="
"$PYTHON" "$ROOT/scripts/build_release.py" --version "$VERSION" --tag "$TAG"

ZIP="$ROOT/dist/ojp-model-v${VERSION}-public.zip"
if [[ ! -f "$ZIP" ]]; then
  echo "Release archive was not created: $ZIP" >&2
  exit 1
fi

echo "=== Verify release archive ==="
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
unzip -q "$ZIP" -d "$TMP"
(
  cd "$TMP/ojp-model-v${VERSION}"
  shasum -a 256 -c SHA256SUMS
  "$PYTHON" -m compileall -q scripts
)
echo "Archive verified: $ZIP"
echo "SHA-256: $(shasum -a 256 "$ZIP" | awk '{print $1}')"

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
  gh release create "$TAG" \
    "$ROOT"/dist/* \
    --repo obinnajohnphill/ojp-model-releases \
    --title "OJP Model v${VERSION} — Initial Public Release" \
    --notes-file "$ROOT/RELEASE_NOTES.md" \
    --prerelease
fi
