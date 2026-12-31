# Implementation Spec: Refactoring the Tryāvarta Explainer to Structure 4 (Role-Gated Web UX + Separate Radar Page)

> **Target Agents:** Antigravity, GitHub Copilot, Claude Code, Codex
> **Target Repo:** `scorpfromhell/tryavarta` (v0.0.7+)
> **Primary Files to Modify / Create:**
> - `docs/enterprise_verification_engineering.html` (and/or `docs/index.html` if Pages serves `index.html`)
> - `docs/radar.html` *(new standalone zero-dependency page)*
> - `docs/rfd-summary.md` & `README.md` *(link updates only)*

---

## 1. Objective (Why This Refactor Is Needed)

First-time readers (both developers and CIO/CISO stakeholders) currently stall halfway through the single scrolling explainer because:
1. Five audiences collide in one linear page (developers hit RACI/compliance walls; executives hit JSONL/COSE/KADP/SpaghettiCodeBench jargon).
2. The simple core idea is buried beneath full mature-state enterprise controls.
3. Section 3 packs 7 dense subsections (`3A–3G`) into one uninterrupted block, causing solo-reading fatigue.
4. Academic papers and emerging watchlist tools (`polycog/cognition`, `SpaghettiCodeBench`, `HumanLean`, `Harness²`, `AEL+KCL`, `agent-trace`, `Apache Maka`, `PDD Kit`) overload first-time readers who only want to understand the core model.

**Structure 4** keeps **one primary URL** (`scorpfromhell.github.io/tryavarta/`) while dynamically tailoring the view via a pinned **3-Button Role Selector** (`?view=exec|dev|full`) and offloading the Research Benchmarks & Emerging Tooling Radar onto a linked `docs/radar.html` page.

---

## 2. Hard Architectural Constraints (Do Not Break)

- **Zero External Dependencies:** No external CDNs, fonts, JS frameworks, or CSS libraries. Both `enterprise_verification_engineering.html` and `radar.html` MUST render cleanly offline.
- **Public-Safe & Vendor-Agnostic:** Keep zero internal org citations; use industry category examples (e.g., Microsoft Entra ID, Okta, Google Cloud IAP, Azure DevOps, GitHub Actions, ServiceNow).
- **Preserve All v0.0.7 Content:** Do **not** delete any v0.0.7 technical depth (`CAPA`, `SpaghettiCodeBench`, `polycog/cognition`, `PDD Kit`, `AEL+KCL`, `agent-trace`, `Apache Maka`, `RFC 9943 SCITT`, `PAC-2026`). Re-home research/watchlist items to `docs/radar.html` and gate full reference sections behind `Full Reference Spec`.
- **Keep Existing CI Passing:** Ensure `python3 scripts/verify_repo.py` (or `.github/workflows/verify.yml`) and `python3 conformance/run_conformance.py --repo .` pass with zero errors after all edits.

---

## 3. Exact UX & DOM Specification

### A. Pinned Role Selector Bar (`#role-bar`)
Add a sticky top bar directly below the hero header (or integrated into the sticky nav) with three accessible tab buttons (`role="tablist"`, `aria-selected`):

| Button Label | URL Query Param | Reading Time Badge | Target Audience |
| :--- | :--- | :---: | :--- |
| **Executive Brief** | `?view=exec` | `~3 min` | CIO, CISO, VP Eng, Risk Leadership |
| **Developer Start** *(Default if no param, or remember via `localStorage`)* | `?view=dev` | `~5 min` | Software Engineers, Tech Leads, Staff Eng |
| **Full Reference Spec** | `?view=full` | `~15 min` | Principal Architects, AppSec, Platform Eng, Audit |

**Behavior:**
- Clicking any mode updates `document.documentElement.dataset.view = mode`, syncs the URL query parameter via `history.replaceState(null, "", "?view=" + mode)` (so users can share deep links like `.../?view=exec` directly with a CIO/CISO!), updates `aria-selected`, and updates a compact "You are viewing X · Switch to Full Spec anytime" indicator.
- Every major section and subsection carries a `data-views` space-separated attribute (e.g., `data-views="exec dev full"` or `data-views="full"`). Pure CSS rules hide non-matching elements cleanly without layout jumps:
  ```css
  html[data-view="exec"] [data-views]:not([data-views~="exec"]),
  html[data-view="dev"]  [data-views]:not([data-views~="dev"]),
  html[data-view="full"] [data-views]:not([data-views~="full"]) {
    display: none !important;
  }
  ```
