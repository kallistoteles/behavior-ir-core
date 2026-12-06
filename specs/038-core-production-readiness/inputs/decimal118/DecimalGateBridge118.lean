module
public import DecimalCoefficientModel117
public import DecimalSourceRules115

@[expose] public section

open Aeneas Aeneas.Std Result

namespace DecimalGateBridge118

/-- Zero has no significant digits. A positive magnitude with (n+1)
significant digits lies between consecutive powers of ten. -/
def Width (magnitude : Nat) : Nat → Prop
  | 0 => magnitude = 0
  | n + 1 => 10 ^ n ≤ magnitude ∧ magnitude < 10 ^ (n + 1)

private theorem push_width (m n d : Nat) (hw : Width m n) (hd : d < 10) :
    Width (m * 10 + d) (n + if n = 0 ∧ d = 0 then 0 else 1) := by
  cases n with
  | zero =>
    change m = 0 at hw
    subst m
    by_cases hz : d = 0
    · simp [Width, hz]
    · simp [Width, hz]
      omega
  | succ n =>
    change 10 ^ n ≤ m ∧ m < 10 ^ (n + 1) at hw
    have hl := hw.1
    have hu := hw.2
    simp only [Nat.succ_ne_zero, false_and, ite_false]
    change 10 ^ (n + 1) ≤ m * 10 + d ∧ m * 10 + d < 10 ^ (n + 1 + 1)
    rw [show (10 : Nat) ^ (n + 1 + 1) = 10 ^ (n + 1) * 10 from Nat.pow_succ 10 (n + 1)]
    constructor
    · rw [Nat.pow_succ]
      omega
    · omega

private theorem below_limit (m n : Nat) (hw : Width m n) :
    m < 10 ^ 28 ↔ n ≤ 28 := by
  cases n with
  | zero =>
    change m = 0 at hw
    subst m
    decide
  | succ n =>
    change 10 ^ n ≤ m ∧ m < 10 ^ (n + 1) at hw
    constructor
    · intro hm
      by_contra hn
      have hp : (10 : Nat) ^ 28 ≤ 10 ^ n :=
        Nat.pow_le_pow_right (by decide) (by omega)
      exact (Nat.not_lt_of_ge (hp.trans hw.1)) hm
    · intro hn
      have hp : (10 : Nat) ^ (n + 1) ≤ 10 ^ 28 :=
        Nat.pow_le_pow_right (by decide) hn
      exact hw.2.trans_le hp

abbrev Coefficient := DecimalCoefficientModel117.State
abbrev Lexical := DecimalStep114.State

structure Related (value : Coefficient) (lexical : Lexical) : Prop where
  width : Width value.magnitude lexical.significant
  scale : value.scale = lexical.fractional
  afterPoint : value.afterPoint = lexical.afterPoint
  lastDigit : value.lastDigit = lexical.lastDigit

def RelatedStep : Option Coefficient → Option Lexical → Prop
  | some value, some lexical => Related value lexical
  | none, none => True
  | _, _ => False

theorem advance_related (v : Coefficient) (s : Lexical) (b : Nat) (h : Related v s) :
    RelatedStep (DecimalCoefficientModel117.modelAdvance v b) (DecimalStep114.advance s b) := by
  by_cases hd : 48 ≤ b ∧ b ≤ 57
  · have hd0 : b - 48 = 0 ↔ b = 48 := by omega
    have hw := push_width v.magnitude s.significant (b - 48) h.width (by omega)
    simp only [hd0] at hw
    have hg := below_limit _ _ hw
    simp only [DecimalCoefficientModel117.modelAdvance, DecimalStep114.advance, ite_eq_left hd,
      h.afterPoint, h.scale, hg]
    by_cases bounded : (s.significant + (if s.significant = 0 ∧ b = 48 then 0 else 1)) ≤ 28 ∧
        (s.fractional + (if s.afterPoint then 1 else 0)) ≤ 28
    · simp only [ite_eq_left bounded, RelatedStep]
      exact ⟨hw, rfl, rfl, rfl⟩
    · simp only [ite_eq_right bounded, RelatedStep]
  · simp only [DecimalCoefficientModel117.modelAdvance, DecimalStep114.advance, ite_eq_right hd,
      h.afterPoint, h.lastDigit]
    split
    · exact ⟨h.width, h.scale, rfl, rfl⟩
    · trivial

theorem scan_accepts (negative : Bool) (v : Coefficient) (s : Lexical) (xs : List U8)
    (h : Related v s) :
    (DecimalCoefficientModel117.modelScan negative v xs).isSome = DecimalStep114.scan s xs := by
  induction xs generalizing v s with
  | nil =>
    simp only [DecimalCoefficientModel117.modelScan, DecimalStep114.scan, h.lastDigit]
    cases s.lastDigit <;> rfl
  | cons b rest ih =>
    have step := advance_related v s b.val h
    cases hv : DecimalCoefficientModel117.modelAdvance v b.val <;>
      cases hs : DecimalStep114.advance s b.val <;>
      simp only [hv, hs, RelatedStep] at step
    · simp [DecimalCoefficientModel117.modelScan, DecimalStep114.scan, hv, hs]
    · simpa [DecimalCoefficientModel117.modelScan, DecimalStep114.scan, hv, hs] using ih _ _ step

theorem parse_accepts (xs : List U8) :
    (DecimalCoefficientModel117.parseModel xs).isSome = DecimalStep114.accepts xs := by
  have zero : Related ⟨0, 0, false, false⟩ ⟨0, 0, false, false⟩ :=
    ⟨rfl, rfl, rfl, rfl⟩
  cases xs with
  | nil => rfl
  | cons b rest =>
    by_cases h : b.val = 45
    · simpa only [DecimalCoefficientModel117.parseModel, DecimalStep114.accepts,
        DecimalStep114.unsignedBytes, ite_eq_left h] using scan_accepts true _ _ rest zero
    · simpa only [DecimalCoefficientModel117.parseModel, DecimalStep114.accepts,
        DecimalStep114.unsignedBytes, ite_eq_right h] using scan_accepts false _ _ (b :: rest) zero

theorem parse_legacy_gate (xs : List U8) :
    (DecimalCoefficientModel117.parseModel xs).isSome = true ↔ DecimalLegacy115.legacyGate xs := by
  rw [parse_accepts]
  exact DecimalLegacy115.accepts_legacy xs

/-- Exact gate equivalence for every represented Unicode scalar string. -/
theorem text_source_gate (text : Str) (cs : List Char) (h : text.val = DecimalScalar115.encoding cs) :
    ∃ r, decimal_coefficient.parse_coefficient text = ok r ∧
      (r.isSome = true ↔ DecimalSourceRules115.sourceGate cs) := by
  obtain ⟨r, hr, hm⟩ := DecimalCoefficientModel117.text_exact text
  refine ⟨r, hr, ?_⟩
  have hp := congrArg Option.isSome hm
  simp only [Option.isSome_map] at hp
  rw [hp, h, parse_legacy_gate, DecimalScalar115.gate_encoding, DecimalSourceRules115.charGate_exact]

#print axioms DecimalGateBridge118.parse_legacy_gate
#print axioms DecimalGateBridge118.text_source_gate

end DecimalGateBridge118
