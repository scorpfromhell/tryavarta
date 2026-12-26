# Security Policy & Embargoed-Finding Rule (`SECURITY.md`)

Tryāvarta treats **this entire repository, Git history, pull requests, issues, discussions, CI logs, and `ugt/ledger.jsonl` as public surfaces**—including temporary branches and deleted commits.

## Protect Unpublished Findings (Priority Over Rule 3 / UGT Self-Trigger)

Inspired by the public disclosure boundary in [`davidfowl/wirelab`](https://github.com/davidfowl/wirelab/blob/main/AGENTS.md), **this rule takes priority over `agents.md` Rule 3.7 (Drift- & CI-Failure-to-UGT Self-Trigger)** whenever a finding could represent a previously undisclosed security vulnerability:

1. **Stop that line of investigation immediately.** Do not minimize the input, build a reproducer, open a test case, or write a silent fix—a regression test or silent patch can disclose the same vulnerability publicly.
2. **Keep it out of public Git and public ledgers.** Do *not* record suspected undisclosed vulnerabilities (or hints, affected third-party products, payloads, or stack traces) in `ugt/ledger.jsonl`, `transcripts/`, `adrs/`, commit messages, PR descriptions, issues, or CI artifacts.
3. **Use a private disclosure channel.** Report privately to the repository maintainer (via GitHub Private Vulnerability Reporting once enabled, or another approved private channel) stating only that a potential undisclosed security finding needs review. If no private channel is available, pause and wait for one.
4. **Public UGT logging applies only after disclosure or for non-sensitive governance gaps.** Routine schema drift, broken links, parser/router bugs on synthetic test inputs, and published external CVEs/advisories follow the standard `ugt/ledger.jsonl` → CAPA workflow.

## What Is In Scope for Public `ugt/ledger.jsonl`

- Tryāvarta repository governance/verifier bugs, doc drift, and CI failures (`internal_defect`).
- Already-published CVEs, RFC ambiguities, and public research patterns (`external_inspiration`, `security_vulnerability` once public).
- Synthetic red-team / mutation-testing / boundary-fuzzing findings against Tryāvarta's own repo tools (`red_team_experiment`).
