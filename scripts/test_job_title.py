#!/usr/bin/env python3
"""Validate deterministic job-title recovery and the model fallback boundary."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent.parent
SEPARATORS = " \t\r\n/|·,;:–—-"
EMPLOYMENT_MARKERS = (
    "full-time",
    "full time",
    "part-time",
    "part time",
    "permanent",
    "contract",
    "tiempo completo",
    "medio tiempo",
)
WORKPLACE_MARKERS = ("hybrid", "remote", "on-site", "onsite", "híbrido", "remoto", "presencial")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def exact_substring(source: str, value: Any) -> str | None:
    if not isinstance(value, str) or not value.strip():
        return None
    match = re.search(re.escape(value.strip()), source, re.IGNORECASE)
    return match.group(0) if match else None


def consume_metadata_suffix(suffix: str, metadata: list[str]) -> bool:
    remaining = suffix
    consumed = 0
    while remaining:
        remaining = remaining.lstrip(SEPARATORS)
        if not remaining:
            return consumed > 0
        match = next(
            (
                value
                for value in sorted(metadata, key=len, reverse=True)
                if remaining.casefold().startswith(value.casefold())
            ),
            None,
        )
        if match is None:
            return False
        remaining = remaining[len(match) :]
        consumed += 1
    return consumed > 0


def title_before_metadata(header: str, metadata: list[str]) -> str | None:
    candidates: list[int] = []
    for value in metadata:
        if not isinstance(value, str) or not value.strip():
            continue
        for match in re.finditer(re.escape(value.strip()), header, re.IGNORECASE):
            if match.start() > 0:
                candidates.append(match.start())
    for start in sorted(set(candidates)):
        if not consume_metadata_suffix(header[start:], metadata):
            continue
        title = header[:start].strip(SEPARATORS + "*")
        if title:
            return title
    return None


def looks_like_full_concatenated_header(header: str, title: str) -> bool:
    if title.strip().casefold() != header.strip().casefold():
        return False
    normalized = title.casefold()
    return any(marker in normalized for marker in EMPLOYMENT_MARKERS) and any(
        marker in normalized for marker in WORKPLACE_MARKERS
    )


def finalize_title(
    header: str,
    trusted_title: Any,
    metadata: list[str],
    model_output: Any,
) -> dict[str, str | None]:
    trusted = exact_substring(header, trusted_title)
    if trusted and len(trusted) <= 120:
        return {"title": trusted, "source": "structured"}

    deterministic = title_before_metadata(header, metadata)
    if deterministic and len(deterministic) <= 120:
        return {"title": deterministic, "source": "metadata_suffix"}

    if isinstance(model_output, dict) and model_output.get("schemaVersion") == "1.0.0":
        model_title = exact_substring(header, model_output.get("title"))
        if (
            model_title
            and len(model_title) <= 120
            and not looks_like_full_concatenated_header(header, model_title)
        ):
            return {"title": model_title, "source": "model"}
    return {"title": None, "source": None}


def main() -> None:
    suite = load(ROOT / "tests/job-title/1.0.0/cases.json")
    for case in suite["cases"]:
        result = finalize_title(
            case["headerText"],
            case["trustedTitle"],
            case["knownMetadata"],
            case["modelOutput"],
        )
        expected = {"title": case["expectedTitle"], "source": case["expectedSource"]}
        if result != expected:
            raise SystemExit(f"{case['id']}: expected {expected}, got {result}")
    print(f"Valid job-title contract with {len(suite['cases'])} cases")


if __name__ == "__main__":
    main()
