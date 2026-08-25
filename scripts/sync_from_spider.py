#!/usr/bin/env python3
"""Copy exact Spider artifacts and refresh manifest checksums."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent.parent


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--spider-repo", required=True, type=Path)
    args = parser.parse_args()

    contract_map = load(ROOT / "spider/contract-map.json")
    copied = 0
    for mapping in contract_map["mappings"]:
        if mapping["mode"] != "exact":
            continue
        source = args.spider_repo.resolve() / mapping["spiderPath"]
        destination = ROOT / mapping["publicPath"]
        if not source.is_file():
            raise SystemExit(f"Missing Spider source: {mapping['spiderPath']}")
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
        copied += 1

    manifest_path = ROOT / "manifest.json"
    manifest = load(manifest_path)
    for artifact in manifest["artifacts"]:
        artifact_path = ROOT / artifact["path"]
        artifact["sha256"] = hashlib.sha256(artifact_path.read_bytes()).hexdigest()
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    print(f"Copied {copied} exact artifacts and refreshed manifest checksums")


if __name__ == "__main__":
    main()
