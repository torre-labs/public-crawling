#!/usr/bin/env python3
"""Validate the public-crawling manifest with Python's standard library."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
ALLOWED_STATUS = {"draft", "active", "retired"}
ALLOWED_TYPES = {"schema", "rule", "prompt", "skill", "test"}


def fail(message: str) -> None:
    raise SystemExit(f"Invalid manifest: {message}")


def main() -> None:
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("formatVersion") != 1:
        fail("formatVersion must be 1")
    if not isinstance(manifest.get("release"), str) or not manifest["release"]:
        fail("release is required")
    if manifest.get("status") not in ALLOWED_STATUS:
        fail("unknown status")
    if not isinstance(manifest.get("artifacts"), list):
        fail("artifacts must be an array")

    seen_ids: set[str] = set()
    for artifact in manifest["artifacts"]:
        if not isinstance(artifact, dict):
            fail("every artifact must be an object")
        artifact_id = artifact.get("id")
        if not isinstance(artifact_id, str) or not artifact_id:
            fail("every artifact needs an id")
        if artifact_id in seen_ids:
            fail(f"duplicate artifact id: {artifact_id}")
        seen_ids.add(artifact_id)
        if artifact.get("type") not in ALLOWED_TYPES:
            fail(f"unknown artifact type: {artifact.get('type')}")
        if not isinstance(artifact.get("version"), str) or not artifact["version"]:
            fail(f"artifact {artifact.get('id')} has no version")

        relative_path = artifact.get("path")
        if (
            not isinstance(relative_path, str)
            or Path(relative_path).is_absolute()
            or ".." in Path(relative_path).parts
        ):
            fail(f"unsafe artifact path: {relative_path}")
        artifact_path = ROOT / relative_path
        if not artifact_path.is_file():
            fail(f"missing artifact: {relative_path}")

        expected_hash = artifact.get("sha256")
        if not isinstance(expected_hash, str) or not re.fullmatch(r"[a-f0-9]{64}", expected_hash):
            fail(f"invalid SHA-256 for {relative_path}")
        actual_hash = hashlib.sha256(artifact_path.read_bytes()).hexdigest()
        if actual_hash != expected_hash:
            fail(f"checksum mismatch: {relative_path}")

    print(f"Valid draft manifest with {len(seen_ids)} artifacts")


if __name__ == "__main__":
    main()
