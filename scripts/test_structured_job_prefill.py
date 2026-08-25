#!/usr/bin/env python3
"""Exercise deterministic JSON-LD JobPosting prefill rules."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit, urlunsplit


ROOT = Path(__file__).resolve().parent.parent


def is_job_posting(record: dict[str, Any]) -> bool:
    raw_type = record.get("@type")
    if isinstance(raw_type, str):
        return raw_type == "JobPosting"
    return isinstance(raw_type, list) and "JobPosting" in raw_type


def job_posting_records(values: list[Any]) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for value in values:
        if isinstance(value, list):
            records.extend(job_posting_records(value))
            continue
        if not isinstance(value, dict):
            continue
        if is_job_posting(value):
            records.append(value)
        graph = value.get("@graph")
        if isinstance(graph, list):
            records.extend(job_posting_records(graph))
    return records


def comparable_url(value: Any) -> str | None:
    if not isinstance(value, str) or not value.strip():
        return None
    parsed = urlsplit(value.strip())
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return None
    path = parsed.path.rstrip("/") or "/"
    return urlunsplit(
        (parsed.scheme.casefold(), parsed.netloc.casefold(), path, parsed.query, "")
    )


def select_record(records: list[dict[str, Any]], source_url: str) -> dict[str, Any] | None:
    expected_url = comparable_url(source_url)
    matching = [record for record in records if comparable_url(record.get("url")) == expected_url]
    if len(matching) == 1:
        return matching[0]
    return records[0] if not matching and len(records) == 1 else None


def nested_string(record: dict[str, Any], path: str) -> str | None:
    value: Any = record
    for part in path.split("."):
        if not isinstance(value, dict):
            return None
        value = value.get(part)
    return value.strip() if isinstance(value, str) and value.strip() else None


def structured_job_prefill(source_document: dict[str, Any], rules: dict[str, Any]) -> Any:
    records = job_posting_records(source_document.get("structuredData", []))
    record = select_record(records, source_document["sourceUrl"])
    if record is None:
        return None

    raw_text = source_document["rawText"]
    locked_fields: dict[str, str] = {}
    evidence: dict[str, str] = {}
    for field_rule in rules["fields"].values():
        value = nested_string(record, field_rule["sourcePath"])
        if value is not None and value in raw_text:
            target = field_rule["targetField"]
            locked_fields[target] = value
            evidence[target] = value
    if not locked_fields:
        return None
    return {
        "schemaVersion": rules["version"],
        "source": "json_ld_job_posting",
        "lockedFields": locked_fields,
        "evidence": evidence,
    }


def main() -> None:
    rules = json.loads(
        (ROOT / "rules/structured-job-prefill/1.0.0.json").read_text(encoding="utf-8")
    )
    suite = json.loads(
        (ROOT / "tests/structured-job-prefill/1.0.0/cases.json").read_text(encoding="utf-8")
    )
    for case in suite["cases"]:
        actual = structured_job_prefill(case["sourceDocument"], rules)
        if actual != case["expected"]:
            raise SystemExit(f"{case['id']}: expected {case['expected']}, got {actual}")
        if actual is not None:
            if actual["lockedFields"] != actual["evidence"]:
                raise SystemExit(f"{case['id']}: locked fields and evidence must match")
            if any(
                value not in case["sourceDocument"]["rawText"]
                for value in actual["evidence"].values()
            ):
                raise SystemExit(f"{case['id']}: evidence must be exact visible text")
    print(f"Valid structured job prefill with {len(suite['cases'])} cases")


if __name__ == "__main__":
    main()
