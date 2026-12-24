/-
  TryavartaPolicy.lean — Independent Lean 4 Core Specification (ADR-0017 / REQ-024)

  Standalone formal model (zero Mathlib dependency) proving:
  1. UGT + CAPA lifecycle invariants across arbitrary-length event sequences (List UgtEvent)
  2. Honest-absence preservation on reopen-in-place and CI failures (UGT-TRV-021)
  3. Non-defect signal_source DRE denominator isolation across arbitrary UGT record lists
  4. PAC-2026 non-compensating gate algebra over arbitrary CheckOutcome lists
  5. Uniqueness / determinism theorem (Fowler 1/3 dual-behavior witness prevention)
  6. Deliberate incomplete-spec counterexample demonstrating Fowler 1/3 ambiguity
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

-- 4. Fowler 1/3 Counterexample: Deleting the cannotVerify rule admits two distinct behaviors!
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

-- Differential evaluation helper for Python Experiment C
#eval [
  evalGate [.pass, .pass],
  evalGate [.pass, .cannotVerify],
  evalGate [.pass, .fail, .cannotVerify]
]

#print axioms promoted_after_arbitrary_events
#print axioms non_defect_preserves_dre_counts
#print axioms gate_verdict_unique
#print axioms incomplete_spec_admits_divergent_behaviors

end TryavartaPolicy
