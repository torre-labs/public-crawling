#!/usr/bin/env python3
"""Validate the job-location examples and deterministic Torre mapping."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent.parent
OFFSET = re.compile(r"^[+-](0[0-9]|1[0-4]):[0-5][0-9]$")
KEEP = re.compile(
    r"\b(remote|hybrid|on[- ]?site|presencial|location|ubicaci[oó]n|based|"
    r"work(?:ing)? from|trabaj(?:ar|e|ando) desde|anywhere|worldwide|global|"
    r"latin america|north america|europe|apac|pacific time|eastern time|"
    r"central time|mountain time|gmt[+-]?\d*|cet|pst|pdt|est|edt)\b",
    re.IGNORECASE,
)
COMPANY_ONLY = re.compile(
    r"\b(headquarters|headquartered|founded|main office|company office|"
    r"offices in|sede|fundad[oa]|oficinas en)\b",
    re.IGNORECASE,
)
ROLE_LINK = re.compile(
    r"\b(role|position|job|puesto|vacante|work|trabaj|based|ubicad)\w*\b",
    re.IGNORECASE,
)
REMOTE = re.compile(r"\b(remote|remoto|remota|work from|trabaj\w* desde)\b", re.IGNORECASE)
HYBRID = re.compile(r"\b(hybrid|h[ií]brid[oa])\b", re.IGNORECASE)
ONSITE = re.compile(r"\b(on[- ]?site|presencial)\b", re.IGNORECASE)
WORLDWIDE = re.compile(
    r"\b(anywhere|worldwide|global|cualquier lugar del mundo)\b",
    re.IGNORECASE,
)
REGION_OR_TIMEZONE = re.compile(
    r"\b(latin america|latam|north america|south america|europe|europa|apac|"
    r"emea|pacific time|eastern time|central time|mountain time|atlantic time|"
    r"central european time|eastern european time|pst|pdt|pt|est|edt|et|cst|"
    r"cdt|ct|mst|mdt|mt|ast|adt|cet|cest|eet|eest|gmt[+-]?\d*|utc[+-]?\d*)\b",
    re.IGNORECASE,
)


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def select_location_lines(source: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+|\n+", source)
    selected = []
    for part in parts:
        value = part.strip()
        if not value or not KEEP.search(value):
            continue
        if COMPANY_ONLY.search(value) and not ROLE_LINK.search(value):
            continue
        selected.append(value)
    return selected


def finalize_extraction(
    selected_lines: list[str], model_extraction: dict[str, Any]
) -> dict[str, Any]:
    """Apply rules the app owns after the model has interpreted the text."""
    selected_text = "\n".join(selected_lines)
    model_scope = model_extraction.get("scopeValues", [])
    scope_values = [
        value
        for value in model_scope
        if isinstance(value, str) and value and value in selected_text
    ]

    if HYBRID.search(selected_text):
        location_type = "hybrid" if scope_values else "unresolved"
    elif ONSITE.search(selected_text):
        location_type = "physical_location" if scope_values else "unresolved"
    elif REMOTE.search(selected_text):
        if WORLDWIDE.search(selected_text):
            location_type = "remote_anywhere"
            scope_values = []
        elif any(REGION_OR_TIMEZONE.search(value) for value in scope_values):
            location_type = "remote_timezones"
        elif scope_values:
            location_type = "remote_countries"
        else:
            location_type = "remote_anywhere"
    else:
        location_type = "unresolved"
        scope_values = []

    return {
        "schemaVersion": "1.0.0",
        "locationType": location_type,
        "scopeValues": scope_values,
    }


def normalize(extraction: dict[str, Any], resolver: dict[str, Any] | None) -> Any:
    if extraction["locationType"] == "unresolved":
        return None
    if resolver is None:
        raise ValueError("resolved extraction needs resolver output")

    place_type = extraction["locationType"]
    locations = resolver["locations"]
    timezones = resolver["timezones"]
    place = {
        "remote": place_type != "physical_location",
        "anywhere": place_type == "remote_anywhere",
        "timezone": place_type == "remote_timezones",
        "locationType": place_type,
        "location": locations,
    }
    return {"place": place, "timezones": timezones}


def validate_extraction(source: str, extraction: dict[str, Any]) -> None:
    required = {
        "schemaVersion",
        "locationType",
        "scopeValues",
    }
    if set(extraction) != required or extraction["schemaVersion"] != "1.0.0":
        raise ValueError("invalid extraction shape")
    for quote in [
        *extraction["scopeValues"],
    ]:
        if quote not in source:
            raise ValueError(f"value is not exact source text: {quote}")

    if extraction["locationType"] == "unresolved":
        if extraction["scopeValues"]:
            raise ValueError("unresolved extraction contains a location")
        return

    place_type = extraction["locationType"]
    if place_type == "remote_anywhere" and extraction["scopeValues"]:
        raise ValueError("remote_anywhere cannot contain restrictions")
    if place_type in {"remote_countries", "hybrid", "physical_location"}:
        if not extraction["scopeValues"]:
            raise ValueError(f"{place_type} needs a role location")
    if place_type == "remote_timezones" and not extraction["scopeValues"]:
        raise ValueError("remote_timezones needs a region or timezone")


def validate_normalized(value: Any) -> None:
    if value is None:
        return
    place = value["place"]
    place_type = place["locationType"]
    locations = place["location"]
    timezones = value["timezones"]
    if place_type == "remote_countries":
        if not locations or timezones:
            raise ValueError("invalid remote country result")
        for location in locations:
            if not re.fullmatch(r"[A-Z]{2}", location.get("countryCode", "")):
                raise ValueError("invalid country code")
            if not location.get("countryName") or not isinstance(location.get("timezone"), (int, float)):
                raise ValueError("incomplete country result")
    elif place_type == "remote_timezones":
        if locations or len(timezones) != 2 or any(not OFFSET.fullmatch(item) for item in timezones):
            raise ValueError("invalid timezone result")
    elif place_type == "remote_anywhere":
        if locations or timezones or not place["anywhere"]:
            raise ValueError("invalid remote anywhere result")
    elif not locations or timezones:
        raise ValueError("hybrid and physical locations need resolved places")


def main() -> None:
    payload = load(ROOT / "tests/job-location/1.0.0/cases.json")
    for case in payload["cases"]:
        extraction = case["expectedExtraction"]
        validate_extraction(case["sourceText"], extraction)
        selected = select_location_lines(case["sourceText"])
        if selected != case["expectedEvidence"]:
            raise SystemExit(
                f"{case['id']}: selected {selected}, expected {case['expectedEvidence']}"
            )
        finalized = finalize_extraction(selected, case.get("modelExtraction", extraction))
        if finalized != extraction:
            raise SystemExit(
                f"{case['id']}: finalized {finalized}, expected {extraction}"
            )
        normalized = normalize(extraction, case["resolverOutput"])
        validate_normalized(normalized)
        if normalized != case["expectedPlace"]:
            raise SystemExit(f"{case['id']}: normalized result differs")
    print(f"Valid job-location contract with {len(payload['cases'])} cases")


if __name__ == "__main__":
    main()
