#!/usr/bin/env python3
"""Fail when public contracts no longer match their current Spider sources."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent.parent


def fail(message: str) -> None:
    raise SystemExit(f"Spider alignment failed: {message}")


def load_map() -> dict[str, Any]:
    return json.loads((ROOT / "spider/contract-map.json").read_text(encoding="utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--spider-repo", required=True, type=Path)
    args = parser.parse_args()

    mappings = load_map().get("mappings")
    if not isinstance(mappings, list):
        fail("spider/contract-map.json must contain mappings")

    for mapping in mappings:
        mapping_id = mapping["id"]
        public_path = ROOT / mapping["publicPath"]
        spider_path = args.spider_repo.resolve() / mapping["spiderPath"]
        if not public_path.is_file():
            fail(f"{mapping_id}: missing public file {mapping['publicPath']}")
        if not spider_path.is_file():
            fail(f"{mapping_id}: missing Spider file {mapping['spiderPath']}")

        mode = mapping["mode"]
        if mode == "exact":
            if public_path.read_bytes() != spider_path.read_bytes():
                fail(f"{mapping_id}: exact copy has changed")
            continue
        if mode == "tokens":
            spider_text = spider_path.read_text(encoding="utf-8")
            missing = [token for token in mapping["requiredTokens"] if token not in spider_text]
            if missing:
                fail(f"{mapping_id}: Spider no longer contains {missing}")
            continue
        fail(f"{mapping_id}: unknown comparison mode {mode}")

    print(f"Public contracts align with Spider across {len(mappings)} mappings")


if __name__ == "__main__":
    main()
