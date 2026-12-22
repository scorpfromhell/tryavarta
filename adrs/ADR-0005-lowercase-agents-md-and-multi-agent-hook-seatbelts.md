# ADR-0005: Lowercase `agents.md` App World Graph & Multi-Agent Hook Seatbelts

- **Status:** Accepted
- **Date:** 2026-12-22
- **Session(s):** `TRN-2026-12-22-001`
- **Related UGT(s):** `UGT-TRV-001`, `UGT-TRV-002`, `UGT-TRV-005`, `UGT-TRV-007`, `UGT-TRV-009`
- **Related Commit(s):** `92e6b2aedd754d97f26f630e89c7c684e9a0767f5b63a917688ae1ecede7fc80`

## Context

The repository must guide multiple AI coding agents (Antigravity, GitHub Copilot, Claude Code, Codex, Gemini CLI, Cursor) across Linux, macOS, and Windows without duplicating rules or pretending client-side hooks are an unbreakable security boundary.

## Decision

1. Keep [`agents.md`](../agents.md) strictly lowercase (aligned with Tryāvarta RFD vocabulary) and do **not** commit a parallel uppercase `AGENTS.md` that would collide on case-insensitive macOS/Windows filesystems.
2. Bridge discovery cleanly per platform using:
   - [`.agents/rules/tryavarta.md`](../.agents/rules/tryavarta.md) and [`.agents/hooks.json`](../.agents/hooks.json) for Antigravity.
   - [`.github/copilot-instructions.md`](../.github/copilot-instructions.md) and [`.github/hooks/tryavarta-hooks.json`](../.github/hooks/tryavarta-hooks.json) for GitHub Copilot (CLI and cloud agent).
   - [`.githooks/pre-commit`](../.githooks/pre-commit) and [`.githooks/commit-msg`](../.githooks/commit-msg) as opt-in local Git hooks (`git config core.hooksPath .githooks`).
3. Classify all Inner Loop agent hooks as **seatbelts, not locks**: they block `--no-verify`, reject thin commit messages, trigger transcript capture, and run `scripts/verify_repo.py` early, while [`.github/workflows/verify.yml`](../.github/workflows/verify.yml) + human PR review remain the authoritative Middle Loop gate.

## Consequences

- Cross-OS checkouts stay conflict-free while both Antigravity and GitHub Copilot load rules and deterministic guards automatically.
- Trust-boundary integrity is preserved because Inner Loop hooks cannot mint promotion authority.
