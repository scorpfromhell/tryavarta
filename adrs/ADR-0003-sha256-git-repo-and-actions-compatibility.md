# ADR-0003: SHA-256 Git Repository Compatibility & Full-History CI Checkout

- **Status:** Accepted
- **Date:** 2026-12-22
- **Session(s):** `TRN-2026-12-22-001`
- **Related UGT(s):** `UGT-TRV-001`, `UGT-TRV-006`
- **Related Commit(s):** `8fe661dfa87742f94a8c44e37e975145ff5b35ae63cb5c9fc9e905d45e1c9a2f`, `ef333012c1b22e859edd5b8da0f0e8c30f3eef4b648c9b028d2fd4dab6637c78`

## Context

`scorpfromhell/tryavarta` is initialized with Git's **SHA-256 object format** (`extensions.objectformat = sha256`), producing 64-character hexadecimal commit IDs instead of 40-character SHA-1 hashes. Initial GitHub Actions runs using `actions/checkout@v4` failed with `fatal: couldn't find remote ref` (`UGT-TRV-001`). Additionally, shallow `fetch-depth: 1` checkouts prevent CI from verifying historical `git:commit:sha256:<64-hex>` references in ledgers and ADRs (`UGT-TRV-006`).

## Decision

1. Pin all GitHub Actions workflows ([`.github/workflows/verify.yml`](../.github/workflows/verify.yml), [`.github/workflows/pages.yml`](../.github/workflows/pages.yml)) to SHA-256-capable, Node 24-compatible major versions (`actions/checkout@v7`, `actions/setup-python@v7`, `actions/configure-pages@v6`, `actions/upload-pages-artifact@v5`, `actions/deploy-pages@v5`).
2. Configure `fetch-depth: 0` on `verify.yml` so [`scripts/verify_repo.py`](../scripts/verify_repo.py) can verify every 64-hex commit reference via `git cat-file -t <sha> == commit`.
3. Require all real repository attestation references in [`ugt/ledger.jsonl`](../ugt/ledger.jsonl), [`adrs/index.jsonl`](../adrs/index.jsonl), and [`transcripts/index.jsonl`](../transcripts/index.jsonl) to use full 64-hex SHA-256 hashes.

## Consequences

- Middle Loop CI executes reliably on GitHub's SHA-256 preview repositories and verifies commit provenance cryptographically against Git history.
- Future workflows or third-party actions must be audited for 64-char SHA-256 object-ID compatibility before adoption.
