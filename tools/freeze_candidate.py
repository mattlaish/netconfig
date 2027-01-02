#!/usr/bin/env python3
"""Freeze or check the R67.17 release-candidate source manifest.

The manifest lists every source file (the same set the SPDX SBOM covers) with
its mode, size and SHA-256. The R67.17 runner binds qualification evidence to
the manifest's hash and refuses live gates when the tree no longer matches it,
so any source change after the freeze requires a new freeze and a full rerun.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_NAME = "R67_17_SOURCE_MANIFEST.json"
sys.path.insert(0, str(ROOT / "tools"))
import release_metadata  # noqa: E402


def entries(root: Path = ROOT):
    result = []
    for path in release_metadata.source_files(root):
        data = path.read_bytes()
        result.append({
            "mode": "0755" if path.stat().st_mode & 0o111 else "0644",
            "path": path.relative_to(root).as_posix(),
            "sha256": hashlib.sha256(data).hexdigest(),
            "size": len(data),
        })
    return result


def build(root: Path = ROOT):
    return {
        "corrective_rc": True,
        "development_update": "Consolidated corrective source release after the 67.16 RPM",
        "feature_freeze": True,
        "files": entries(root),
        "release": release_metadata.VERSION,
        "schema_revision": release_metadata.SCHEMA,
    }


def drift(root: Path = ROOT):
    """Differences between the frozen manifest and the tree; empty when it matches."""
    path = root / MANIFEST_NAME
    if not path.is_file():
        return ["manifest absent"]
    frozen = json.loads(path.read_text(encoding="utf-8"))
    current = build(root)
    problems = []
    if frozen.get("release") != current["release"]:
        problems.append(f"release {frozen.get('release')} != {current['release']}")
    old = {e["path"]: e for e in frozen.get("files", [])}
    new = {e["path"]: e for e in current["files"]}
    problems += [f"removed {p}" for p in sorted(old.keys() - new.keys())]
    problems += [f"added {p}" for p in sorted(new.keys() - old.keys())]
    problems += [f"changed {p}" for p in sorted(old.keys() & new.keys()) if old[p] != new[p]]
    return problems


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="report drift instead of writing")
    args = parser.parse_args()
    if args.check:
        problems = drift()
        if problems:
            print("candidate drift: " + "; ".join(problems[:20]) + (" ..." if len(problems) > 20 else ""))
            return 1
        print("candidate manifest PASS")
        return 0
    manifest = build()
    (ROOT / MANIFEST_NAME).write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n",
                                      encoding="utf-8", newline="\n")
    print(f"froze {manifest['release']}: {len(manifest['files'])} source files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
