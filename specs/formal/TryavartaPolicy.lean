/-
  TryavartaPolicy.lean — Independent Lean 4 Core Specification (ADR-0017 / REQ-024)

  Standalone formal model (zero Mathlib dependency) proving:
  1. UGT + CAPA lifecycle invariants across arbitrary-length event sequences (List UgtEvent)
  2. Honest-absence preservation on reopen-in-place and CI failures (UGT-TRV-021)
  3. Non-defect signal_source DRE denominator isolation across arbitrary UGT record lists
  4. PAC-2026 non-compensating gate algebra over arbitrary CheckOutcome lists
  5. Uniqueness / determinism theorem (Fowler 1/3 dual-behavior witness prevention)
  6. Deliberate incomplete-spec counterexample demonstrating Fowler 1/3 ambiguity
  7. Snapshot delta round-trip, disjointness, and identity (σ' = (σ \ F-) ∪ F+, REQ-037)
  8. KADP P = ∅ uncovered exception, global-min selection, and tie-freedom (REQ-039)
  9. Acyclic CompoundOperator in_o allow-list isolation (REQ-039)
  10. Constrained language transduction soundness and low-confidence abstention (REQ-038)
  11. General invariant-barrier unsolvability and promotion unsolvability without verified VoE (REQ-040)
  12. Commit-bound risk-tiered green lane invariants (ADR-0023 / REQ-044)
  13. Resource-hierarchy deadlock freedom for 3-agent ring lock acquisition (ADR-0025 / REQ-049)
  14. Policy contradiction (Impossible) triad distinguishing rule-base conflicts from agent errors (ADR-0025 / REQ-050)

  Every theorem group includes a plain `NL Back-Translation:` comment (ADR-0025 / REQ-051)
  so human reviewers can audit semantic fidelity against SRS/REQ prose (NeSyOps Stage 4).
-/

namespace TryavartaPolicy

inductive UgtStatus where
  | signalCapture
  | proposalReview
  | shadowTrial
  | promoted
  deriving DecidableEq, Repr

inductive VoeStatus where
  | pending
  | verified
  | waived
  deriving DecidableEq, Repr

inductive SignalSource where
  | internalDefect
  | securityVulnerability
  | businessEnhancement
  | infraChange
  | externalInspiration
  | redTeamExperiment
  deriving DecidableEq, Repr

def isDefectSignal : SignalSource -> Bool
  | .internalDefect => true
  | .securityVulnerability => true
  | _ => false

structure UgtState where
  status : UgtStatus
  voe : VoeStatus
  hasEvidence : Bool
  honestAbsence : Bool
  hasAttestation : Bool
  deriving DecidableEq, Repr

def ValidUgtInvariant (s : UgtState) : Prop :=
  (s.honestAbsence = true -> s.hasAttestation = false) /\
  (s.honestAbsence = false -> s.hasAttestation = true) /\
  (s.status = .promoted ->
    s.voe = .verified /\ s.hasEvidence = true /\
    s.honestAbsence = false /\ s.hasAttestation = true)

inductive UgtEvent where
  | advanceProposal
  | enterShadowTrial
  | recordVerifiedVoe (hasEv : Bool)
  | promote (hasAtt : Bool)
  | reopenShadow
  | ciFailure
  deriving DecidableEq, Repr

def stepUgt (s : UgtState) (ev : UgtEvent) : UgtState :=
  match ev with
  | .advanceProposal =>
      if s.status == .signalCapture then { s with status := .proposalReview } else s
  | .enterShadowTrial =>
      if s.status == .signalCapture || s.status == .proposalReview then
        { s with status := .shadowTrial, honestAbsence := true, hasAttestation := false }
      else s
  | .recordVerifiedVoe hasEv =>
      if hasEv then { s with voe := .verified, hasEvidence := true }
      else s
  | .promote hasAtt =>
      if s.voe == .verified && s.hasEvidence && hasAtt then
        { s with status := .promoted, honestAbsence := false, hasAttestation := true }
      else s
  | .reopenShadow =>
      { s with
        status := .shadowTrial
        voe := .pending
        hasEvidence := false
        honestAbsence := true
        hasAttestation := false }
  | .ciFailure =>
      { s with
        status := .shadowTrial
        voe := .pending
        hasEvidence := false
        honestAbsence := true
        hasAttestation := false }

def applyEvents (s : UgtState) (evs : List UgtEvent) : UgtState :=
  evs.foldl stepUgt s

-- NL Back-Translation (1-2): Across any sequence of UGT lifecycle events, promoted status always requires verified VoE, evidence, attestation, and honestAbsence=false; reopening always resets to shadowTrial with honestAbsence=true.
theorem stepUgt_preserves_invariant (s : UgtState) (ev : UgtEvent)
    (h : ValidUgtInvariant s) : ValidUgtInvariant (stepUgt s ev) := by
  rcases h with ⟨hAbsT, hAbsF, hProm⟩
  cases ev with
  | advanceProposal =>
    simp only [stepUgt]
    split
    · refine ⟨hAbsT, hAbsF, ?_⟩
      intro hp
      cases hp
    · exact ⟨hAbsT, hAbsF, hProm⟩
  | enterShadowTrial =>
    simp only [stepUgt]
    split
    · refine ⟨fun _ => rfl, fun h => Bool.noConfusion h, fun hp => by cases hp⟩
    · exact ⟨hAbsT, hAbsF, hProm⟩
  | recordVerifiedVoe hasEv =>
    simp only [stepUgt]
    split
    · refine ⟨hAbsT, hAbsF, ?_⟩
      intro hp
      have hp' := hProm hp
      exact ⟨rfl, rfl, hp'.2.2.1, hp'.2.2.2⟩
    · exact ⟨hAbsT, hAbsF, hProm⟩
  | promote hasAtt =>
    simp only [stepUgt]
    split
    · next hc =>
      simp only [Bool.and_eq_true, beq_iff_eq] at hc
      rcases hc with ⟨⟨hvoe, hev⟩, _⟩
      refine ⟨fun h => Bool.noConfusion h, fun _ => rfl, ?_⟩
      intro _
      exact ⟨hvoe, hev, rfl, rfl⟩
    · exact ⟨hAbsT, hAbsF, hProm⟩
  | reopenShadow =>
    simp only [stepUgt]
    refine ⟨fun _ => rfl, fun h => Bool.noConfusion h, fun hp => by cases hp⟩
  | ciFailure =>
    simp only [stepUgt]
    refine ⟨fun _ => rfl, fun h => Bool.noConfusion h, fun hp => by cases hp⟩

theorem applyEvents_preserves_invariant (evs : List UgtEvent) :
    ∀ s : UgtState, ValidUgtInvariant s -> ValidUgtInvariant (applyEvents s evs) := by
  induction evs with
  | nil =>
    intro s hs
    exact hs
  | cons e rest ih =>
    intro s hs
    exact ih (stepUgt s e) (stepUgt_preserves_invariant s e hs)

theorem promoted_after_arbitrary_events (s : UgtState) (evs : List UgtEvent)
    (hs : ValidUgtInvariant s)
    (hp : (applyEvents s evs).status = .promoted) :
    (applyEvents s evs).voe = .verified /\
    (applyEvents s evs).hasEvidence = true /\
    (applyEvents s evs).honestAbsence = false /\
    (applyEvents s evs).hasAttestation = true := by
  exact (applyEvents_preserves_invariant evs s hs).2.2 hp

theorem reopen_restores_honest_absence (s : UgtState) :
    (stepUgt s .reopenShadow).status = .shadowTrial /\
    (stepUgt s .reopenShadow).honestAbsence = true /\
    (stepUgt s .reopenShadow).hasAttestation = false := by
  simp [stepUgt]

-- 2. DRE Signal-Source Isolation Over Arbitrary UGT Record Lists
-- NL Back-Translation (3): Non-defect signal_source entries never increment defectCount or prodEscapeCount denominators.
structure UgtMetricEntry where
  signal : SignalSource
  detectedAtProd : Bool
  deriving DecidableEq, Repr

def defectCount : List UgtMetricEntry -> Nat
  | [] => 0
  | x :: xs => (if isDefectSignal x.signal then 1 else 0) + defectCount xs

def prodEscapeCount : List UgtMetricEntry -> Nat
  | [] => 0
  | x :: xs =>
      (if isDefectSignal x.signal && x.detectedAtProd then 1 else 0) + prodEscapeCount xs

theorem non_defect_preserves_dre_counts (rs : List UgtMetricEntry) (r : UgtMetricEntry)
    (hnon : isDefectSignal r.signal = false) :
    defectCount (r :: rs) = defectCount rs /\
    prodEscapeCount (r :: rs) = prodEscapeCount rs := by
  simp [defectCount, prodEscapeCount, hnon]

-- 3. PAC-2026 Non-Compensating Gate Algebra Across Arbitrary Check Lists
-- NL Back-Translation (4-5): Any fail blocks the gate (never compensated by passes), cannotVerify blocks passing when no fail exists, and the complete gate spec determines a unique verdict.
inductive CheckOutcome where
  | pass
  | fail
  | cannotVerify
  deriving DecidableEq, Repr

inductive GateVerdict where
  | gatePass
  | gateBlocked
  | gateUnverifiable
  deriving DecidableEq, Repr

def evalGate (checks : List CheckOutcome) : GateVerdict :=
  if checks.contains .fail then .gateBlocked
  else if checks.contains .cannotVerify then .gateUnverifiable
  else .gatePass

theorem fail_never_compensated (checks : List CheckOutcome)
    (hf : CheckOutcome.fail ∈ checks) :
    evalGate checks = .gateBlocked := by
  simp [evalGate, hf]

theorem cannotVerify_never_passes (checks : List CheckOutcome)
    (hnf : CheckOutcome.fail ∉ checks)
    (hcv : CheckOutcome.cannotVerify ∈ checks) :
    evalGate checks = .gateUnverifiable := by
  simp [evalGate, hnf, hcv]

def SatisfiesGateSpec (checks : List CheckOutcome) (v : GateVerdict) : Prop :=
  (.fail ∈ checks -> v = .gateBlocked) /\
  (.fail ∉ checks /\ .cannotVerify ∈ checks -> v = .gateUnverifiable) /\
  (.fail ∉ checks /\ .cannotVerify ∉ checks -> v = .gatePass)

theorem evalGate_satisfies_spec (checks : List CheckOutcome) :
    SatisfiesGateSpec checks (evalGate checks) := by
  refine ⟨?_, ?_, ?_⟩
  · intro hf
    exact fail_never_compensated checks hf
  · intro ⟨hnf, hcv⟩
    exact cannotVerify_never_passes checks hnf hcv
  · intro ⟨hnf, hncv⟩
    simp [evalGate, hnf, hncv]

theorem gate_verdict_unique (checks : List CheckOutcome) (v1 v2 : GateVerdict)
    (h1 : SatisfiesGateSpec checks v1) (h2 : SatisfiesGateSpec checks v2) :
    v1 = v2 := by
  by_cases hf : CheckOutcome.fail ∈ checks
  · rw [h1.1 hf, h2.1 hf]
  · by_cases hcv : CheckOutcome.cannotVerify ∈ checks
    · rw [h1.2.1 ⟨hf, hcv⟩, h2.2.1 ⟨hf, hcv⟩]
    · rw [h1.2.2 ⟨hf, hcv⟩, h2.2.2 ⟨hf, hcv⟩]

-- 4. Fowler 1/3 Counterexample:
-- NL Back-Translation (6): Removing the cannotVerify rule lets the same input satisfy two contradictory verdicts (gatePass and gateUnverifiable). Deleting the cannotVerify rule admits two distinct behaviors!
def WeakGateSpec (checks : List CheckOutcome) (v : GateVerdict) : Prop :=
  (.fail ∈ checks -> v = .gateBlocked) /\
  (.fail ∉ checks /\ .cannotVerify ∉ checks -> v = .gatePass)

theorem incomplete_spec_admits_divergent_behaviors :
    ∃ checks : List CheckOutcome, ∃ v1 v2 : GateVerdict,
      WeakGateSpec checks v1 /\ WeakGateSpec checks v2 /\ v1 ≠ v2 := by
  refine ⟨[.cannotVerify], .gatePass, .gateUnverifiable, ?_, ?_, ?_⟩
  · constructor <;> intro h <;> simp at h
  · constructor <;> intro h <;> simp at h
  · decide

-- 5. Cognition (arXiv:2612.15388) Invariants (ADR-0021 / REQ-037..040)

-- 5a. Snapshot Delta Round-Trip & Disjointness:
-- NL Back-Translation (7): Retracted (F-) and added (F+) snapshot deltas are disjoint, preserve identity on no-op, and reconstruct the target fact set exactly. σ' = (σ \ F-) ∪ F+
abbrev FactSet (α : Type) := α -> Prop

def applyDelta {α : Type} (s fMinus fPlus : FactSet α) : FactSet α :=
  fun x => (s x /\ ¬ fMinus x) \/ fPlus x

theorem snapshot_delta_round_trip {α : Type} (s s' : FactSet α) :
    ∀ x : α,
      applyDelta s (fun y => s y /\ ¬ s' y) (fun y => s' y /\ ¬ s y) x ↔ s' x := by
  intro x
  unfold applyDelta
  constructor
  · intro h
    cases h with
    | inl hl =>
      by_cases hs' : s' x
      · exact hs'
      · exact False.elim (hl.2 ⟨hl.1, hs'⟩)
    | inr hr => exact hr.1
  · intro hs'
    by_cases hs : s x
    · left
      exact ⟨hs, fun hc => hc.2 hs'⟩
    · right
      exact ⟨hs', hs⟩

theorem snapshot_delta_disjoint {α : Type} (s s' : FactSet α) :
    ∀ x : α, ¬ ((s x /\ ¬ s' x) /\ (s' x /\ ¬ s x)) := by
  intro x h
  exact h.1.2 h.2.1

theorem snapshot_delta_identity {α : Type} (s : FactSet α) :
    ∀ x : α, applyDelta s (fun _ => False) (fun _ => False) x ↔ s x := by
  intro x
  simp [applyDelta]

-- 5b. KADP Selection Soundness, P = ∅ Uncovered Exception, and Tie-Freedom
-- NL Back-Translation (8): Empty candidate lists return uncovered; a single winner achieves the global minimum score; ties report at least two competing operators.
inductive KadpOutcome where
  | uncovered
  | policyTie (ops : List Nat)
  | selected (op : Nat)
  deriving DecidableEq, Repr

def minScoreAux : Nat -> List (Nat × Nat) -> Nat
  | acc, [] => acc
  | acc, (_, r) :: rest => minScoreAux (min acc r) rest

def selectKadp (scored : List (Nat × Nat)) : KadpOutcome :=
  match scored with
  | [] => .uncovered
  | (_, r0) :: rest =>
    let best := minScoreAux r0 rest
    let tied := scored.filterMap (fun p => if p.2 == best then some p.1 else none)
    match tied with
    | [] => .uncovered
    | [op] => .selected op
    | ops => .policyTie ops

theorem minScoreAux_le_acc (acc : Nat) (xs : List (Nat × Nat)) :
    minScoreAux acc xs ≤ acc := by
  induction xs generalizing acc with
  | nil => exact Nat.le_refl acc
  | cons p rest ih =>
    simp only [minScoreAux]
    exact Nat.le_trans (ih (min acc p.2)) (Nat.min_le_left acc p.2)

theorem minScoreAux_le_mem (acc : Nat) (xs : List (Nat × Nat)) (p : Nat × Nat)
    (hp : p ∈ xs) : minScoreAux acc xs ≤ p.2 := by
  induction xs generalizing acc with
  | nil => cases hp
  | cons q rest ih =>
    simp only [minScoreAux]
    cases hp with
    | head =>
      exact Nat.le_trans (minScoreAux_le_acc (min acc p.2) rest) (Nat.min_le_right acc p.2)
    | tail _ hmem =>
      exact ih (min acc q.2) hmem

theorem kadp_empty_is_uncovered :
    selectKadp [] = .uncovered := rfl

theorem kadp_selected_in_min_ops (op0 r0 : Nat) (rest : List (Nat × Nat)) (op : Nat)
    (h : selectKadp ((op0, r0) :: rest) = .selected op) :
    ((op0, r0) :: rest).filterMap (fun p => if p.2 == minScoreAux r0 rest then some p.1 else none) = [op] := by
  unfold selectKadp at h
  simp only [] at h
  split at h
  · cases h
  · next o heq =>
    cases h
    exact heq
  · cases h

theorem kadp_selected_achieves_global_min (op0 r0 : Nat) (rest : List (Nat × Nat)) (op : Nat)
    (h : selectKadp ((op0, r0) :: rest) = .selected op) :
    (op, minScoreAux r0 rest) ∈ (op0, r0) :: rest /\
    ∀ q ∈ (op0, r0) :: rest, minScoreAux r0 rest ≤ q.2 := by
  have hmin : ((op0, r0) :: rest).filterMap (fun p => if p.2 == minScoreAux r0 rest then some p.1 else none) = [op] :=
    kadp_selected_in_min_ops op0 r0 rest op h
  have hmem : op ∈ ((op0, r0) :: rest).filterMap (fun p => if p.2 == minScoreAux r0 rest then some p.1 else none) := by
    rw [hmin]
    exact List.mem_cons_self ..
  rw [List.mem_filterMap] at hmem
  rcases hmem with ⟨⟨k, r⟩, hkmem, hres⟩
  simp only [] at hres
  split at hres
  · next hbeq =>
    cases hres
    have hr : r = minScoreAux r0 rest := beq_iff_eq.mp hbeq
    subst hr
    refine ⟨hkmem, ?_⟩
    intro q hq
    cases hq with
    | head => exact minScoreAux_le_acc r0 rest
    | tail _ hqrest => exact minScoreAux_le_mem r0 rest q hqrest
  · cases hres

theorem kadp_tie_has_at_least_two (op0 r0 : Nat) (rest : List (Nat × Nat)) (ops : List Nat)
    (h : selectKadp ((op0, r0) :: rest) = .policyTie ops) :
    2 ≤ ops.length := by
  simp only [selectKadp, beq_iff_eq] at h
  generalize ((op0, r0) :: rest).filterMap (fun p => if p.2 = minScoreAux r0 rest then some p.1 else none) = tied at h
  match tied with
  | [] => cases h
  | [_] => cases h
  | _ :: _ :: _ =>
    cases h
    simp

-- 5c. Acyclic CompoundOperator in_o Allow-List Isolation
-- NL Back-Translation (9): Filtered child inputs contain only keys present in the parent state, in the allow-list, and absent from the forbidden list.
def projectInputs {α : Type} [DecidableEq α]
    (allowed forbidden parentKeys : List α) : List α :=
  parentKeys.filter (fun k => decide (k ∈ allowed /\ k ∉ forbidden))

theorem compound_input_no_forbidden_leak {α : Type} [DecidableEq α]
    (allowed forbidden parentKeys : List α) (k : α)
    (hk : k ∈ projectInputs allowed forbidden parentKeys) :
    k ∈ allowed /\ k ∉ forbidden /\ k ∈ parentKeys := by
  unfold projectInputs at hk
  simp only [List.mem_filter, decide_eq_true_eq] at hk
  exact ⟨hk.2.1, hk.2.2, hk.1⟩

-- 5d. Constrained Language Transduction Soundness & Low-Confidence Abstention (⊥)
-- NL Back-Translation (10): Accepted transduction outputs always belong to the allowed enum, and confidence below threshold always abstains (none).
def interpretOption {α : Type} [DecidableEq α]
    (allowed : List α) (candidate : Option α) : Option α :=
  match candidate with
  | none => none
  | some x => if x ∈ allowed then some x else none

def thresholdAccept {α : Type} (conf threshold : Nat) (cand : Option α) : Option α :=
  if conf ≥ threshold then cand else none

theorem transduce_sound {α : Type} [DecidableEq α]
    (allowed : List α) (cand : Option α) (x : α)
    (h : interpretOption allowed cand = some x) :
    x ∈ allowed := by
  cases cand with
  | none => cases h
  | some y =>
    simp only [interpretOption] at h
    split at h
    · next hy =>
      cases h
      exact hy
    · cases h

theorem transduce_low_conf_abstains {α : Type}
    (conf threshold : Nat) (cand : Option α)
    (hlow : conf < threshold) :
    thresholdAccept conf threshold cand = none := by
  have hnot : ¬ (conf ≥ threshold) := Nat.not_le_of_lt hlow
  simp [thresholdAccept, hnot]

-- 5e. Unsolvability Soundness (General Invariant Barrier & Promotion Without Verified VoE)
-- NL Back-Translation (11): If an invariant holds initially, is preserved by every step, and excludes the goal, the goal is unreachable; without verified VoE, promoted status is unreachable.
inductive Reachable {S : Type} (step : S -> S -> Prop) : S -> S -> Prop where
  | refl (s : S) : Reachable step s s
  | tail {s1 s2 s3 : S} : Reachable step s1 s2 -> step s2 s3 -> Reachable step s1 s3

theorem unsolvable_by_invariant {S : Type}
    (step : S -> S -> Prop) (inv goal : S -> Prop) (s0 : S)
    (hinit : inv s0)
    (hpres : ∀ s s', inv s -> step s s' -> inv s')
    (hdisj : ∀ s, inv s -> ¬ goal s) :
    ∀ s, Reachable step s0 s -> ¬ goal s := by
  have hreach_inv : ∀ s, Reachable step s0 s -> inv s := by
    intro s hr
    induction hr with
    | refl => exact hinit
    | tail _ hstep ih => exact hpres _ _ ih hstep
  intro s hr
  exact hdisj s (hreach_inv s hr)

def isVoeVerification : UgtEvent -> Bool
  | .recordVerifiedVoe true => true
  | _ => false

theorem stepUgt_without_voe_stays_unpromoted (s : UgtState) (ev : UgtEvent)
    (hno : isVoeVerification ev = false)
    (hun : s.status ≠ .promoted /\ s.voe ≠ .verified) :
    (stepUgt s ev).status ≠ .promoted /\ (stepUgt s ev).voe ≠ .verified := by
  rcases hun with ⟨hstat, hvoe⟩
  cases ev with
  | advanceProposal =>
    simp only [stepUgt]
    split
    · exact ⟨by simp, hvoe⟩
    · exact ⟨hstat, hvoe⟩
  | enterShadowTrial =>
    simp only [stepUgt]
    split
    · exact ⟨by simp, hvoe⟩
    · exact ⟨hstat, hvoe⟩
  | recordVerifiedVoe hasEv =>
    cases hasEv with
    | true => simp [isVoeVerification] at hno
    | false =>
      simp only [stepUgt]
      exact ⟨hstat, hvoe⟩
  | promote hasAtt =>
    simp only [stepUgt]
    have hf : (s.voe == .verified) = false := by
      cases hv : s.voe <;> simp_all
    simp [hf, hstat, hvoe]
  | reopenShadow =>
    simp [stepUgt]
  | ciFailure =>
    simp [stepUgt]

theorem promotion_unsolvable_without_verified_voe (evs : List UgtEvent)
    (hno : ∀ e ∈ evs, isVoeVerification e = false) :
    ∀ s : UgtState, s.status ≠ .promoted /\ s.voe ≠ .verified ->
      (applyEvents s evs).status ≠ .promoted := by
  induction evs with
  | nil =>
    intro s hs
    exact hs.1
  | cons e rest ih =>
    intro s hs
    have he : isVoeVerification e = false := hno e (List.mem_cons_self ..)
    have hrest : ∀ x ∈ rest, isVoeVerification x = false :=
      fun x hx => hno x (List.mem_cons_of_mem e hx)
    exact ih hrest (stepUgt s e) (stepUgt_without_voe_stays_unpromoted s e he hs)

/-
  12. Commit-bound risk-tiered green lane invariants (ADR-0023 / REQ-044)
  Low-risk auto-approval binds strictly to a single commit digest and fails closed
  when a protected path is touched, honest absence is true, a waiver is active,
  gates are not all pass, or the revert-rate quality guardrail has tripped.
-/
-- NL Back-Translation (12): Low-risk green-lane auto-approval returns false unless tier is c4LowRisk, verifiedSha matches targetSha, no protected path is touched, honestAbsence and waivers are false, all gates pass, and the revert guardrail has not tripped.
inductive RiskTier where
  | c4LowRisk
  | c3Standard
  | c2Regulated
  | c1Critical
  deriving DecidableEq, Repr

structure GreenLaneContext where
  tier : RiskTier
  verifiedSha : Nat
  targetSha : Nat
  touchesProtectedPath : Bool
  honestAbsence : Bool
  hasActiveWaiver : Bool
  allGatesPass : Bool
  guardrailTripped : Bool
  deriving DecidableEq, Repr

def greenLaneEligible (ctx : GreenLaneContext) : Bool :=
  (ctx.tier == .c4LowRisk) &&
  (ctx.verifiedSha == ctx.targetSha) &&
  (!ctx.touchesProtectedPath) &&
  (!ctx.honestAbsence) &&
  (!ctx.hasActiveWaiver) &&
  ctx.allGatesPass &&
  (!ctx.guardrailTripped)

theorem green_lane_requires_exact_commit (ctx : GreenLaneContext)
    (h : ctx.verifiedSha ≠ ctx.targetSha) :
    greenLaneEligible ctx = false := by
  unfold greenLaneEligible
  cases hbeq : (ctx.verifiedSha == ctx.targetSha) with
  | false => simp
  | true => exact absurd (eq_of_beq hbeq) h

theorem green_lane_blocks_protected_path (ctx : GreenLaneContext)
    (h : ctx.touchesProtectedPath = true) :
    greenLaneEligible ctx = false := by
  unfold greenLaneEligible
  simp [h]

theorem green_lane_blocks_honest_absence_or_waiver (ctx : GreenLaneContext)
    (h : ctx.honestAbsence = true \/ ctx.hasActiveWaiver = true) :
    greenLaneEligible ctx = false := by
  unfold greenLaneEligible
  cases h with
  | inl ha => simp [ha]
  | inr hw => simp [hw]

theorem green_lane_fails_closed_on_guardrail (ctx : GreenLaneContext)
    (h : ctx.guardrailTripped = true) :
    greenLaneEligible ctx = false := by
  unfold greenLaneEligible
  simp [h]

theorem green_lane_only_c4_low_risk (ctx : GreenLaneContext)
    (h : ctx.tier ≠ .c4LowRisk) :
    greenLaneEligible ctx = false := by
  unfold greenLaneEligible
  cases htier : ctx.tier with
  | c4LowRisk => exact absurd htier h
  | c3Standard => simp
  | c2Regulated => simp
  | c1Critical => simp


/-
  13. Resource-hierarchy deadlock freedom for 3-agent ring lock acquisition (ADR-0025 / REQ-049)
  NL Back-Translation (13): When every agent acquires distinct locks in strictly ascending ID order
  (smaller ID before larger ID), no 3-agent circular wait (a < b < c < a) can exist.
-/
theorem canonical_order_strictly_increasing (r1 r2 : Nat) (hne : r1 ≠ r2) :
    min r1 r2 < max r1 r2 := by
  omega

theorem ring_hierarchy_no_3_cycle (a b c : Nat)
    (hab : a < b) (hbc : b < c) (hca : c < a) : False := by
  omega

/-
  14. Policy contradiction (Impossible) triad (ADR-0025 / REQ-050; AWS ARc / NeSyOps Stage 5)
  NL Back-Translation (14): When applicable rules both allow and deny the same action,
  the checker returns impossibleContradiction regardless of the agent's proposal (never agentError),
  and agentError can occur only when the applicable rules are sound and unambiguous.
-/
inductive PolicyFinding where
  | entailed
  | uncovered
  | impossibleContradiction
  | agentError
  deriving DecidableEq, Repr

def evalPolicyClaim (hasAllow hasDeny proposedAllow : Bool) : PolicyFinding :=
  if hasAllow && hasDeny then .impossibleContradiction
  else if !hasAllow && !hasDeny then .uncovered
  else if hasAllow == proposedAllow then .entailed
  else .agentError

theorem contradiction_not_agent_error (proposed : Bool) :
    evalPolicyClaim true true proposed = .impossibleContradiction /\
    evalPolicyClaim true true proposed ≠ .agentError := by
  cases proposed <;> simp [evalPolicyClaim]

theorem agent_error_requires_sound_policy (hasAllow hasDeny proposed : Bool)
    (h : evalPolicyClaim hasAllow hasDeny proposed = .agentError) :
    (hasAllow = true /\ hasDeny = false) \/ (hasAllow = false /\ hasDeny = true) := by
  cases hasAllow <;> cases hasDeny <;> cases proposed <;> simp [evalPolicyClaim] at h ⊢

/-
  15. Airlock protected-state invariance vs. overwritable-snapshot impossibility (harness-conjugacy State.lean / ADR-0028)
  NL Back-Translation (15): Keeping host policy outside the agent-writable snapshot preserves every host policy predicate across arbitrary inner-loop transitions, whereas full overwrite coverage over a combined state forces every preserved predicate to be constant.
-/
structure AirlockState (Inner Host : Type) where
  inner : Inner
  host : Host

def stepAirlock {Inner Host : Type} (s : AirlockState Inner Host) (nextInner : Inner) :
    AirlockState Inner Host :=
  { s with inner := nextInner }

def applyAirlockSteps {Inner Host : Type} (s : AirlockState Inner Host) (updates : List Inner) :
    AirlockState Inner Host :=
  updates.foldl stepAirlock s

theorem airlock_preserves_host_policy {Inner Host : Type}
    (P : Host -> Prop) (s : AirlockState Inner Host) (updates : List Inner)
    (hp : P s.host) :
    P (applyAirlockSteps s updates).host := by
  induction updates generalizing s with
  | nil => exact hp
  | cons u rest ih =>
    exact ih (stepAirlock s u) hp

theorem overwritable_snapshot_trivializes_invariant {S : Type}
    (step : S -> S -> Prop)
    (overwrite : ∀ s t : S, step s t)
    (P : S -> Prop)
    (preserve : ∀ s t : S, step s t -> P s -> P t)
    (s t : S) :
    P s ↔ P t :=
  ⟨preserve s t (overwrite s t), preserve t s (overwrite t s)⟩

/-
  16. Synchronous-product rectangular-check obstruction vs. coordinated joint gate (harness-conjugacy Product.lean / ADR-0028)
  NL Back-Translation (16): Independent factorized checks (P a && Q b) cannot accept (a0, b1) and (a1, b0) while rejecting (a0, b0), whereas a coordinated joint gate can reject that single mismatched pair.
-/
theorem rectangular_check_cannot_reject_single_point {A B : Type}
    (P : A -> Bool) (Q : B -> Bool) (a0 a1 : A) (b0 b1 : B)
    (h01 : (P a0 && Q b1) = true)
    (h10 : (P a1 && Q b0) = true) :
    (P a0 && Q b0) = true := by
  simp only [Bool.and_eq_true] at h01 h10 ⊢
  exact ⟨h01.1, h10.2⟩

def jointMatchGate (a b : Bool) : Bool :=
  a || b

theorem joint_gate_rejects_bad_pair :
    jointMatchGate false true = true /\
    jointMatchGate true false = true /\
    jointMatchGate false false = false := by
  decide

/-
  17. Flattening coordinate-swap counterexample (harness-conjugacy Flattening.lean / ADR-0028)
  NL Back-Translation (17): Swapping flattened output encodings (y, false) and (y, true) breaks preservation of initial state false for a constant program returning (y, false).
-/
def swapOutputState (pair : Nat × Bool) : Nat × Bool :=
  if pair.1 == 0 then (0, !pair.2) else pair

theorem output_swap_breaks_initial_state_preservation :
    swapOutputState (0, false) = (0, true) /\
    (swapOutputState (0, false)).2 ≠ false := by
  decide

-- StatementCheck: quantifier-exposed signature pinning (ConjugacyCheck.lean pattern; ADR-0028)
example (s : UgtState) (evs : List UgtEvent)
    (hs : ValidUgtInvariant s)
    (hp : (applyEvents s evs).status = .promoted) :
    (applyEvents s evs).voe = .verified /\
    (applyEvents s evs).hasEvidence = true /\
    (applyEvents s evs).honestAbsence = false /\
    (applyEvents s evs).hasAttestation = true :=
  promoted_after_arbitrary_events s evs hs hp

example {Inner Host : Type} (P : Host -> Prop) (s : AirlockState Inner Host)
    (updates : List Inner) (hp : P s.host) :
    P (applyAirlockSteps s updates).host :=
  airlock_preserves_host_policy P s updates hp

example {A B : Type} (P : A -> Bool) (Q : B -> Bool) (a0 a1 : A) (b0 b1 : B)
    (h01 : (P a0 && Q b1) = true) (h10 : (P a1 && Q b0) = true) :
    (P a0 && Q b0) = true :=
  rectangular_check_cannot_reject_single_point P Q a0 a1 b0 b1 h01 h10

example {S : Type} (step : S -> S -> Prop) (overwrite : ∀ s t : S, step s t)
    (P : S -> Prop) (preserve : ∀ s t : S, step s t -> P s -> P t) (s t : S) :
    P s ↔ P t :=
  overwritable_snapshot_trivializes_invariant step overwrite P preserve s t

-- Differential evaluation helper for Python Experiment C
#eval [
  evalGate [.pass, .pass],
  evalGate [.pass, .cannotVerify],
  evalGate [.pass, .fail, .cannotVerify]
]

#eval [
  reprStr (selectKadp []),
  reprStr (selectKadp [(1, 2), (2, 1)]),
  reprStr (selectKadp [(1, 1), (2, 1)])
]

#print axioms stepUgt_preserves_invariant
#print axioms applyEvents_preserves_invariant
#print axioms promoted_after_arbitrary_events
#print axioms reopen_restores_honest_absence
#print axioms non_defect_preserves_dre_counts
#print axioms fail_never_compensated
#print axioms cannotVerify_never_passes
#print axioms evalGate_satisfies_spec
#print axioms gate_verdict_unique
#print axioms incomplete_spec_admits_divergent_behaviors
#print axioms snapshot_delta_round_trip
#print axioms snapshot_delta_disjoint
#print axioms snapshot_delta_identity
#print axioms minScoreAux_le_acc
#print axioms minScoreAux_le_mem
#print axioms kadp_empty_is_uncovered
#print axioms kadp_selected_in_min_ops
#print axioms kadp_selected_achieves_global_min
#print axioms kadp_tie_has_at_least_two
#print axioms compound_input_no_forbidden_leak
#print axioms transduce_sound
#print axioms transduce_low_conf_abstains
#print axioms unsolvable_by_invariant
#print axioms stepUgt_without_voe_stays_unpromoted
#print axioms promotion_unsolvable_without_verified_voe
#print axioms green_lane_requires_exact_commit
#print axioms green_lane_blocks_protected_path
#print axioms green_lane_blocks_honest_absence_or_waiver
#print axioms green_lane_fails_closed_on_guardrail
#print axioms green_lane_only_c4_low_risk
#print axioms canonical_order_strictly_increasing
#print axioms ring_hierarchy_no_3_cycle
#print axioms contradiction_not_agent_error
#print axioms agent_error_requires_sound_policy
#print axioms airlock_preserves_host_policy
#print axioms overwritable_snapshot_trivializes_invariant
#print axioms rectangular_check_cannot_reject_single_point
#print axioms joint_gate_rejects_bad_pair
#print axioms output_swap_breaks_initial_state_preservation

#eval [
  reprStr (evalPolicyClaim true true true),
  reprStr (evalPolicyClaim false false true),
  reprStr (evalPolicyClaim false true true),
  reprStr (evalPolicyClaim true false true)
]

end TryavartaPolicy
