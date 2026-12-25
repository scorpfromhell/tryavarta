using PalLang;

namespace Tryavarta.PolicyPilot;

/// <summary>
/// Spec Proof-Oriented Tests (SPOTs) checked directly from PromotionPolicy contracts by palcs + F*.
/// </summary>
public static class PromotionPolicySpots
{
    // pdd_spot: Verified VoE + evidence + attestation with honestAbsence=false may promote.
    [Ensures("Result")]
    public static bool ValidPromotionAllowed()
    {
        bool r = PromotionPolicy.CanPromote(1, true, false, true);
        Pal.Assert(r);
        return r;
    }

    // pdd_spot: Honest absence always blocks promotion even when VoE is verified.
    [Ensures("!Result")]
    public static bool HonestAbsenceBlocksPromotion()
    {
        bool r = PromotionPolicy.CanPromote(1, true, true, true);
        Pal.Assert(!r);
        return r;
    }

    // pdd_spot: Waived VoE (voeStatus = 2) cannot promote (added after mutate --kind spec caught missing coverage).
    [Ensures("!Result")]
    public static bool WaivedVoeCannotPromote()
    {
        bool r = PromotionPolicy.CanPromote(2, true, false, true);
        Pal.Assert(!r);
        return r;
    }

    // pdd_spot: Zero-hour C1 waiver is rejected at the lower boundary.
    [Ensures("!Result")]
    public static bool C1WaiverZeroHoursRejected()
    {
        bool r = PromotionPolicy.IsWaiverAllowed(1, 0);
        Pal.Assert(!r);
        return r;
    }

    // pdd_spot: Any failure blocks even alongside cannotVerify.
    [Ensures("Result == 1")]
    public static int FailDominatesCannotVerify()
    {
        int r = PromotionPolicy.EvalGate(true, true);
        Pal.Assert(r == 1);
        return r;
    }

    // pdd_spot: Missing evidence without failure is unverifiable, never pass.
    [Ensures("Result == 2")]
    public static int CannotVerifyNeverPasses()
    {
        int r = PromotionPolicy.EvalGate(false, true);
        Pal.Assert(r == 2);
        return r;
    }

    // pdd_spot: C1 waiver at exact 24h boundary is allowed.
    [Ensures("Result")]
    public static bool C1WaiverAtExactBoundaryAllowed()
    {
        bool r = PromotionPolicy.IsWaiverAllowed(1, 24);
        Pal.Assert(r);
        return r;
    }

    // pdd_spot: C1 waiver at 25h is rejected.
    [Ensures("!Result")]
    public static bool C1WaiverOverLimitRejected()
    {
        bool r = PromotionPolicy.IsWaiverAllowed(1, 25);
        Pal.Assert(!r);
        return r;
    }

    // pdd_spot: External inspiration (signalSource = 4) never enters DRE denominators.
    [Ensures("!Result")]
    public static bool ExternalInspirationExcludedFromDre()
    {
        bool r = PromotionPolicy.IsDefectSignal(4);
        Pal.Assert(!r);
        return r;
    }

#if PDD_REFUTE_HONEST_ABSENCE_BYPASS
    // pdd_refute: honest_absence_bypass
    public static bool RefuteHonestAbsenceBypass()
    {
        bool r = PromotionPolicy.CanPromote(1, true, true, true);
        Pal.Assert(r);
        return r;
    }
#endif

#if PDD_REFUTE_C1_WAIVER_25H
    // pdd_refute: c1_waiver_25h
    public static bool RefuteC1Waiver25h()
    {
        bool r = PromotionPolicy.IsWaiverAllowed(1, 25);
        Pal.Assert(r);
        return r;
    }
#endif
}
