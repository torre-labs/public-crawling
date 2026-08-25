#!/usr/bin/env python3
"""Run the public page-classification contract examples without dependencies."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent.parent


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def validate(document: dict[str, Any], output: dict[str, Any], rules: dict[str, Any]) -> list[str]:
    errors: set[str] = set()
    blocks = {block["id"]: block for block in document["blocks"]}
    if len(blocks) != len(document["blocks"]):
        errors.add("document.duplicate_block_id")
    if hashlib.sha256(document["rawText"].encode()).hexdigest() != document["contentHash"]:
        errors.add("document.content_hash_mismatch")

    page_type = output.get("pageType")
    if page_type not in rules["pageTypes"]:
        errors.add("classification.unknown_page_type")
    evidence_fields: set[str] = set()
    title_quotes: list[str] = []
    for evidence in output.get("evidence", []):
        field = evidence.get("field")
        evidence_fields.add(field)
        block = blocks.get(evidence.get("blockId"))
        if block is None:
            errors.add("evidence.unknown_block")
            continue
        start, end = evidence.get("start"), evidence.get("end")
        if not isinstance(start, int) or not isinstance(end, int) or not 0 <= start < end <= len(block["text"]):
            errors.add("evidence.invalid_span")
            continue
        quote = evidence.get("quote")
        if block["text"][start:end] != quote:
            errors.add("evidence.quote_mismatch")
        if isinstance(quote, str) and len(quote) > rules["evidence"]["maximumQuoteCharacters"]:
            errors.add("evidence.quote_too_long")
        if block["kind"] in rules["evidence"]["forbiddenBlockKinds"].get(field, []):
            errors.add("evidence.forbidden_block_kind")
        if field == "roleTitle" and isinstance(quote, str):
            title_quotes.append(quote)

    if page_type == "specific_job":
        title = output.get("roleTitle")
        if not isinstance(title, str) or not title:
            errors.add("specific_job.missing_role_title")
        if "roleTitle" not in evidence_fields:
            errors.add("specific_job.missing_role_title_evidence")
        elif isinstance(title, str) and not any(title.casefold() in quote.casefold() for quote in title_quotes):
            errors.add("specific_job.role_title_not_in_evidence")
        if not evidence_fields.intersection(rules["specificJob"]["oneOfEvidenceFields"]):
            errors.add("specific_job.missing_role_content")
    elif output.get("roleTitle") is not None:
        errors.add("non_job.role_title_must_be_null")

    return sorted(errors)


def main() -> None:
    rules = load(ROOT / "rules/page-classification/1.0.0.json")
    cases = load(ROOT / "tests/page-classification/1.0.0/cases.json")
    for case in cases:
        actual = validate(case["document"], case["classification"], rules)
        if actual != case["expectedErrors"]:
            raise SystemExit(f"{case['id']}: expected {case['expectedErrors']}, got {actual}")
    print(f"Valid page-classification contract with {len(cases)} cases")


if __name__ == "__main__":
    main()
