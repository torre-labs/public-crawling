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
execute arbitrary programs from this repository. For every new processing
run, it reads the active manifest and verifies the downloaded checksums. If it
cannot confirm the active manifest, it does not start new processing.

## Repository structure

- `manifest.json`: published release and artifact list.
- `schemas/`: JSON schemas.
- `rules/`: deterministic rules read by the installed app.
- `prompts/`: instructions for local models.
- `tests/`: anonymous public contract examples.
- `spider/contract-map.json`: relationship between public files and Spider.
- `docs/spider-contract-inventory.md`: covered and server-owned contracts.
- `scripts/validate.py`: repository consistency check.
- `.github/workflows/validate.yml`: runs the check on every change.

This draft covers source cleaning, page classification, job-draft assembly,
company extraction and normalization, the Torre organization draft, exact
field evidence, and the submission sent to Spider. Spider still authenticates
the user, verifies Torre IDs, deduplicates through Discovery, validates the
result, and publishes it.

Before asking the local model, the app applies a small deterministic page
check. It safely identifies clear talent pools, empty career-site shells, and
short application-only pages. Other pages continue to model classification;
the deterministic check does not try to recognize every possible page.

After a page is confirmed as one specific job, the app checks its JSON-LD
`JobPosting` data. It locks title and company values only when one reliable
record is selected and the exact value also appears in the captured page text.
The local model receives those locked values but cannot rewrite them. Missing,
hidden, or ambiguous values remain unset and continue through normal local
processing.

The local app does not invent company IDs. It first asks Spider to resolve the
canonical company. Spider returns the organization fields that the app places
in the job draft. Spider verifies those fields again when it receives the
completed submission.

The exact current coverage and remaining work are listed in
[`docs/spider-contract-inventory.md`](docs/spider-contract-inventory.md).

## Keeping Spider and this repository aligned

From a checkout of this repository, compare it with Spider:

```bash
python3 scripts/check_spider_alignment.py --spider-repo /path/to/spider-v2
```

The checker compares model instructions exactly. It also checks the important
Spider type and normalization markers used by the public schemas and rules.
If a marker changes, the public contract must be reviewed and versioned.

The current files were bootstrapped from Spider. After the public repository is
officially created, portable contract changes begin here. Copy reviewed exact
artifacts into Spider with:

```bash
python3 scripts/sync_to_spider.py --spider-repo /path/to/spider-v2
```

`sync_from_spider.py` remains only as a bootstrap and migration helper. Neither
synchronization command rewrites schemas or rules automatically. Those files
express decisions and require a human review and a new version.

## Changes

Every processing artifact must have its own version and checksum in the
manifest. A release remains `draft` until its rules, examples, and expected
results have been reviewed together. A Spider change that affects a public
contract must update both repositories in the same coordinated release.