- Also filter the Table of Contents / Top Navigation links with the same `data-views` attributes so hidden sections never appear as dead links in the nav!

---

### B. New High-Comprehension Modules to Add (Lightweight, Story-First)

Add two concise, scannable blocks right after the Hero (so readers earn intuition *before* seeing heavy schemas):

1. **`#exec-tldr` (`data-views="exec"`):**
   - **One-Sentence Invariant Callout:** *"Never let the AI that writes the code grade its own homework or sign its own release ticket."*
   - **4-Card Plain-English Executive Summary:** Zero Rip-and-Replace (Entra ID / Okta / IAP, ADO / GitHub, ServiceNow), Signing Keys Outside the Agent, Auto-Expiring Waivers, 30-60-90 Day Shadow-Mode Pilot.
   - **Direct Download / Deep-Dive Link:** Link to `decks/tryavarta_deck_a_executive_briefing.pptx` (or `docs/rfd-summary.md`).

2. **`#dev-story` (`data-views="dev"`):**
   - **"Anatomy of One Bad PR" (4-Step Horizontal Card Strip):** Minute 0 (Ticket + missing federated DB view DDL) → Minute 1 (Agent guesses non-null & mocks test) → Minute 2 (Isolated CI Gate 2A/2B catches null failure deterministically) → Next Week (1-line `ugt.jsonl` → 10-line DDL pre-flight script kills the entire bug class).
   - **"The 4-Rung Adoption Ladder" (Staircase / 4 Cards):** Rung 1 (30 mins: deterministic CI receipt) → Rung 2 (Week 1: `agents.md` + `ugt.jsonl`) → Rung 3 (Month 1: Blind Gate 2B & drift) → Rung 4 (Org Scale: SCITT signing & HOTL).
   - **5-Minute Quickstart Box:** Exact copyable `python3 conformance/run_conformance.py --repo .` command.

---

### C. Section-by-Section Visibility Matrix (`data-views`)

| Section / Block | `exec` | `dev` | `full` | Notes |
| :--- | :---: | :---: | :---: | :--- |
| Hero Banner + Role Selector Bar | ✅ | ✅ | ✅ | Keep only `RFD · v0.0.7 · Open for Discussion` and `Greenfield + Legacy Brownfield Validated` pills. |
| `#exec-tldr` (Plain-English Risk + 90-Day Pilot) | ✅ | ❌ | ❌ | Strict zero code/protocol jargon. |
| `#dev-story` (Anatomy of One PR + 4-Rung Ladder) | ❌ | ✅ | ✅ | Story-first hook for engineers. |
| 4-Pillar + Platform Foundation SVG | ✅ | ✅ | ✅ | Universal visual anchor. |
| Section 1: Common-Point UGT Hub SVG | ✅ | ✅ | ✅ | Default to Common-Point UGT Hub; hide interactive node-inspector complexity or keep collapsed by default in `exec`. |
| Section 2: Shared UGT — Origin Story & 1-Line JSONL | ❌ | ✅ | ✅ | In `exec`, show only a 3-bullet plain-English UGT card; hide JSONL/CAPA schema details. |
| Section 3: Neurosymbolic Airlock SVG | ✅ | ✅ | ✅ | Core trust-boundary visual. |
| Section 3A–3F (Bimodal, Stack Adapters, HITL/HOTL, Anti-Defensive, 4-Mode Evolution) | ❌ | ❌ | ✅ | Wrap each subsection inside `<details>` accordions (first one open, rest collapsed) in `full` mode to eliminate the "textbook wall" effect. |
| Section 3G (Anti-Integrated-Test Bloat) | ❌ | ✅ | ✅ | Developers care deeply about keeping CI fast. |
| Section 4: RACI Matrix | ❌ | ❌ | ✅ | Heavy enterprise governance — full spec only. |
| Section 5: Interactive Control Plane (`P0–P4` JSON/YAML/KCL) | ❌ | ❌ | ✅ | Full spec only (Exec gets a static 5-row plain-English summary table in `#exec-tldr`). |
| Section 6: Open Questions | ✅ *(Exec-filtered)* | ✅ *(Dev-filtered)* | ✅ *(All)* | Auto-activate matching audience filter pill when switching roles! |
| Appendix A (CIO/CISO Reference) | ✅ *(Collapsed `<details>`)* | ❌ | ✅ *(Collapsed `<details>`)* | Never expanded by default to keep page height compact. |
| Appendix B (Standards, Triple-Loop SVG) | ❌ | ❌ | ✅ *(Collapsed `<details>`)* | Keep B1 (Triple-Loop SVG) + B3 (RFC 9943 SCITT / PAC-2026) inside collapsed `<details>`. |
| **Research Benchmarks & Tooling Watchlist** | 🔗 Link | 🔗 Link | 🔗 Link | **Extract to `docs/radar.html`** and replace inline wall with a crisp banner card linking to `./radar.html`. |

