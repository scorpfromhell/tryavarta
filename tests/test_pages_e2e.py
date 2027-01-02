#!/usr/bin/env python3
"""Headless Chromium E2E tests for Tryavarta GitHub Pages static UIs."""

from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
import re
import socketserver
import sys
import threading
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

REPO_ROOT = Path(__file__).resolve().parent.parent


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        pass


def start_static_server() -> tuple[socketserver.ThreadingTCPServer, int]:
    handler = functools.partial(QuietHandler, directory=str(REPO_ROOT))
    server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, port


def resolve_chromium_executable() -> str | None:
    env_path = os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH")
    if env_path and Path(env_path).exists():
        return env_path
    chrome_path = Path("/usr/bin/google-chrome")
    if chrome_path.exists():
        return str(chrome_path)
    return None


def verify_manifest_sha(base_url: str, expected_sha: str) -> None:
    manifest_url = f"{base_url.rstrip('/')}/build-manifest.json"
    with urllib.request.urlopen(manifest_url, timeout=15) as resp:  # noqa: S310
        assert resp.status == 200, f"Unexpected HTTP {resp.status} fetching {manifest_url}"
        manifest = json.loads(resp.read().decode("utf-8"))
    actual_sha = str(manifest.get("commit_sha", ""))
    assert actual_sha == expected_sha, (
        f"Live build-manifest.json commit_sha mismatch: expected {expected_sha!r}, got {actual_sha!r}"
    )
    print(f"OK live build-manifest.json commit_sha matches {actual_sha}")


