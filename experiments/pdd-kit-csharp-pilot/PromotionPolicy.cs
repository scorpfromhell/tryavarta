using PalLang;

// Incremental brownfield seam verification: palcs translates only members
// carrying a PalLang attribute and leaves legacy neighbors untouched.
[assembly: TranslateAnnotatedOnly]

namespace Tryavarta.PolicyPilot;

/// <summary>
/// Brownfield-style C# mirror of Tryavarta's core policy invariants
/// (cf. specs/formal/TryavartaPolicy.lean, ADR-0017, REQ-022..024).
///
/// Verified in place with githubnext/pdd-kit (pulse-csharp: palcs + F*).
/// </summary>
public static class PromotionPolicy
{
    // VoeStatus: 0 = pending, 1 = verified, 2 = waived
    public const int VoePending = 0;
    public const int VoeVerified = 1;
    public const int VoeWaived = 2;

    // GateVerdict: 0 = pass, 1 = blocked, 2 = unverifiable
    public const int GatePass = 0;
    public const int GateBlocked = 1;
    public const int GateUnverifiable = 2;

    // SignalSource: 0 = internalDefect, 1 = securityVulnerability, 2..5 = non-defect
    public const int SignalInternalDefect = 0;
    public const int SignalSecurityVulnerability = 1;

    /// <summary>
    /// UGT Promotion Gate invariant: promotion requires verified VoE, non-null evidence,
    /// honestAbsence == false, and an exact-target SHA-256 attestation digest.
    /// </summary>
    [Requires("voeStatus >= 0 && voeStatus <= 2")]
    [Ensures("Result == (voeStatus == 1 && hasEvidence && !honestAbsence && hasAttestation)")]
    [Ensures("!honestAbsence || !Result")]
    [Ensures("voeStatus == 1 || !Result")]
    public static bool CanPromote(int voeStatus, bool hasEvidence, bool honestAbsence, bool hasAttestation)
    {
        if (honestAbsence)
        {
            return false;
        }
        if (!hasAttestation)
        {
            return false;
        }
        if (voeStatus != 1)
        {
            return false;
        }
        return hasEvidence;
    }

    /// <summary>
    /// PAC-2026 non-compensating gate algebra:
    /// any failure blocks regardless of passes; missing evidence never passes.
    /// </summary>
    [Ensures("hasFail ? Result == 1 : (hasCannotVerify ? Result == 2 : Result == 0)")]
    [Ensures("!hasFail || Result == 1")]
    [Ensures("!(hasFail || hasCannotVerify) || Result != 0")]
    public static int EvalGate(bool hasFail, bool hasCannotVerify)
    {
        if (hasFail)
        {
            return 1;
        }
        if (hasCannotVerify)
        {
            return 2;
        }
        return 0;
    }

    /// <summary>
    /// Time-boxed HITL waiver TTL enforcement:
    /// Tier 1 (C1) <= 24h, Tier 2 (C2) <= 72h, Tier 3 (C3) <= 336h (14d).
    /// Non-positive durations and unknown tiers are always rejected.
    /// </summary>
    [Ensures("Result == (hoursRemaining > 0 && ((tier == 1 && hoursRemaining <= 24) || (tier == 2 && hoursRemaining <= 72) || (tier == 3 && hoursRemaining <= 336)))")]
    [Ensures("tier != 1 || hoursRemaining <= 24 || !Result")]
    public static bool IsWaiverAllowed(int tier, int hoursRemaining)
    {
        if (hoursRemaining <= 0)
        {
            return false;
        }
        if (tier == 1)
        {
            return hoursRemaining <= 24;
        }
        if (tier == 2)
        {
            return hoursRemaining <= 72;
        }
        if (tier == 3)
        {
            return hoursRemaining <= 336;
        }
        return false;
    }

    /// <summary>
    /// DRE denominator isolation: only internalDefect (0) and securityVulnerability (1)
    /// count in defect metrics; business enhancements, infra changes, external inspirations,
    /// and red-team experiments (2..5) are excluded.
    /// </summary>
    [Requires("signalSource >= 0 && signalSource <= 5")]
    [Ensures("Result == (signalSource == 0 || signalSource == 1)")]
    public static bool IsDefectSignal(int signalSource)
    {
        return signalSource == 0 || signalSource == 1;
    }

    /// <summary>
    /// Intentionally unverified legacy helper living beside verified seams in the same file.
    /// Demonstrates [assembly: TranslateAnnotatedOnly] incremental brownfield verification.
    /// </summary>
    public static string FormatLegacyAuditLine(string id, bool promoted)
    {
        return $"{id}: {(promoted ? "promoted" : "shadow_trial")}";
    }
}
