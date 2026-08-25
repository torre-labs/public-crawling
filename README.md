# public-crawling

Public source of truth for the files used by Torre's decentralized crawling
applications.

Status: **draft**. Nothing in this repository is approved for production use
yet.

## What belongs here

- JSON schemas that define inputs and outputs;
- deterministic processing and validation rules;
- prompts used by local models;
- agent skills and their instructions; and
- anonymous test cases and expected results.

Secrets, Torre credentials, personal profiles, private browsing data, and raw
production records must never be committed.

## How an application will use it

1. Read [`manifest.json`](manifest.json).
2. Confirm that the release is active and compatible with the installed app.
3. Download only the listed files.
4. Verify each file's SHA-256 checksum.
5. Run the files through the code already installed with the app.

Repository files are data and instructions. The app must not download and
execute arbitrary programs from this repository.

## Repository structure

- `manifest.json`: published release and artifact list.
- `schemas/`: JSON schemas.
- `rules/`: deterministic rules read by the installed app.
- `prompts/`: instructions for local models.
- `tests/`: anonymous public contract examples.
- `scripts/validate.py`: repository consistency check.
- `.github/workflows/validate.yml`: runs the check on every change.

The first draft covers one small flow: classify a source document and verify
that every important claim points to an exact source block. It does not yet
define job payload assembly, company enrichment, or publication.

## Changes

Every processing artifact must have its own version and checksum in the
manifest. A release remains `draft` until its rules, examples, and expected
results have been reviewed together.