---

### D. New Standalone Page: `docs/radar.html`

Extract the dense academic research precedents and non-binding emerging tooling radar into a clean, zero-dependency sibling page (`docs/radar.html`) sharing the exact CSS variables and header styling, with a prominent **"← Back to Tryāvarta RFD Explainer"** link.

**Required Sections in `docs/radar.html` (synced to v0.0.7):**
1. **Research Foundations & Empirical Benchmarks:**
   - **`polycog/cognition` (`arXiv:2612.15388`):** KADP (`⟨S, ε, τ, O, ρ⟩`), strongly-typed `WorldGraph`, constrained LLM transducers, and `SearchPlanner` grounding Tryāvarta's Neurosymbolic Airlock and policy-over-model adjudication.
   - **SpaghettiCodeBench (`arXiv:2612.25624`):** 30/30 build-pass drop to 50.3%–74.7% Future Pass@20, 82.1% contract violations, 99% input comprehension token tax → motivates Gate 2B Structural Burden (`L, D, E, C`).
   - **HumanLean (ETH SRI 2026):** Structured JSON contract + faithfulness review (~90% verbosity reduction) for tractable HITL review.
   - **Harness² (`google-research/harness2`):** Recursive harnessing validating Outer Loop compounding.
   - **NOCA Five Controls (NVIDIA AI Security):** External runtime controls outside the model.
   - **Additive vs. Combinatorial Testing (J.B. Rainsberger):** Precedent for Section 3G Anti-Integrated-Test Bloat.
2. **Target Standards Track (Cross-Reference to B3):**
   - IETF RFC 9943 (SCITT) + RFC 9942 (`COSE_Sign1`) + active SCITT agent drafts + PAC-2026 (SF-4) + NIST Cryptographic Algorithm Transitions (Dec 30, 2026; supersedes `NIST IR 8547` PQC).
3. **Emerging Tooling Watchlist *(Non-Binding · Shadow-Mode Only)*:**
   - **AEL (`ael.sh`) + KCL (CNCF)** — Shadow-Mode pilot for typed World Graph.
   - **`agent-trace` (`agent-strace`)** — Zero-LLM local session provenance & `cognitive-debt` *(Strict Airlock Rule: left of Airlock only)*.
   - **Apache Maka (Incubating)** — Optional OS-sandboxed Inner Loop runtime *(Strict Airlock Rule: local SQLite logs never replace Middle Loop receipts)*.
   - **PDD Kit (`githubnext/pdd-kit`)** — Validated C# shadow-mode pilot (`trust-gate.mjs`, `mutate --kind spec`, deterministic CI only in Gate 2B).

---

## 4. Step-by-Step Workflow for Antigravity / GitHub Copilot

