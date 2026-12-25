# PDD Kit C# Shadow-Mode Pilot (`pulse-csharp` / `palcs` + F\*)

> **Status:** Shadow-Mode Pilot (`UGT-TRV-025`, non-blocking workflow [`.github/workflows/pdd-kit-shadow.yml`](../../.github/workflows/pdd-kit-shadow.yml))  
> **Scope:** Incremental brownfield C# seam verification mirroring [`specs/formal/TryavartaPolicy.lean`](../../specs/formal/TryavartaPolicy.lean) without touching `main` ruleset `30502224`.

---

## What This Demonstrates

- **Incremental brownfield verification (`[assembly: TranslateAnnotatedOnly]`):** [`PromotionPolicy.cs`](PromotionPolicy.cs) verifies four critical policy seams (`CanPromote`, `EvalGate`, `IsWaiverAllowed`, `IsDefectSignal`) in place while leaving an unannotated legacy helper (`FormatLegacyAuditLine`) untouched beside them — confirmed by `trust-gate.mjs` printing `EXEMPT ... unannotated, outside [assembly: TranslateAnnotatedOnly]'s scope (R20.1, R22.3)`.
- **Release-build equivalence & IL erasure:** `Tryavarta.PolicyPilot.csproj` never defines `PAL`, so `[Conditional("PAL")]` ghost assertions (`Pal.Assert`) erase completely from `bin/Release/net10.0/Tryavarta.PolicyPilot.dll`.
- **SPOTs + Refuted False Twins:** [`PromotionPolicySpots.cs`](PromotionPolicySpots.cs) checks 9 concrete proof-oriented tests directly against the contracts (plus 2 `#if PDD_REFUTE_*` false twins).

## Pinned Dependencies & Attribution

| Component | Version / Commit | Source |
| :--- | :--- | :--- |
| `pdd-kit` (`--minimal`) | `0.0.18` (Sigstore-verified via `gh attestation verify`) | `https://github.com/githubnext/pdd-kit` |
| `pal-csharp` | `b569258c78f65366a5591f75f82b558d6f3f52db` | `https://github.com/FStarLang/pal-csharp` (Apache-2.0) |
| `pal-csharp-pulse` | `4b608feb6801cba3412ef6ff0fe33178c9a47b88` | `https://github.com/FStarLang/pal-csharp` (Apache-2.0) |
| `fstar` (+ `z3 5.3.0`) | `nightly-2026-12-10` (`c095e34473bef93c632c80b6db7111b3075626c8`) | `https://github.com/FStarLang/FStar` |
| `Pal.Annotations.dll` SHA-256 | `fcab435013da9a44e3d7728d451ecc8266d8a0ea4dd7d0eaef45bff420d008f3` | Installed by `pdd-kit tool pulse-csharp install` |

*(No `Pal.Annotations` binaries or stubs are vendored into this repository; both `palcs` and `Tryavarta.PolicyPilot.csproj` load the pinned commit's `Pal.Annotations.dll`.)*

## Measured Local Results (Ubuntu 24.04 / `glibc 2.39` / Node `v22.23.5` / .NET `10.0.115`)

| Check | Result |
| :--- | :--- |
| `pdd-kit --minimal --version 0.0.18` install | Verified Sigstore bundle via `gh attestation verify`; ~15s |
| `pdd-kit tool pulse-csharp install` (cold) | **`19.8s`** (`dotnet-sdk 10.0.405` + `pal-csharp` + `fstar` + `z3 5.3.0`) |
| `pdd-kit tool pulse-csharp ready` | Pass (`Func_Smoke_Inc`, 0 errors) |
| `pdd-kit tool pulse-csharp report` | Pass (all `PromotionPolicy` + SPOT modules verified, ~10.4s unmutated) |
| `node .github/pdd-kit/trust-gate.mjs pulse-csharp` | **`trust account: justified`** (`FormatLegacyAuditLine` reported `EXEMPT`) |
| `pdd-kit tool pulse-csharp il` | Pass (`DefineConstants = TRACE;RELEASE`, zero `PalLang` callees in IL) |
| `dotnet build -c Release` | Pass (`0 Warning(s), 0 Error(s)`) after setting `<EnableSourceControlManagerQueries>false</EnableSourceControlManagerQueries>` |
| `pdd-kit tool pulse-csharp mutate --kind spec` (Run 1) | `27/30` killed (`90%`), 3 survivors: caught missing `voeStatus == 2` (`VoeWaived`) SPOT coverage and 1 redundant `[Ensures("hoursRemaining > 0 \|\| !Result")]` clause |
| `pdd-kit tool pulse-csharp mutate --kind spec` (Run 2, after adding `WaivedVoeCannotPromote` & `C1WaiverZeroHoursRejected` and dropping redundant clause) | `28/30` killed (`93%`), 2 survivors: `voeStatus <= 2 -> <= 3` (weakened precondition, equivalent on `0..2`) and redundant `tier != 1 \|\| hoursRemaining <= 24 \|\| !Result -> <= 25` |
| GitHub Actions `ubuntu-latest` (cold, run [`51803074515`](https://github.com/scorpfromhell/tryavarta/actions/runs/51803074515)) | **`pass` in `2m33s`** (`trust account: justified`, `FormatLegacyAuditLine` `EXEMPT`, zero `PalLang` in Release IL, `28/30` spec mutation; `actions/cache@v6` added for `~/.pdd-kit/tools`) |

## Real-World Findings & Caveats

1. **.NET 10.0.115 + Git SHA-256 incompatibility:** `Microsoft.Build.Tasks.Git` fails on SHA-256 Git repos (`Unsupported repository extension 'objectformat'`). Workaround: set `<EnableSourceControlManagerQueries>false</EnableSourceControlManagerQueries>` and `<IncludeSourceRevisionInInformationalVersion>false</IncludeSourceRevisionInInformationalVersion>` in `Tryavarta.PolicyPilot.csproj`.
2. **Value of `mutate --kind spec`:** Immediately caught both an under-tested enum boundary (`voeStatus == 2`) and redundant `[Ensures]` clauses that created noise — reinforcing Tryāvarta's `ADR-0017` claim that proofs alone don't verify spec tightness.
3. **Python gap remains:** `pdd-kit` has no in-place Python backend, so Tryāvarta's `scripts/*.py` stay a trusted boundary with tests plus standalone Lean 4 models.

## Reproduce Locally

```bash
curl -fsSL https://raw.githubusercontent.com/githubnext/pdd-kit/main/scripts/install.sh | bash -s -- --minimal --version 0.0.18
export PATH="$HOME/.local/bin:$PATH"
pdd-kit tool pulse-csharp install
pdd-kit tool pulse-csharp report experiments/pdd-kit-csharp-pilot/PromotionPolicy.cs experiments/pdd-kit-csharp-pilot/PromotionPolicySpots.cs
pdd-kit tool pulse-csharp il experiments/pdd-kit-csharp-pilot/PromotionPolicy.cs experiments/pdd-kit-csharp-pilot/PromotionPolicySpots.cs
dotnet build -c Release experiments/pdd-kit-csharp-pilot/Tryavarta.PolicyPilot.csproj --nologo
```
