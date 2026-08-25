#!/usr/bin/env python3
"""Copy exact public artifacts into a Spider checkout."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--spider-repo", required=True, type=Path)
    args = parser.parse_args()

    contract_map = json.loads(
        (ROOT / "spider/contract-map.json").read_text(encoding="utf-8")
    )
    copied = 0
    for mapping in contract_map["mappings"]:
        if mapping["mode"] != "exact":
            continue
        source = ROOT / mapping["publicPath"]
        destination = args.spider_repo.resolve() / mapping["spiderPath"]
        if not destination.is_file():
            raise SystemExit(f"Missing Spider destination: {mapping['spiderPath']}")
        shutil.copyfile(source, destination)
        copied += 1

    print(f"Copied {copied} exact public artifacts into Spider")


if __name__ == "__main__":
    main()
