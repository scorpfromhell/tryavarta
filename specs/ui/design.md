# UI Design Specification (`design.md`) — Tryāvarta

**Design System Basis:** Google Material Design 3 (M3) token principles adapted for high-clarity engineering telemetry (dark observatory surface + crisp light editorial RFD surface) and WCAG 2.1 AA contrast.

---

## 1. Color & Surface Tokens

### Observatory (`docs/dashboard.html`) — Dark Telemetry Surface
| Token | Value | Role |
|---|---|---|
| `--bg` | `#0b1020` | Primary canvas background |
| `--surface` | `#121931` | Elevated card & panel surface |
| `--surface-2` | `#182240` | Nested table header / input surface |
| `--border` | `#253256` | 1px structural hairlines |
| `--text` | `#e2e8f0` | Primary body & metric numerals (>= 12:1 contrast on `--surface`) |
| `--muted` | `#94a3b8` | Secondary labels & metadata (>= 5.4:1 contrast on `--surface`) |
| `--accent` | `#38bdf8` | Primary interactive focus, active tab, links |
| `--emerald` | `#10b981` | Verified / Promoted / ROI positive delta |
| `--amber` | `#f59e0b` | Shadow trial / pending VoE |
| `--rose` | `#f43f5e` | Production escape / policy failure |

### RFD Explainer (`docs/enterprise_verification_engineering.html`) — Editorial Light Surface
- High-contrast slate typography (`#0f172a` on `#f8fafc`/`#ffffff`), indigo/teal/amber loop accents matching Three-Loop semantics (`Inner = Indigo`, `Middle = Teal`, `Outer = Amber`).

## 2. Typography & Scale

- **UI Sans:** `Inter`, system `-apple-system`, `Segoe UI`, sans-serif (`14px` base, `1.5` line-height).
- **Tabular Telemetry & Code:** `JetBrains Mono` / `ui-monospace` with `font-variant-numeric: tabular-nums` on all KPIs, SHA digests, and SQL outputs.
- **Scale:** `22px` KPI numerals (`700`), `15px` section headers (`600`), `13px` table & control text, `11px` uppercase tracked labels (`0.06em`).

## 3. Component & Interaction Contracts

0. **RFD Role Selector & Research Radar:** The explainer provides keyboard-operable `Executive Brief`, `Developer Start`, and `Full Reference Spec` tabs with `aria-selected`, a sticky compact status indicator, and `?view=exec|dev|full` URL synchronization. When no valid query parameter is present, a valid saved preference may be used before defaulting to `dev`. CSS visibility filtering applies consistently to page sections and their navigation links. Dense reference material uses native `<details>` disclosures; the sibling research radar has no external runtime dependencies and labels emerging tools as non-binding, shadow-mode-only references.
1. **KPI & ROI Cards:** Always display `(a) headline metric`, `(b) explicit numerator/denominator or formula note`, and `(c) clear distinction between Observed vs. Estimated Counterfactual`.
2. **Charts (Chart.js):** Responsive containers (`maintainAspectRatio: false`), legend at bottom, zero overlapping axis labels, fallback-safe if CDN is unreachable offline.
3. **Generative UI Drawer (AG-UI / A2UI):** Slide-over right drawer (`min(460px, 100vw)`), keyboard-accessible (`Enter` submits, `Esc`/button closes), deterministic `isDirectSqlPrompt()` routing before DuckDB-WASM execution, and structured A2UI cards instead of raw JSON walls.
4. **Responsive Breakpoints:** Desktop (`>= 1024px` multi-column grid), Tablet (`768px–1023px` 2-col), Mobile (`< 768px` single-column stack, horizontally scrollable tables, full-width drawer — verified on Chrome Android).
5. **Architecture Diagram Human-Trigger Lane & Familiar Specs Anchor:** Loop/Airlock/Hybrid diagrams (`README.md` Mermaid flowchart, `enterprise_verification_engineering.html` Model 2 & Airlock SVGs, `intent_first_development.html` 3-layer SVG) include a compact indigo dashed element (`#eef2ff` fill, `#4f46e5` stroke) showing explicit human triggers (`Intent & Prompt`, `Calibrated HITL Gate`, `Audit / Release` or `Shadow → Blocking`) without crossing arrows or implying manual bottlenecks on inner-loop retries (`HOTL`), and surface familiar SDLC spec artifacts (`SRS`, `HLD/LLD`, `ADRs`, `Schemas`, `TP/RTM`) so newcomers can map new concepts immediately.
