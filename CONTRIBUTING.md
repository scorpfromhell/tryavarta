# Contributing to Tryāvarta (RFD → RFC → Formal)

Thank you for reviewing and co-designing the **Tryāvarta Three-Loop Verification Architecture**. Every external critique, threat model, or pull request flows through our **Outer Loop → World Graph** pipeline so nothing is lost in chat or email.

## 1. Where to Contribute

| Channel | Use For | Link / Template |
|---|---|---|
| **GitHub Discussions** | Open-ended RFD critique, threat models, legacy `.NET` / brownfield constraints, alternative architectures | [Discussions](https://github.com/scorpfromhell/tryavarta/discussions) |
| **GitHub Issues** | Structured feedback, spec change proposals, or UI/schema/doc bugs | [New Issue](https://github.com/scorpfromhell/tryavarta/issues/new/choose) (`rfd-feedback`, `spec-change-proposal`, `ugt-gap-report`) |
| **GitHub Pull Requests** | Direct edits to `specs/`, `schemas/`, `docs/`, or `scripts/` | Gated by [`.github/workflows/verify.yml`](.github/workflows/verify.yml) + Playwright E2E |

## 2. How Feedback Updates the Architecture

1. **Intake & Triage:** External feedback from an Issue or Discussion is triaged into either:
   - A `proposed` requirement (`REQ-*`) in [`world-graph/rtm.jsonl`](world-graph/rtm.jsonl) + [`specs/srs/requirements.ears.jsonl`](specs/srs/requirements.ears.jsonl), **or**
   - An Outer-Loop gap record in [`ugt/ledger.jsonl`](ugt/ledger.jsonl) (`origin_loop: "outer"`).
2. **Architectural Decision (`ADR-XXXX`):** Every accepted or declined architectural change is recorded in `adrs/ADR-XXXX-<slug>.md` and [`adrs/index.jsonl`](adrs/index.jsonl) with `external_refs` linking back to the originating Issue/Discussion URL.
3. **Spec & Explainer Sync:** Approved changes update `specs/` (`SRS` → `HLD` → `LLD` → `TP` → `UI`), [`docs/enterprise_verification_engineering.html`](docs/enterprise_verification_engineering.html), and [`README.md`](README.md).
4. **Deterministic Verification:** All PRs must pass [`scripts/verify_repo.py`](scripts/verify_repo.py) (`--require-jsonschema`) and [`tests/test_pages_e2e.py`](tests/test_pages_e2e.py) before merge. See [`agents.md`](agents.md) for coding-agent dogfooding rules.
