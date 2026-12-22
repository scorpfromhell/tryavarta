# Tryāvarta (त्र्यावर्तः)

**Enterprise Verification Engineering: A Neurosymbolic Three-Loop Architecture**

> **Status:** RFD · Open for Discussion  
> **License:** Apache-2.0

*Etymology:* From Sanskrit **Tryāvartaḥ** (*tri* "three" + *āvarta* "cycle, returning turn, vortex") — three distinct engineering loops converging around a single shared institutional memory.

---

## Why Tryāvarta Exists

AI coding agents have made code generation abundant, shifting the primary software delivery bottleneck from **authoring** to **verification**. Across both greenfield and legacy brownfield codebases, ad-hoc agentic workflows fail in predictable ways:

* **Agent overclaiming:** Probabilistic models declare tasks complete or tests passing without executing deterministic checks.
* **Silent context drift:** Repo-local agent instructions diverge from authoritative security, data-classification, and disaster-recovery registries.
* **Combinatorial test bloat:** Asking agents to "add tests for this bug" rapidly accumulates slow, brittle full-stack integrated tests that obscure fault localization and invite reward-hacking.
* **Self-certification:** Treating LLM-as-a-Judge or workstation-local logs as promotion authority collapses the trust boundary between author and verifier.

**Tryāvarta** is a vendor-agnostic, CI-agnostic verification and governance architecture designed to turn these practitioner lessons into a repeatable operating model. It plugs into existing Git and CI/CD pipelines (such as Azure DevOps or GitHub Actions) without requiring a pipeline rewrite or locking teams into a single LLM or coding agent.

---

## Core Architecture: The Three-Loop Control Plane

Tryāvarta separates **probabilistic authoring** from **deterministic verification** across a **Neurosymbolic Airlock**, with all three loops converging on a common nexus—the **Shared Unified Gap Tracker (UGT)**.

1. **Inner Loop — Agentic Authoring *(Seconds / Minutes)***  
   Coding agents iterate rapidly against a repo-local **App World Graph** (`agents.md`, AST code maps, requirement traceability, spec-to-code mappings) with fast local backpressure. Everything on this side of the Airlock is treated as *untrusted claimant work* with zero signing authority.
2. **Middle Loop — Independent Verification *(PR / Hours)***  
   Isolated, deterministic gates enforce **Gate 2A** (cross-checking repo-local declarations against authoritative systems of record) and **Gate 2B** (blind mutation testing, property-based testing, contract checks, and legacy differential parity). Only the Middle Loop enforcement point holds signing keys to emit promotion receipts.
3. **Outer Loop — Compounding Governance *(Weeks / Portfolio)***  
   Mines cross-application patterns from the **Shared UGT** alongside proactive **External Standards & Field Patterns** (vetted via Shadow Mode + mandatory human sign-off) to permanently harden harnesses, gate rules, and stack adapters.

---

## The Four Load-Bearing Pillars

| Pillar | Core Invariant | Failure Mode Prevented |
| :--- | :--- | :--- |
| **1. Verification Independence** | The agent that writes the code can never authorize or sign its own promotion receipt. | LLM overclaiming & reward hacking |
| **2. Two-Layer Context Authority** | Local App World Graphs declare immediate context; Gate 2A reconciles them against authoritative systems of record. | Silent context & compliance drift |
| **3. Compounding Defect Memory** | Every local gap, bypass, or production escape feeds the Shared UGT to harden the harness across the portfolio. | Recurring defect classes |
| **4. Calibrated Human Oversight** | Mandatory HITL boundaries for high-risk intent and waivers paired with risk-weighted HOTL random-sample audits. | Oracle rot & HITL rubber-stamping |

---

## Key Operational Guardrails

* **Anti-Integrated-Test Bloat:** Outer Loop hardening defaults to focused unit/property-based invariants and explicit boundary contract checks (scaling *additively*) rather than full-stack integrated tests (scaling *multiplicatively*). Differential parity is used strictly as temporary scaffolding to safely recover undocumented legacy seams.
* **Anti-Defensive Controls:** Layered symbolic, neural, and socio-technical controls deter both algorithmic shortcuts (weakened assertions, World Graph tampering) and organizational shortcuts (permanent waivers, blame-shifting on gap trackers).
* **Append-Friendly Gap Tracking:** The Shared UGT uses append-friendly **JSONL** rather than monolithic CSVs to eliminate Git merge conflicts under concurrent multi-developer and multi-agent commits.
* **Honest Absence & Exact-Target Binding:** Missing or unauthenticated evidence is recorded explicitly as unverifiable rather than silently promoted; human approvals and time-boxed waivers bind to exact artifact digests.

---

## Standards Alignment & Emerging Tooling Radar

* **Target Attestation Standards:**
  * **RFC 9943 (IETF SCITT Architecture) & RFC 9942 (COSE Receipts):** Append-only transparency and portable, enforcement-point signed receipts.
  * **PAC-2026 Semantics:** Exact-target binding, non-compensating verification coordinates, honest absence, and single-use promotion permits.
* **Emerging Tooling Watchlist *(Non-Binding / Shadow-Mode)***:
  * **AEL (`ael.sh`) + KCL (CNCF):** Typed, KCL-backed App World Graph and deterministic drift checks (`ael.lock`).
  * **`agent-trace` (`agent-strace`):** Zero-LLM local session provenance and `cognitive-debt` tracking (strictly left of the Airlock).
  * **Apache Maka (Incubating):** Optional OS-sandboxed Inner Loop runtime host (workstation traces never replace Middle Loop receipts).

---

## Repository Structure

```text
tryavarta/
├── .github/
│   └── workflows/
│       ├── verify.yml                            # Schema, drift & HTML explainer CI checks
│       └── pages.yml                             # GitHub Pages deployment for the explainer
├── README.md                                     # Project overview & RFD entry point
├── LICENSE                                       # Apache-2.0 License
├── docs/
│   └── enterprise_verification_engineering.html  # Interactive RFD technical explainer
├── schemas/
│   └── ugt-record.schema.json                    # Draft 2020-12 schema for UGT records
└── examples/
    ├── sample_ugt.json                           # Illustrative UGT records (JSON array)
    └── sample_ugt.jsonl                          # Same records in append-friendly JSONL format
```

To explore the interactive architecture explainer, open `docs/enterprise_verification_engineering.html` directly in any modern browser.

---

## How to Contribute (RFD Feedback)

This RFD is open for practitioner critique and co-design. Feedback is especially welcome on:

* **Brownfield & SaaS Stack Adapters:** Lightweight deterministic receipts for legacy estates and low-code/SaaS platforms.
* **UGT Taxonomy Evolution:** Capturing upstream architecture, UI fidelity, and cross-system data contract gaps without creating metric gaming.
* **SCITT / SDLC Receipt Profiles:** Binding composite verification evidence and auto-expiring HITL waivers to standard receipt envelopes.

Open an Issue or Discussion thread with your threat model, stack constraints, or critique.

---

## License

Licensed under the [Apache License, Version 2.0](LICENSE).