def assert_offline_runtime_assets(path: Path) -> None:
    source = path.read_text(encoding="utf-8")
    external_assets = re.findall(
        r"<(?:script|iframe|img|source|video|audio)\b[^>]*\bsrc\s*=\s*['\"]https?://"
        r"|<link\b(?=[^>]*\brel\s*=\s*['\"](?:stylesheet|preconnect|preload|font))"
        r"(?=[^>]*\bhref\s*=\s*['\"]https?://)[^>]*>",
        source,
        flags=re.IGNORECASE,
    )
    external_css = re.findall(r"@import\b[^;]*https?://|url\(\s*['\"]?https?://", source, flags=re.IGNORECASE)
    assert not external_assets and not external_css, (
        f"{path.name} references external runtime assets: {external_assets + external_css}"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Headless Chromium E2E tests for Tryavarta static UIs.")
    parser.add_argument("--base-url", default=None, help="Live GitHub Pages base URL (skips local static server).")
    parser.add_argument("--expected-sha", default=None, help="Expected commit_sha in <base-url>/build-manifest.json.")
    args = parser.parse_args(argv)

    server = None
    if args.base_url:
        base_url = args.base_url.rstrip("/")
        page_prefix = ""
        if args.expected_sha:
            verify_manifest_sha(base_url, args.expected_sha)
    else:
        server, port = start_static_server()
        base_url = f"http://127.0.0.1:{port}"
        page_prefix = "/docs"
    executable = resolve_chromium_executable()

    try:
        with sync_playwright() as p:
            launch_kwargs: dict[str, object] = {
                "headless": True,
                "args": ["--no-sandbox", "--disable-dev-shm-usage"],
            }
            if executable:
                launch_kwargs["executable_path"] = executable

            browser = p.chromium.launch(**launch_kwargs)
            context = browser.new_context(viewport={"width": 1280, "height": 900})
            page = context.new_page()

            page_errors: list[str] = []
            page.on("pageerror", lambda exc: page_errors.append(str(exc)))

            # 1. Verify RFD Explainer page
            explainer_url = f"{base_url}{page_prefix}/enterprise_verification_engineering.html"
            explainer_path = REPO_ROOT / "docs" / "enterprise_verification_engineering.html"
            radar_path = REPO_ROOT / "docs" / "radar.html"
            assert_offline_runtime_assets(explainer_path)
            assert_offline_runtime_assets(radar_path)
            page.goto(f"{explainer_url}?view=exec", wait_until="domcontentloaded")
            assert page.locator("html").get_attribute("data-view") == "exec", "Executive query mode was not applied"
            assert page.locator('.role-tab[data-view="exec"]').get_attribute("aria-selected") == "true"
            assert page.locator("#exec-tldr").is_visible() and not page.locator("#dev-story").is_visible()
            assert not page.locator("#raci").is_visible() and not page.locator("#control-plane").is_visible()
            assert not page.locator('#nav-links a[href="#raci"]').is_visible(), "Executive navigation exposed hidden RACI"
            executive_text = page.locator("body").inner_text()
            for jargon in ("JSONL", "COSE", "KCL", "KADP", "python3 conformance/run_conformance"):
                assert jargon.lower() not in executive_text.lower(), f"Executive view exposed technical jargon {jargon!r}"
            executive_cards = page.locator(".oq-card:not(.is-hidden)")
            assert executive_cards.count() > 0, "Executive Open Questions filter hid every matching question"
            for idx in range(executive_cards.count()):
                assert "exec" in (executive_cards.nth(idx).get_attribute("data-oq-audience") or "").split()

            page.locator('.role-tab[data-view="dev"]').click()
            assert page.locator("html").get_attribute("data-view") == "dev"
            assert page.url.endswith("?view=dev"), f"Developer selection did not sync URL: {page.url!r}"
            assert page.locator("#dev-story").is_visible() and not page.locator("#exec-tldr").is_visible()
            assert not page.locator("#raci").is_visible()
            developer_cards = page.locator(".oq-card:not(.is-hidden)")
            assert developer_cards.count() > 0, "Developer Open Questions filter hid every matching question"
            for idx in range(developer_cards.count()):
                assert "dev" in (developer_cards.nth(idx).get_attribute("data-oq-audience") or "").split()

            page.goto(f"{explainer_url}?view=full", wait_until="domcontentloaded")
            assert page.locator("html").get_attribute("data-view") == "full"
            assert page.locator('.role-tab[data-view="full"]').get_attribute("aria-selected") == "true"
            assert page.locator("#raci").is_visible() and page.locator("#control-plane").is_visible()
            assert page.locator("#dev-story").is_visible()
            assert page.locator("#governance details.reference-details").first.evaluate("(el) => el.open")
            assert not page.locator("#governance details.reference-details").nth(1).evaluate("(el) => el.open")
            assert not page.locator("#appendix-a details").first.evaluate("(el) => el.open")
            assert not page.locator("#appendix-b details").first.evaluate("(el) => el.open")
            all_questions = page.locator(".oq-card:not(.is-hidden)")
            assert all_questions.count() == 9, f"Full Reference view should show all questions, found {all_questions.count()}"
            broken_anchors = page.evaluate(
                "() => Array.from(document.querySelectorAll('a[href^=\"#\"]'))"
                ".map((link) => link.getAttribute('href').slice(1))"
                ".filter((id) => !document.getElementById(id))"
            )
            assert not broken_anchors, f"Explainer has broken internal anchors: {broken_anchors}"

            page.goto(f"{base_url}{page_prefix}/radar.html", wait_until="domcontentloaded")
            assert page.locator('a[href="./enterprise_verification_engineering.html"]').is_visible(), "Radar back-link missing"
            conjugacy_card = page.locator('[data-testid="harness-conjugacy"]')
            assert conjugacy_card.is_visible(), "Harness-conjugacy entry is missing under All"
            page.locator('[data-radar-filter="research"]').click()
            assert conjugacy_card.is_visible(), "Harness-conjugacy entry is missing under Research"
            for excluded_category in ("tooling", "standards"):
                page.locator(f'[data-radar-filter="{excluded_category}"]').click()
                assert not conjugacy_card.is_visible(), (
                    f"Harness-conjugacy entry should be hidden under {excluded_category}"
                )
            page.locator('[data-radar-filter="all"]').click()
            radar_text = page.locator("body").inner_text()
            for topic in (
                "polycog/cognition",
                "2612.15388",
                "NeSyOps",
                "RAIL Principles",
                "AWS ARc",
                "VeriGuard",
                "Verma et al.",
                "NIST AI RMF",
                "EU AI Act",
                "DO-178C",
                "SpaghettiCodeBench",
                "HumanLean",
                "Harness²",
                "NOCA",
                "Rainsberger",
                "RFC 9943",
                "RFC 9942",
                "PAC-2026",
                "NIST IR 8547",
                "crypto-transitions",
                "Ed25519",
                "ML-DSA",
                "December 31, 2027",
                "AEL",
                "agent-trace",
                "Apache Maka",
                "PDD Kit",
                "NeMo Guardrails",
                "Manish Kapur",
                "NBER Working Paper 35275",
                "dim",
                "earliest_catch_point",
                "harness-conjugacy",
                "Software Lisp Machine Isomorphism",
                "Complete M",
                "Synchronous product obstruction",
                "CANNOT_VERIFY",
                "RECOVERY.md",
                "WIDTH.md",
                "non-constructive numberings",
                "No Silver Bullet",
            ):
                assert topic.lower() in radar_text.lower(), f"Radar missing required topic {topic!r}"
            for category in ("research", "standards", "tooling"):
                page.locator(f'[data-radar-filter="{category}"]').click()
                visible_cards = page.locator(f'[data-radar-category="{category}"]:visible')
                assert visible_cards.count() > 0, f"Radar {category} filter returned no cards"
                assert page.locator(f'[data-radar-category]:visible:not([data-radar-category="{category}"])').count() == 0
            page.locator('[data-radar-filter="all"]').click()
            assert page.locator("[data-radar-category]:visible").count() == page.locator("[data-radar-category]").count()
            broken_radar_anchors = page.evaluate(
                "() => Array.from(document.querySelectorAll('a[href^=\"#\"]'))"
                ".map((link) => link.getAttribute('href').slice(1))"
                ".filter((id) => !document.getElementById(id))"
            )
            assert not broken_radar_anchors, f"Radar has broken internal anchors: {broken_radar_anchors}"
            assert not page_errors, f"Explainer/radar pageerrors: {page_errors}"

            page.goto(f"{explainer_url}?view=full", wait_until="domcontentloaded")
            page.wait_for_selector('a[href="dashboard.html"]')
            assert page.locator('a[href="dashboard.html"]').first.is_visible(), "Observatory link missing on explainer"
            assert page.locator('a.nav-cta[href="https://github.com/scorpfromhell/tryavarta/discussions"]').first.is_visible(), (
                "Top-nav Critique RFD link missing on explainer"
            )
            oq_links = page.locator("a.oq-discuss-link")
            assert oq_links.count() == 9, f"Expected 9 Open Question discussion links, found {oq_links.count()}"
            for idx in range(oq_links.count()):
                href = oq_links.nth(idx).get_attribute("href") or ""
                assert "github.com/scorpfromhell/tryavarta/discussions/new" in href, (
                    f"Unexpected Open Question link href: {href!r}"
                )

            cp_tabs = page.locator(".cp-tab-btn")
            for idx in range(min(cp_tabs.count(), 4)):
                if cp_tabs.nth(idx).is_visible():
                    cp_tabs.nth(idx).click()

            assert not page_errors, f"Explainer pageerrors: {page_errors}"

            # 2. Verify Observatory Dashboard + Generative UI Drawer
            page.goto(f"{base_url}{page_prefix}/dashboard.html", wait_until="domcontentloaded")
            assert page.locator('a[href="https://github.com/scorpfromhell/tryavarta/discussions"]').first.is_visible(), (
                "Critique RFD link missing on dashboard"
            )
            page.wait_for_function(
                "() => {"
                "  const el = document.querySelector('#kpi-ugt-total');"
                "  return el && el.textContent && el.textContent.trim() !== '-';"
                "}",
                timeout=15000,
            )

            kpi_text = page.locator("#kpi-ugt-total").inner_text().strip()
            assert kpi_text.isdigit() and int(kpi_text) > 0, f"Unexpected KPI total: {kpi_text!r}"
            dre_text = page.locator("#kpi-dre").inner_text().strip()
            avoided_text = page.locator("#kpi-avoided").inner_text().strip()
            assert dre_text.endswith("%") and avoided_text != "-", f"Unexpected ROI KPIs: DRE={dre_text!r}, avoided={avoided_text!r}"
            assert page.locator("#roi-tbody tr").count() > 0, "Expected populated Counterfactual PA ROI table rows"
            assert page.locator("#kellogg-logic-model").is_visible(), "Kellogg Logic Model card missing"
            klm_impact = page.locator("#klm-impact").inner_text().strip()
            manual_hrs = page.locator("#kpi-manual-hours").inner_text().strip()
            assert klm_impact and klm_impact != "Loading...", f"Unexpected Kellogg impact: {klm_impact!r}"
            assert manual_hrs != "-" and manual_hrs.endswith("h"), f"Unexpected manual hours: {manual_hrs!r}"
            comp_tax = page.locator("#kpi-comprehension-tax").inner_text().strip()
            assert comp_tax and comp_tax != "-", f"Unexpected comprehension tax KPI: {comp_tax!r}"
            assert page.locator("#wg-time-slider").count() == 1, "Evolution Replay time-slider (#wg-time-slider) missing"

            # Open Generative UI drawer
            page.locator("#btn-open-chat").click()
            page.wait_for_selector("#chat-drawer", state="visible", timeout=5000)

            chips = page.locator("#chat-drawer .chat-prompt")
            chip_count = chips.count()
            assert chip_count >= 4, f"Expected >= 4 chat chips, found {chip_count}"

            for idx in range(chip_count):
                chips.nth(idx).click()
                page.wait_for_timeout(150)

            drawer_text = page.locator("#drawer-messages").inner_text()
            unexpected_errors = [
                line for line in drawer_text.splitlines()
                if line.strip().startswith("Error:")
                and "DuckDB-WASM is still initializing or unavailable offline" not in line
            ]
            assert not unexpected_errors, f"Unexpected Error in drawer:\n{unexpected_errors}"

            # Verify UGT signal_source filter dropdown works (UGT-TRV-022 / REQ-022)
            sig_filter = page.locator("#ugt-signal-filter")
            assert sig_filter.count() == 1, "Signal source filter (#ugt-signal-filter) missing"
            sig_filter.select_option("external_inspiration")
            page.wait_for_timeout(100)
            assert page.locator("#ugt-tbody tr").count() >= 1, "Expected UGT-TRV-022 when filtering by external_inspiration"
            sig_filter.select_option("")
            page.wait_for_timeout(100)

            # Test custom NL prompts starting with Show / Select / Describe (UGT-TRV-012)
            chat_input = page.locator("#chat-input")
            assert chat_input.count() == 1 and chat_input.is_visible(), "Chat drawer input (#chat-input) missing or hidden"
            for nl_prompt in (
                "Show CAPA status for UGT-TRV-012",
                "Select the top gap from the ledger and explain why it happened",
                "Describe architecture",
            ):
                chat_input.fill(nl_prompt)
                chat_input.press("Enter")
                page.wait_for_timeout(150)
                drawer_text = page.locator("#drawer-messages").inner_text()
                unexpected_errors = [
                    line for line in drawer_text.splitlines()
                    if line.strip().startswith("Error:")
                    and "DuckDB-WASM is still initializing or unavailable offline" not in line
                ]
                assert not unexpected_errors, f"NL prompt {nl_prompt!r} triggered unexpected Error:\n{unexpected_errors}"

            # Close drawer if close button exists before switching tabs
            close_btn = page.locator("#btn-close-chat")
            if close_btn.count() > 0 and close_btn.is_visible():
                close_btn.click()

            # Switch through dashboard tabs
            tabs = page.locator("[data-tab]")
            for idx in range(tabs.count()):
                tab = tabs.nth(idx)
                if tab.is_visible():
                    tab.click()
                    page.wait_for_timeout(100)

            # Test SQL Console if DuckDB-WASM loaded; tolerate offline fallback cleanly
            sql_tab = page.locator('[data-tab="sql"]')
            if sql_tab.count() > 0 and sql_tab.is_visible():
                sql_tab.click()
                run_btn = page.locator("#btn-run-sql")
                if run_btn.count() > 0 and run_btn.is_visible():
                    run_btn.click()
                    page.wait_for_timeout(200)
                    sql_out = page.locator("#sql-output").inner_text()
                    sql_errors = [
                        line for line in sql_out.splitlines()
                        if line.strip().startswith("Error:")
                        and "DuckDB-WASM is still initializing or unavailable offline" not in line
                    ]
                    assert not sql_errors, f"SQL console error:\n{sql_errors}"

            assert not page_errors, f"Dashboard pageerrors: {page_errors}"

            # 3. Verify Intent-First Development RFD Explainer (REQ-034 / TC-034)
            page.goto(f"{base_url}{page_prefix}/intent_first_development.html", wait_until="domcontentloaded")
            assert page.locator('a[href="enterprise_verification_engineering.html"]').first.is_visible(), (
                "Back-link to RFD explainer missing on Intent-First Development RFD"
            )
            assert page.locator('a[href="dashboard.html"]').first.is_visible(), (
                "Observatory link missing on Intent-First Development RFD"
            )
            assert page.locator('a[href="https://github.com/scorpfromhell/SDD"]').first.is_visible(), (
                "scorpfromhell/SDD link missing on Intent-First Development RFD"
            )
            assert page.locator(
                'a[href="https://github.com/scorpfromhell/tryavarta/blob/main/experiments/clean-room-regen-plan.md"]'
            ).first.is_visible(), "clean-room-regen-plan.md link missing on Intent-First Development RFD"

            # Exercise interactive 3-layer SVG inspector
            page.locator('.layer-node[data-layer="layer-c"]').click()
            assert "regenerable" in page.locator("#insp-badge").inner_text().lower(), "Layer C inspector failed to update"
            page.locator('.layer-node[data-layer="capa"]').click()
            assert "capa" in page.locator("#insp-title").inner_text().lower(), "CAPA inspector failed to update"

            # Exercise drift/regeneration scenario simulator
            page.locator("#sc-missing-rule").click()
            assert "incomplete spec" in page.locator("#sim-desc").inner_text().lower(), "Missing-rule scenario failed to render"
            page.locator("#sc-dangling-rtm").click()
            assert page.locator("#sim-stage-strip .sim-stage").count() == 5, "Expected 5 simulator stage cards"
            ifd_text = page.locator("body").inner_text().lower()
            assert "caught that assumption before the agent built on it" in ifd_text, (
                "Intent-First RFD missing dim-factory pre-build assumption question (ADR-0026 / REQ-054)"
            )
            assert "earliest_catch_point" in ifd_text, (
                "Intent-First RFD missing earliest_catch_point reference (ADR-0026 / REQ-054)"
            )
            assert page.locator('[data-testid="brooks-no-silver-bullet"]').is_visible(), (
                "Intent-First RFD missing Brooks (1987) iterative-specification card"
            )

            # Exercise pass/fail outcome rollout toggle
            page.locator("#toggle-fail").click()
            assert "deferred honestly" in page.locator("#outcome-panel").inner_text().lower(), "Fail outcome toggle failed"
            page.locator("#toggle-pass").click()
            assert "clean_room_ready" in page.locator("#outcome-panel").inner_text(), "Pass outcome toggle failed"

            # Exercise copy prompt control
            page.locator("#btn-copy-kickoff").click()
            page.wait_for_timeout(150)
            copy_label = page.locator("#btn-copy-kickoff").inner_text().strip()
            assert copy_label in {"Copied!", "Copy Prompt", "Copy failed"}, f"Unexpected copy button label: {copy_label!r}"

            assert not page_errors, f"Intent-First Development RFD pageerrors: {page_errors}"

            # 4. Verify Verification Readiness Self-Assessment (ADR-0023 / REQ-043 / TC-043)
            page.goto(f"{base_url}{page_prefix}/assessment.html", wait_until="domcontentloaded")
            assert page.locator("#axes-container .axis-card").count() == 6, "Expected 6 assessment axes"
            assert page.locator("#radar-svg polygon").count() >= 4, "Expected radar chart grid + data polygons"
            assert page.locator('input[type="email"]').count() == 0, "Assessment page must not include an email gate"
            page.locator('.opt-btn[data-axis="independence"][data-score="2"]').click()
            page.locator('.opt-btn[data-axis="context"][data-score="3"]').click()
            page.locator('.opt-btn[data-axis="testing"][data-score="2"]').click()
            score_text = page.locator("#total-score").inner_text().strip()
            assert score_text.startswith("7"), f"Expected updated score 7 / 18, got {score_text!r}"
            discuss_href = page.locator("#discuss-link").get_attribute("href") or ""
            assert "github.com/scorpfromhell/tryavarta/discussions/new" in discuss_href and "7%2F18" in discuss_href, (
                f"Expected pre-filled Discussions URL with score, got {discuss_href!r}"
            )
            page.locator("#toggle-evidence").uncheck()
            assert "hide-evidence" in (page.locator("#axes-container").get_attribute("class") or ""), (
                "Evidence toggle failed to hide evidence hints"
            )
            page.locator("#reset-btn").click()
            assert page.locator("#total-score").inner_text().strip().startswith("0"), "Reset failed to restore score 0"
            assert not page_errors, f"Assessment pageerrors: {page_errors}"

            # 5. Verify Sūtrapāta Zero-Dependency Bootstrap Wizard (REQ-062 / TC-062)
            setup_path = REPO_ROOT / "docs" / "setup.html"
            assert_offline_runtime_assets(setup_path)
            setup_url = f"{base_url}{page_prefix}/setup.html"
            page.goto(f"{setup_url}?from=assessment&weakest=testing&score=7&tier=Foundation", wait_until="domcontentloaded")
            assert page.locator("#handoff-banner").is_visible(), "Sūtrapāta handoff banner missing from assessment link"
            assert "7/18" in page.locator("#handoff-banner").inner_text(), "Handoff banner missing score"
            assert page.locator("#stepper .step-btn").count() == 6, "Expected 6 wizard steps in Sūtrapāta"
            assert page.locator('input[type="email"]').count() == 0, "Sūtrapāta must not include an email gate"

            # SaaS preset hides formal proof selector and shows right-sizing skip
            page.locator('[data-preset="saas"]').click()
            assert "lean 4" in page.locator("#skip-list").inner_text().lower(), "SaaS skip list should explain skipping Lean 4"
            page.locator('[data-step-btn="4"]').click()
            assert page.locator("#formal-field").is_hidden(), "SaaS preset should hide formal verification selector"

            # C1-C2 control_plane preset reveals formal verification selector on Step 5
            page.locator('[data-step-btn="0"]').click()
            page.locator('[data-preset="control_plane"]').click()
            page.locator('[data-step-btn="4"]').click()
            assert page.locator("#formal-field").is_visible(), "Control plane preset should reveal formal verification selector"

            # AI Interview mode toggle
            page.locator("#mode-interview-btn").click()
            assert page.locator("#interview-view").is_visible(), "AI Interview mode failed to open"
            assert "Sūtradhāra" in page.locator("#interview-prompt-out").inner_text(), "Interview prompt missing Sūtradhāra role"
            page.locator("#mode-wizard-btn").click()

            # Step 6 output tabs + Azure/GitLab CI starter check + secret guard
            page.locator('[data-step-btn="1"]').click()
            page.locator('#f-ci-platform').select_option("azure_pipelines")
            page.locator('[data-step-btn="5"]').click()
            page.locator('[data-out-tab="config"]').click()
            cfg_json = json.loads(page.locator("#out-config").inner_text())
            assert cfg_json["environment"]["ci_platform"] == "azure_pipelines"
            assert cfg_json["verification"]["honest_absence_required"] is True
            page.locator('[data-out-tab="files"]').click()
            assert page.locator('[data-file="azure-pipelines.yml"]').is_visible(), "Azure Pipelines starter file missing"
            assert page.locator('[data-file="REVIEW.md"]').is_visible(), "REVIEW.md starter file missing"

            # Inline secret guard blocks token-like strings (assembled dynamically)
            fake_tok = "gh" + "p_" + ("A" * 24)
            page.locator('[data-step-btn="0"]').click()
            assert page.locator("#ext-list-field").is_hidden(), "control_plane extBudget=0 should hide #ext-list-field"
            page.locator("#f-ext-budget").select_option("1+")
            page.locator("#f-ext-list").fill(fake_tok)
            assert page.locator("#secret-banner").is_visible(), "Secret guard failed to flag token pattern"
            page.locator("#f-ext-list").fill("")
            assert page.locator("#secret-banner").is_hidden(), "Secret guard did not clear after removing token"
            assert not page_errors, f"Sūtrapāta pageerrors: {page_errors}"

            browser.close()
    finally:
        if server is not None:
            server.shutdown()
            server.server_close()

    mode = f"live ({base_url})" if args.base_url else "local static server"
    print(f"E2E Pages verification passed [{mode}] (explainer + dashboard + drawer + Intent-First RFD + assessment + Sūtrapāta).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
