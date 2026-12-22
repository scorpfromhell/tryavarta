# ADR-0004: Shared Python Verification Kernel Across Hooks and CI

- **Status:** Accepted
- **Date:** 2026-12-22
- **Session(s):** `TRN-2026-12-22-001`
- **Related UGT(s):** `UGT-TRV-002`, `UGT-TRV-003`, `UGT-TRV-008`
- **Related Commit(s):** `92e6b2aedd754d97f26f630e89c7c684e9a0767f5b63a917688ae1ecede7fc80`

## Context

Duplicating validation logic separately inside `.github/workflows/verify.yml`, Antigravity hooks, GitHub Copilot hooks, and Git hooks creates immediate drift. We also evaluated Python vs. Node.js (`web-tree-sitter` `.wasm`) for repository tooling.

## Decision

1. Centralize deterministic repository verification in [`scripts/verify_repo.py`](../scripts/verify_repo.py) using standard-library Python 3.12 with an explicit `--require-jsonschema` flag that enforces `jsonschema` (`Draft202012Validator`) in CI (`.github/workflows/verify.yml`).
2. When `jsonschema` is absent in a local/Inner Loop environment, `verify_repo.py` executes a strict stdlib validator fallback and prints an explicit `WARN` notice (never silently claiming full Draft 2020-12 coverage).
3. Defer introducing Node.js / `package.json` / `web-tree-sitter` `.wasm` dependencies until the framework stage requires multi-language browser/CLI `.wasm` AST parsing for App World Graph extraction.

## Consequences

- Zero `node_modules/` or lockfile overhead during the RFD/RFC stages while preserving single-source-of-truth parity between Inner Loop hooks and Middle Loop CI.
- Reversing or extending this for `.wasm` Tree-sitter AST graphs later is isolated to adding a Node/WASM extractor module feeding `world-graph/graph.json`.