1. **Read Repo Context First:** Inspect `agents.md`, `docs/enterprise_verification_engineering.html`, `docs/rfd-summary.md`, and `scripts/verify_repo.py` so any repo-local invariants or HTML lint checks are known upfront.
2. **Create `docs/radar.html`:** Move the Research Precedents (including `polycog/cognition` v0.0.7, `SpaghettiCodeBench`, `HumanLean`, `Harness²`, `NOCA`, Rainsberger) and Emerging Tooling Watchlist (`AEL+KCL`, `agent-trace`, `Apache Maka`, `PDD Kit`) into `docs/radar.html` with clean filtering (`All | Research | Standards | Tooling`).
3. **Upgrade `docs/enterprise_verification_engineering.html`:**
   - Add the sticky `#role-bar` (`?view=exec|dev|full`) + URL sync + `localStorage` fallback.
   - Add `#exec-tldr` and `#dev-story` (Anatomy of One PR + 4-Rung Adoption Ladder).
   - Tag all existing sections, nav links, and open-question filters with `data-views`.
   - Wrap Section 3 subsections (`3A–3F`) and Appendices A/B in clean `<details>` accordions.
   - Replace the inline Research/Tooling walls with a concise card linking to `./radar.html`.
4. **Update Links in `README.md` and `docs/rfd-summary.md`:** Add direct deep-links for each audience:
   - Executive View: `https://scorpfromhell.github.io/tryavarta/?view=exec`
   - Developer View: `https://scorpfromhell.github.io/tryavarta/?view=dev`
   - Full Reference Spec: `https://scorpfromhell.github.io/tryavarta/?view=full`
   - Research & Tooling Radar: `https://scorpfromhell.github.io/tryavarta/radar.html`
5. **Run Deterministic Verification Before Finishing:**
   - Verify zero broken internal anchors or missing `radar.html` links.
   - Verify zero external CDN/script/font URLs in both HTML files.
   - Run the repo's CI verification script (`verify_repo.py`) and conformance runner (`conformance/run_conformance.py`).

---

## 5. Acceptance Criteria Checklist (Paste Into PR Description)

- [ ] Loading `?view=exec` renders a crisp **~3-minute executive page** with zero JSONL/COSE/KCL/KADP/CLI jargon visible.
- [ ] Loading `?view=dev` opens with **"Anatomy of One Bad PR"** and the **4-Rung Adoption Ladder**, hiding RACI and full Control Plane JSON.
- [ ] Loading `?view=full` exposes the complete v0.0.7 specification with collapsible `<details>` accordions for Section 3 subsections and Appendices A/B.
- [ ] Top navigation links dynamically hide/show to match the active role view (no dead links).
- [ ] `docs/radar.html` loads cleanly standalone offline and preserves all v0.0.7 research (`polycog/cognition`, `SpaghettiCodeBench`, `HumanLean`, `Harness²`, `NOCA`) and watchlist tools (`AEL+KCL`, `agent-trace`, `Apache Maka`, `PDD Kit`) with Airlock rules intact.
- [ ] Both HTML files have zero external runtime dependencies and pass all repo verification & conformance scripts.

---

## 6. Copy-Paste Prompt for Antigravity or GitHub Copilot

```text
Implement Structure 4 from docs/STRUCTURE4_COPILOT_SPEC.md across this repository (v0.0.7).

1. First read agents.md, docs/STRUCTURE4_COPILOT_SPEC.md, docs/enterprise_verification_engineering.html, and scripts/verify_repo.py.
2. Create docs/radar.html (zero external dependencies) containing the v0.0.7 Research Foundations (including polycog/cognition arXiv:2612.15388, SpaghettiCodeBench, HumanLean, Harness², NOCA, Rainsberger), Standards Cross-Reference, and Emerging Tooling Watchlist (AEL+KCL, agent-trace, Apache Maka, PDD Kit) with strict Airlock callouts.
3. Refactor docs/enterprise_verification_engineering.html to add the sticky 3-mode Role Selector (?view=exec | ?view=dev | ?view=full) with URL query sync, add #exec-tldr and #dev-story (Anatomy of One Bad PR + 4-Rung Adoption Ladder), apply data-views filtering to sections and nav links, wrap dense Section 3 subsections and Appendices in <details> accordions, and link out to ./radar.html.
4. Add the 4 direct view links (?view=exec, ?view=dev, ?view=full, radar.html) to README.md and docs/rfd-summary.md.
5. Run scripts/verify_repo.py and conformance/run_conformance.py --repo . and report the actual command output before finishing.
```
