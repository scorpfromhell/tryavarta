# ADR-0009: Client-Side DuckDB-WASM Observatory & AG-UI / A2UI / WebMCP Chat Drawer

- **Status:** Accepted
- **Date:** 2026-12-22
- **Session(s):** `TRN-2026-12-22-001`
- **Related UGT(s):** `UGT-TRV-004`
- **Related Commit(s):** `e4c30e161c2f72ee60eeb4a1d5a2644571b9bd06074ac18eca5ad3cc92aa60fe`

## Context

Tryāvarta stores its institutional memory (`ugt/ledger.jsonl`, `adrs/index.jsonl`, `transcripts/index.jsonl`, `world-graph/rtm.jsonl`, `world-graph/graph.json`) as append-friendly JSONL/JSON files verified in CI. Users browsing the GitHub Pages site need a way to query, filter, sort, chart, and explore the App World Graph—plus ask natural-language questions—without standing up a backend server or database.

## Decision

1. Add a static client-side Observatory dashboard at [`docs/dashboard.html`](../docs/dashboard.html) staged into GitHub Pages (`_site/dashboard.html`) alongside the `.jsonl`/`.json` data directories via [`.github/workflows/pages.yml`](../.github/workflows/pages.yml).
2. Use **DuckDB-WASM** (single-threaded WebWorker mode, avoiding `SharedArrayBuffer` / `COOP`/`COEP` header requirements on GitHub Pages) to query `.jsonl` and `.json` files natively via `read_ndjson_auto()`, with an automatic JS fallback when offline.
3. Render analytics via Chart.js, sortable/filterable tables (UGT, ADRs, RTM, Transcripts), and interactive App World Graph exploration via Cytoscape.js.
4. Implement a Generative UI chat drawer combining:
   - **WebMCP** (`document.modelContext` / `navigator.modelContext`) progressive enhancement registering 5 read-only JSON-Schema tools (`get_repo_summary`, `filter_ugt_ledger`, `inspect_entity`, `filter_world_graph`, `query_sql_readonly`).
   - **AG-UI** event-stream lifecycle (`RUN_STARTED`, `TOOL_CALL_*`, `TEXT_MESSAGE_*`, `CUSTOM` A2UI surface, `RUN_FINISHED`).
   - **A2UI** declarative surface rendering restricted strictly to allowlisted local DOM components (no `eval()` or unescaped LLM HTML).
   - **Browser LLM Provider Chain:** Instant Local Deterministic Planner (0 MB), Chrome Built-in AI (`LanguageModel`), WebLLM (WebGPU), and optional local Ollama / OpenAI-compatible BYOK.

## Consequences

- The entire RFD governance state is queryable and visually explorable on GitHub Pages with zero server infrastructure.
- Treating browser LLMs as untrusted claimants constrained to read-only DuckDB/WebMCP tools and allowlisted A2UI components preserves Tryāvarta's Neurosymbolic Airlock in the UI.
