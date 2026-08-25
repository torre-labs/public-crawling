#!/usr/bin/env python3
"""Exercise deterministic page preclassification without dependencies."""

from __future__ import annotations

import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


def classify(text: str, rules: dict[str, object]) -> str | None:
    normalized = " ".join(text.casefold().split())
    talent = rules["talentPool"]
    if any(
        0 <= normalized.find(marker) < talent["markerMustStartBeforeCharacter"]
        for marker in talent["markers"]
    ):
        return "talent_pool"

    form = rules["applicationForm"]
    if len(re.findall(r"\w+", normalized)) <= form["maximumWords"] and all(
        marker in normalized for marker in form["requiredMarkers"]
    ):
        return "application_form"

    empty = rules["emptyOrBlocked"]
    has_role_content = any(marker in normalized for marker in empty["roleContentMarkers"])
    shell_hits = sum(marker in normalized for marker in empty["shellMarkers"])
    if shell_hits >= empty["minimumShellMarkerMatches"] and not has_role_content:
        return "empty_or_blocked"
    return None


def main() -> None:
    rules = json.loads(
        (ROOT / "rules/page-classification/1.1.0.json").read_text(encoding="utf-8")
    )["deterministicPreclassification"]
    cases = json.loads(
        (ROOT / "tests/page-preclassification/1.1.0/cases.json").read_text(
            encoding="utf-8"
        )
    )
    for case in cases:
        actual = classify(case["text"], rules)
        if actual != case["expectedPageType"]:
            raise SystemExit(
                f"{case['id']}: expected {case['expectedPageType']}, got {actual}"
            )
    print(f"Valid deterministic page preclassification with {len(cases)} cases")


if __name__ == "__main__":
    main()
