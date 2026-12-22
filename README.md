# Tryāvarta (त्र्यावर्तः)

**Enterprise Verification Engineering (RFD): A Neurosymbolic Three-Loop Architecture**
for auditable, deterministic verification of AI coding agents.

> **Status:** RFD · Open for Discussion 

*Etymology:* From Sanskrit **Tryāvartaḥ** (*tri* "three" + *āvarta* "cycle, returning turn, vortex") — three distinct engineering loops converging around a single shared institutional memory.

---

## Why Tryāvarta Exists

Coding agents have made code generation cheap and turned **verification** into the primary enterprise bottleneck. Ad-hoc agentic workflows fail in predictable ways at enterprise scale: agents overclaim completion, drift from authoritative security and data-classification registries, bloat CI with brittle integrated tests, and treat LLM self-review as proof.

**Tryāvarta** is a vendor-agnostic verification and governance operating model designed for heterogeneous enterprise estates (Cloud, Legacy Brownfield, On-Prem, and Enterprise SaaS). It integrates with existing Git and CI/CD pipelines (such as Azure DevOps or GitHub Actions) without requiring a pipeline rewrite.

---

## Core Architecture: The Three-Loop Control Plane

Tryāvarta separates **probabilistic authoring** from **deterministic verification** across a **Neurosymbolic Airlock**, with all three loops anchored to a common nexus—the **Shared Enterprise UGT (Unified Gap Tracker)**.

1. **Inner Loop — Agentic Authoring *(Seconds / Minutes)***  
   Coding agents iterate rapidly against a repo-local **App World Graph** (`agents.md` / specs, AST maps, RTMs) with fast local backpressure. Everything on this side of the Airlock is treated as *untrusted claimant work*.
2. **Middle Loop — Independent Verification *(PR / Hours)***  
   Isolated, deterministic gates enforce **Gate 2A** (cross-checking local repo claims against authoritative Enterprise DR and C1–C4 registries) and **Gate 2B** (blind mutation testing, property-based testing, and brownfield differential parity). Only the Middle Loop enforcement point holds signing keys to emit promotion receipts.
3. **Outer Loop — Compounding Governance *(Weeks / Portfolio)***  
   Mines cross-application patterns from the **Shared Enterprise UGT** alongside proactive **External Standards & Field Patterns** (filtered through Shadow-Mode trials + human sign-off) to permanently harden harnesses, gate rules, and stack adapters across the portfolio.

---

## The Four Load-Bearing Pillars

| Pillar | Core Invariant | Failure Mode Prevented |
| :--- | :--- | :--- |
| **1. Verification Independence** | The agent that writes the code can never authorize or sign its own promotion receipt. | LLM overclaiming & reward hacking |
| **2. Two-Layer Context Authority** | Local App World Graphs declare immediate context; Gate 2A reconciles them against authoritative enterprise systems of record. | Silent context & compliance drift |
| **3. Compounding Defect Memory** | Every local gap, bypass, or production escape feeds the Shared UGT to harden the harness for every app. | Recurring defect classes |
| **4. Calibrated Human Oversight** | Mandatory HITL boundaries for high-risk intent/waivers paired with risk-weighted HOTL random-sample audits. | Oracle rot & HITL rubber-stamping |

---

## Key Operational Guardrails

* **Anti-Integrated-Test Bloat:** Outer Loop hardening defaults to focused unit/property-based invariants and boundary contract checks rather than combinatorial end-to-end test bloat. Full-stack differential parity is used strictly as temporary scaffolding for legacy brownfield seams.
* **Anti-Defensive Controls:** Actively blocks both algorithmic shortcuts (weakened assertions, World Graph tampering) and organizational shortcuts (permanent Audit-Mode waivers, blame-shifting on UGT entries).
* **Honest Absence & Exact-Target Binding:** Missing or unauthenticated evidence is recorded explicitly as unverifiable rather than silently promoted; human approvals and time-boxed waivers bind to exact artifact digests.

---

## Standards Alignment & Tooling Radar

* **Target Attestation Standards:** Aligned with **RFC 9943 (IETF SCITT Architecture)** + COSE receipts for append-only transparency, paired with **PAC-2026** semantics for exact-target binding and single-use promotion permits.
* **Emerging Tooling Watchlist *(Non-Binding / Shadow-Mode)***:
  * **AEL (`ael.sh`) + KCL** — Typed, KCL-backed App World Graph and deterministic drift checks (`ael.lock`).
  * **`agent-trace` (`agent-strace`)** — Zero-LLM local session provenance and `cognitive-debt` tracking (strictly left of the Airlock).
  * **Apache Maka (Incubating)** — Optional OS-sandboxed Inner Loop runtime host (local traces never replace Middle Loop receipts).

---

## Repository Contents

```text
tryavarta/
├── README.md                                # Project overview & RFD entry point
├── docs/
│   └── enterprise_verification_engineering.html  # Interactive executive & technical RFD explainer
├── schemas/                                 # (Planned) UGT JSONL schema & Control Plane profile contracts
└── examples/                                # (Planned) Reference ADO / GitHub gate templates & adapters

