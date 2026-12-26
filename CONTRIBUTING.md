# Contributing to Tryāvarta (RFD → RFC → Formal)

Thank you for reviewing and co-designing the **Tryāvarta Three-Loop Verification Architecture**.

> **Zero ceremony to critique ideas:** You do **not** need to learn EARS, MADR 4.0, JSON Schemas, or run Playwright/CI just to challenge this RFD. A blunt 2-sentence reply in **[GitHub Discussions](https://github.com/scorpfromhell/tryavarta/discussions)** explaining what breaks in your stack is the highest-value contribution you can make.

## 1. Where to Contribute

| Channel | Effort / Setup | Use For | Link / Template |
|---|---|---|---|
| **GitHub Discussions** | Zero setup (~30s) | Open-ended RFD critique, brownfield/legacy constraints, threat models, alternative architectures | [Discussions](https://github.com/scorpfromhell/tryavarta/discussions) · [Start Critique](https://github.com/scorpfromhell/tryavarta/discussions/new?category=general&title=%5BRFD%20Critique%5D%3A%20Where%20this%20breaks%20in%20our%20stack) |
| **GitHub Issues** | Zero setup (~1m) | Structured feedback, spec change proposals, or UI/schema/doc bugs | [New Issue](https://github.com/scorpfromhell/tryavarta/issues/new/choose) (`rfd-feedback`, `spec-change-proposal`, `ugt-gap-report`) |
| **GitHub Pull Requests** | Local/CI gates | Direct edits to `specs/`, `schemas/`, `docs/`, or `scripts/` | Gated by [`.github/workflows/verify.yml`](.github/workflows/verify.yml) + Playwright E2E |
| **Security Vulnerabilities** | Private only | Undisclosed vulnerabilities or unpatched bypasses | Follow [`SECURITY.md`](SECURITY.md) — **do not** open public issues or PRs |

## 2. How Maintainers Route Your Feedback

Every external critique, threat model, or pull request is triaged by maintainers into our **Outer Loop → World Graph** pipeline so nothing is lost in chat or email:

1. **Intake & Triage:** External feedback from a Discussion or Issue is triaged into either:
   - A `proposed` requirement (`REQ-*`) in [`world-graph/rtm.jsonl`](world-graph/rtm.jsonl) + [`specs/srs/requirements.ears.jsonl`](specs/srs/requirements.ears.jsonl), **or**
   - An Outer-Loop gap record in [`ugt/ledger.jsonl`](ugt/ledger.jsonl) (`origin_loop: "outer"`).
2. **Architectural Decision (`ADR-XXXX`):** Every accepted or declined architectural change is recorded in `adrs/ADR-XXXX-<slug>.md` and [`adrs/index.jsonl`](adrs/index.jsonl) with `external_refs` linking back to the originating Discussion/Issue URL.
3. **Spec & Explainer Sync:** Approved changes update `specs/` (`SRS` → `HLD` → `LLD` → `TP` → `UI`), [`docs/rfd-summary.md`](docs/rfd-summary.md), [`docs/enterprise_verification_engineering.html`](docs/enterprise_verification_engineering.html), and [`README.md`](README.md).
4. **Deterministic Verification (for Code/Spec PRs only):** PRs that modify repository files must pass [`scripts/verify_repo.py`](scripts/verify_repo.py) (`--require-jsonschema`), [`tests/test_pages_e2e.py`](tests/test_pages_e2e.py), [`conformance/run_conformance.py`](conformance/run_conformance.py) (`--strict`), and `tests/exp_*.py --strict` before merge. For clean-room adoption in your own repository, see [`conformance/CLEAN_ROOM_SPEC.md`](conformance/CLEAN_ROOM_SPEC.md) and [`agents.md`](agents.md).
