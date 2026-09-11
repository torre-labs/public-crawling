#!/usr/bin/env python3
"""Exercise the deterministic job, evidence, and enrichment rules."""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent.parent


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def locate(value: Any, path: str) -> tuple[Any, str]:
    parts = path.split(".")
    for part in parts[:-1]:
        value = value[int(part)] if isinstance(value, list) else value[part]
    return value, parts[-1]


def apply_mutation(submission: dict[str, Any], case: dict[str, Any]) -> None:
    for mutation in [case["set"]] if "set" in case else case.get("sets", []):
        parent, key = locate(submission, mutation["path"])
        if isinstance(parent, list):
            parent[int(key)] = mutation["value"]
        else:
            parent[key] = mutation["value"]
    if "remove" in case:
        parent, key = locate(submission, case["remove"]["path"])
        if isinstance(parent, list):
            parent.pop(int(key))
        else:
            parent.pop(key)


def validate_evidence(
    evidence_items: list[dict[str, Any]], documents: list[dict[str, Any]]
) -> list[str]:
    errors: set[str] = set()
    document_blocks = {
        document["contentHash"]: {block["id"]: block for block in document["blocks"]}
        for document in documents
    }
    for document in documents:
        actual_hash = hashlib.sha256(document["rawText"].encode()).hexdigest()
        if actual_hash != document["contentHash"]:
            errors.add("document.content_hash_mismatch")
    for evidence in evidence_items:
        blocks = document_blocks.get(evidence["documentHash"])
        if blocks is None:
            errors.add("evidence.unknown_document")
            continue
        block = blocks.get(evidence["blockId"])
        if block is None:
            errors.add("evidence.unknown_block")
            continue
        start, end = evidence["start"], evidence["end"]
        if not 0 <= start < end <= len(block["text"]):
            errors.add("evidence.invalid_span")
        elif block["text"][start:end] != evidence["quote"]:
            errors.add("evidence.quote_mismatch")
    return sorted(errors)


def validate(submission: dict[str, Any]) -> list[str]:
    errors: set[str] = set()
    job = submission["opportunityDraft"]
    if len(job["details"]) != 1 or job["details"][0]["content"] != job["description"]:
        errors.add("opportunity.description_mismatch")

    place = job["place"]
    place_type = place["locationType"]
    valid_place = {
        "remote_anywhere": (
            place["remote"]
            and place["anywhere"]
            and not place["timezone"]
            and not place["location"]
            and not job["timezones"]
        ),
        "remote_countries": (
            place["remote"]
            and not place["anywhere"]
            and not place["timezone"]
            and bool(place["location"])
            and not job["timezones"]
        ),
        "remote_timezones": (
            place["remote"]
            and not place["anywhere"]
            and place["timezone"]
            and not place["location"]
            and len(job["timezones"]) == 2
        ),
        "hybrid": (
            place["remote"]
            and not place["anywhere"]
            and not place["timezone"]
            and bool(place["location"])
            and not job["timezones"]
        ),
        "physical_location": (
            not place["remote"]
            and not place["anywhere"]
            and not place["timezone"]
            and bool(place["location"])
            and not job["timezones"]
        ),
    }.get(place_type, False)
    if not valid_place:
        errors.add("opportunity.invalid_place")

    documents = [submission["jobDocument"], *submission["companyDocuments"]]
    all_evidence = [
        *submission["jobEvidence"],
        *submission.get("companyEnrichment", {}).get("evidence", []),
    ]
    errors.update(validate_evidence(all_evidence, documents))

    job_document_hash = submission["jobDocument"]["contentHash"]
    for evidence in submission["jobEvidence"]:
        if (
            evidence["fieldPath"] == "place"
            and evidence["documentHash"] != job_document_hash
        ):
            errors.add("opportunity.place_evidence_not_job_source")

    enrichment = submission.get("companyEnrichment")
    if enrichment:
        extraction = enrichment["extraction"]
        threshold = load(ROOT / "rules/company-enrichment/1.0.0.json")["confidenceThreshold"]
        evidenced_fields = {item["fieldPath"] for item in enrichment["evidence"]}
        for field, score in extraction["confidence_scores"].items():
            if (
                extraction[field] is not None
                and score >= threshold
                and field not in evidenced_fields
            ):
                errors.add("company.missing_evidence")
        fields = enrichment["normalizedFields"]
        organization = enrichment["organizationDraft"]
        if organization["name"] != fields["name"]:
            errors.add("company.organization_name_mismatch")
        if organization.get("websiteUrl") != fields.get("website"):
            errors.add("company.organization_website_mismatch")

    return sorted(errors)


def main() -> None:
    cases = load(ROOT / "tests/processing-contracts/1.0.0/cases.json")
    valid = cases["validSubmission"]
    actual = validate(valid)
    if actual:
        raise SystemExit(f"valid-submission: expected [], got {actual}")

    for case in cases["invalidCases"]:
        submission = copy.deepcopy(valid)
        apply_mutation(submission, case)
        actual = validate(submission)
        if actual != case["expectedErrors"]:
            raise SystemExit(f"{case['id']}: expected {case['expectedErrors']}, got {actual}")
    print(f"Valid processing contracts with {1 + len(cases['invalidCases'])} cases")


if __name__ == "__main__":
    main()
