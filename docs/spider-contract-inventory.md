# Spider contract inventory

This file states what the public repository currently shares with Spider and
what remains owned only by Torre's servers.

## Covered in this draft

- the cleaned source document sent by a local app;
- the distinction between a real job, a listing, a talent pool, a form, and an
  unusable page;
- exact title and company prefill from visible JSON-LD `JobPosting` data;
- Spider's current job-draft structure and its local-model instructions;
- Spider's current LLM company-extraction structure and instructions;
- the normalized portable company fields and Torre organization draft;
- exact evidence for locally extracted job and company fields; and
- the envelope used to submit the local result to Spider.

The exact file relationships are recorded in
[`spider/contract-map.json`](../spider/contract-map.json).

## Still owned by Spider and Torre

- authentication and permission checks;
- canonical company resolution and Torre identifiers;
- global job deduplication through Discovery;
- final validation, publication, retries, and audit history;
- private provider credentials and provider-specific enrichment; and
- internal database, queue, and API details.

These are not local-model instructions and must not be copied into this public
repository.

## Not yet portable

- local skill and strength extraction;
- local geolocation and address normalization;
- the submission API response and correction messages; and
- compatibility tests against the desktop runtime.

Each item should be added only with a schema, deterministic rules, anonymous
examples, and a Spider alignment check.
