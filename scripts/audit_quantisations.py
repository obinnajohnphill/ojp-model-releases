#!/usr/bin/env python3
"""Audit pinned GGUF quantisation provenance and local model integrity.

Inspects the pinned MODEL_REGISTRY, verifies local model files against pinned
size/SHA-256 and GGUF metadata, and optionally queries the Hugging Face model
API to compare pinned sizes and LFS SHA-256 hashes with upstream metadata.
No third-party Python packages are required.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import urllib.request
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import ojp_models as models  # noqa: E402


def fetch_upstream(repo: str, timeout: float = 30.0) -> dict:
    url = f"https://huggingface.co/api/models/{repo}?blobs=true"
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            payload = json.load(response)
    except Exception as exc:
        return {"ok": False, "url": url, "error": str(exc), "files": {}}
    files = {}
    for sibling in payload.get("siblings", []):
        name = sibling.get("rfilename")
        lfs = sibling.get("lfs") or {}
        if not name:
            continue
        files[name] = {
            "size": lfs.get("size", sibling.get("size")),
            "sha256": lfs.get("sha256"),
        }
    return {
        "ok": True,
        "url": url,
        "revision": payload.get("sha"),
        "files": files,
    }


def audit(local_dirs: list[Path], fetch: bool, full_hash: bool) -> dict:
    upstream_cache: dict[str, dict] = {}
    entries = []
    for key, entry in models.MODEL_REGISTRY.items():
        item = {
            "key": key,
            "quant": entry["quant"],
            "filename": entry["filename"],
            "repo": entry["repo"],
            "url": entry["url"],
            "pinned_size": entry["size"],
            "pinned_sha256": entry["sha256"],
            "verified_inference": entry.get("verified_inference", False),
            "local": None,
            "upstream": None,
        }
        if fetch:
            repo = entry["repo"]
            if repo not in upstream_cache:
                upstream_cache[repo] = fetch_upstream(repo)
            upstream = upstream_cache[repo]
            file_info = upstream.get("files", {}).get(entry["filename"])
            if upstream.get("ok") and file_info:
                item["upstream"] = {
                    "source": upstream.get("url"),
                    "revision": upstream.get("revision"),
                    "size": file_info.get("size"),
                    "sha256": file_info.get("sha256"),
                    "size_matches": file_info.get("size") == entry["size"],
                    "sha256_matches": file_info.get("sha256") == entry["sha256"],
                }
            else:
                item["upstream"] = {
                    "source": upstream.get("url"),
                    "error": upstream.get("error") or "file not present upstream",
                }
        local_path = None
        for local_dir in local_dirs:
            candidate = local_dir / entry["filename"]
            if candidate.is_file():
                local_path = candidate
                break
        if local_path is not None:
            local = {
                "filename": local_path.name,
                "size": local_path.stat().st_size,
                "size_matches": local_path.stat().st_size == entry["size"],
                "architecture": None,
                "architecture_matches": False,
                "sha256": None,
                "sha256_matches": None,
                "verified": False,
                "error": None,
            }
            try:
                gguf = models.read_gguf_info(local_path)
                local["architecture"] = gguf.get("architecture")
                local["architecture_matches"] = gguf.get("architecture") == models.MUSE_ARCHITECTURE
                if full_hash:
                    actual = models.sha256_file(local_path)
                    local["sha256"] = actual
                    local["sha256_matches"] = actual == entry["sha256"]
                    local["verified"] = bool(
                        local["size_matches"]
                        and local["architecture_matches"]
                        and local["sha256_matches"]
                    )
                else:
                    local["verified"] = bool(
                        local["size_matches"] and local["architecture_matches"]
                    )
            except Exception as exc:
                local["error"] = str(exc)
            item["local"] = local
        entries.append(item)
    return {
        "schema": 1,
        "timestamp_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "architecture_expected": models.MUSE_ARCHITECTURE,
        "entries": entries,
        "q8_0_status": "not published in the pinned upstream GGUF repository",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local-dir", action="append", default=[])
    parser.add_argument("--no-upstream", action="store_true")
    parser.add_argument("--full-hash", action="store_true")
    parser.add_argument("--output")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    report = audit(
        [Path(path).expanduser() for path in args.local_dir],
        fetch=not args.no_upstream,
        full_hash=args.full_hash,
    )
    text = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output:
        out = Path(args.output).expanduser()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
    if args.json or not args.output:
        print(text, end="")
    else:
        print(f"Quantisation audit written to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
