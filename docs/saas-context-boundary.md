# Why Tryāvarta Won't Build a "Company Brain" (External SaaS Context Boundary)

> **Status:** Position Note · `ADR-0023` / `REQ-046` · Open for Critique in [GitHub Discussions](https://github.com/scorpfromhell/tryavarta/discussions)

When teams compare **Tryāvarta** to commercial outer-loop platforms (such as [XHawk](https://xhawk.ai/score) and similar "AI workforce" suites), one question comes up repeatedly:

> *"Are you going to index Slack, Jira, Zendesk, Confluence, Notion, and Google Drive into a shared Company Brain?"*

**No — by design.** Building and operating 100+ SaaS connectors, permission-mirroring engines, hybrid vector/graph RAG indices, and multi-tenant SOC 2 storage turns a portable verification protocol into a heavyweight commercial SaaS product. More importantly, **mutable SaaS chatter conflicts with deterministic verification**—echoing the neurosymbolic world-model distinction noted by Lamb (2026, *AI Magazine*, `doi:10.1002/aaai.70127`): purely neural/latent world models (such as autoregressive planners or JEPA/`AdaJEPA`) remain opaque under small perturbations, whereas relational, typed, logic-based representations can be checked deterministically against formal rules *before* an action executes.

---

## Where External SaaS & "Company Brain" Tools Belong

Tryāvarta treats Slack, Jira, Zendesk, Drive, Notion, and any third-party Company Brain / MCP / RAG index as **untrusted upstream context left of the Neurosymbolic Airlock**:

```mermaid
flowchart LR
  SAAS["Mutable SaaS & Company Brain<br/>(Slack · Jira · Zendesk · Drive · MCP)"]
  INNER["Inner Loop<br/>(Drafting & Discovery)"]
  PIN["Versioned Artifact / Snapshot<br/>(REQ-* · ADR-* · SHA-256 Registry Digest)"]
  AIRLOCK{{"Neurosymbolic<br/>Airlock"}}
  G2["Middle Loop CI<br/>(Gate 2A + Gate 2B)"]

  SAAS -->|"Untrusted upstream signal"| INNER
  INNER -->|"Human approves & promotes"| PIN
  PIN --> AIRLOCK --> G2
```

### Three Boundary Rules

1. **Upstream signal != merge authority.** A Slack thread, Jira comment, or RAG retrieval may help an agent *draft* a requirement, ADR, or bug triage note in the Inner Loop. It can **never** directly approve a pull request or override a Gate 2A/2B check.
2. **Promote before gating (SHA-256 pinning).** Any decision, policy rule, data-classification record, or intent spec that gates a merge must first be promoted into a **versioned repository artifact** (`specs/`, `adrs/`, `agents.md`, `schemas/`) or a **deterministic, `SHA-256`-pinned registry snapshot** before Gate 2A reconciles against it.
3. **Preserve honest absence across non-Git SaaS.** For enterprise SaaS platforms whose metadata *is* the deployable artifact (Salesforce, SAP, Workday), Tryāvarta does not replace their admin consoles — it targets thin **metadata export diffs + sandbox parity receipts** bound to exact change-ticket digests (see Open Question #2 in [`rfd-summary.md`](rfd-summary.md)).
4. **Declare the external-state / recovery-route budget (`ADR-0029`).** Before changing a SaaS customization or cross-system integration, record whether reproducing or rolling it back requires **`0`** external bits (Git only), **`1+`** explicit platform state (tenant toggle, permission set, webhook registration, env var, vendor release flag), or **`∞`** tribal knowledge (stop and capture before automating).
5. **Pin business outcomes, not vendor internals.** Across SaaS upgrades, pin external contract labels and multi-step workflow sequences (create → retry → out-of-order webhook → rollback) — never vendor-internal DOM selectors, auto-generated record IDs, or fragile internal layouts. **Skip Lean 4** for SaaS UI/metadata administration.

---

## What Tryāvarta *Does* Instead

* **Plugs into your existing knowledge layer:** Use whatever wiki, RAG, MCP server, or Company Brain your org already owns for fast Inner Loop discovery.
* **Keeps verification model- and vendor-agnostic:** Switching LLMs or SaaS vendors never invalidates your specs, ADRs, schemas, UGT ledger, or Gate 2A/2B receipts.
* **Reconciles drift deterministically:** Gate 2A catches mismatches between repo-local declarations (`agents.md`, `world-graph/graph.json`) and pinned systems of record, recording missing sources explicitly via `honest_absence_flag: true`.

---

## Where We Want Practitioner Pushback

This boundary is intentionally open for critique (extending Open Question #2 in [`rfd-summary.md`](rfd-summary.md)):

* If your org runs **Salesforce, SAP, or Workday**, what is the lightest `SHA-256`-pinned snapshot format your admins would actually keep up to date?
* When a **Company Brain** indexes contradicting Slack vs. Confluence vs. ADR statements, which promotion workflow stops stale chat messages from poisoning Inner Loop specs?
* **Start a thread:** [Share your architecture constraint in GitHub Discussions](https://github.com/scorpfromhell/tryavarta/discussions/new?category=general&title=%5BSaaS%20Context%20Boundary%5D%3A%20Bridging%20mutable%20SaaS%20into%20deterministic%20gates).
