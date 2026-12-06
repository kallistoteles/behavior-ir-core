module
public import DecimalDecoderBounds122

@[expose] public section

open Aeneas Aeneas.Std

namespace DecimalExactModes123

open DecimalMagnitude117 (accumulate AllDigits)
open DecimalDecoderBounds122 (wideThreshold prefix_bound narrow_update_safe short_path_safe
  scale_can_continue source_bounds)
open DecimalLegacy115 (Digits legacyGate legacyBody splitPoint)
open DecimalPayload119 (digitValue sourceParts)

structure State where
  magnitude : Nat
  scale : Nat
  wide : Bool

/-- Arithmetic and continuation checks of the exact-mode digit handlers.
The input carries one already classified decimal digit. -/
def digitStep (big point next : Bool) (s : State) (digit : Nat) : Option State :=
  let m := s.magnitude * 10 + digit
  let scale := if s.wide then s.scale + (if point then 1 else 0)
    else if point then s.scale + 1 else 0
  if m < (if s.wide then 2^96 else 2^64) then
    if next = true ∧ point = true ∧ (s.wide || big) = true ∧ 28 ≤ scale then none
    else some ⟨m, scale, s.wide || (big && next && decide (wideThreshold ≤ m))⟩
  else none

/-- `after` says whether the integer group is followed by a decimal point. -/
def runGroup (big point after : Bool) (s : State) : List Nat → Option State
  | [] => some s
  | digit :: rest =>
    match digitStep big point (after || !rest.isEmpty) s digit with
    | none => none
    | some next => runGroup big point after next rest

private theorem accumulate_ge (start : Nat) (digits : List Nat) :
    start ≤ accumulate start digits := by
  induction digits generalizing start with
  | nil => exact Nat.le_refl _
  | cons d rest ih => exact Nat.le_trans (show start ≤ start * 10 + d by omega) (ih _)

private theorem accumulate_append (start : Nat) (left right : List Nat) :
    accumulate start (left ++ right) = accumulate (accumulate start left) right := by
  induction left generalizing start with
  | nil => rfl
  | cons d left ih => exact ih _

structure GroupInvariant (big point after : Bool) (s : State) (digits : List Nat) : Prop where
  decimalDigits : AllDigits digits
  totalBound : accumulate s.magnitude digits < 10^28
  shortBound : big = false → accumulate s.magnitude digits < 2^64
  wideIsLong : s.wide = true → big = true
  nextNarrow : (after || !digits.isEmpty) = true → s.wide = false → big = true →
    s.magnitude < wideThreshold
  wholeScale : point = false → s.scale = 0
  finalScale : s.scale + (if point then digits.length else 0) ≤ 28
  fractionalLast : point = true → after = false

private theorem digit_progress (big point after : Bool) (s : State) (digit : Nat)
    (rest : List Nat) (inv : GroupInvariant big point after s (digit :: rest)) :
    ∃ t, digitStep big point (after || !rest.isEmpty) s digit = some t ∧
      t.magnitude = s.magnitude * 10 + digit ∧
      t.scale = s.scale + (if point then 1 else 0) ∧
      GroupInvariant big point after t rest := by
  let m := s.magnitude * 10 + digit
  let f := s.scale + (if point then 1 else 0)
  let future := after || !rest.isEmpty
  let wide := s.wide || (big && future && decide (wideThreshold ≤ m))
  let t : State := ⟨m,f,wide⟩
  have final : accumulate m rest < 10^28 := inv.totalBound
  have bound : m < (if s.wide then 2^96 else 2^64) := by
    cases hw : s.wide with
    | false =>
      simp only [Bool.false_eq_true, ite_false]
      cases hb : big with
      | false =>
        exact lt_of_le_of_lt (accumulate_ge _ _) (inv.shortBound hb)
      | true =>
        exact narrow_update_safe _ _
          (inv.nextNarrow (by simp) hw hb) (inv.decimalDigits _ (List.mem_cons_self ..))
    | true =>
      simp only [ite_true]
      exact lt_trans (lt_of_le_of_lt (accumulate_ge _ _) final) (by decide)
  have fstep : (if s.wide then s.scale + (if point then 1 else 0)
      else if point then s.scale + 1 else 0) = f := by
    cases hw : s.wide
    · cases hp : point
      · simp [hp, f, inv.wholeScale hp]
      · simp [hp, f]
    · simp [f]
  have finalScale : f + (if point then rest.length else 0) ≤ 28 := by
    have old := inv.finalScale
    cases point <;> simp [f] at old ⊢
    · exact old
    · omega
  have continues : ¬ ((after || !rest.isEmpty) = true ∧ point = true ∧
      (s.wide || big) = true ∧ 28 ≤ f) := by
    change ¬ (future = true ∧ point = true ∧ (s.wide || big) = true ∧ 28 ≤ f)
    rintro ⟨hf,hp,_,hlt⟩
    have hafter := inv.fractionalLast hp
    have hrest : ¬ rest = [] := by
      intro h
      simp [future, hafter, h] at hf
    have hpositive : 0 < rest.length := List.length_pos_iff.mpr hrest
    simp [hp] at finalScale
    exact (Nat.not_lt_of_ge hlt) (scale_can_continue _ _ finalScale hpositive)
  refine ⟨t, ?_, rfl, rfl, ?_⟩
  · simp only [digitStep, fstep, ← show m = s.magnitude * 10 + digit from rfl,
      ite_eq_left bound, ite_eq_right continues]
    rfl
  · refine ⟨?_, final, ?_, ?_, ?_, ?_, finalScale, inv.fractionalLast⟩
    · intro d hd
      exact inv.decimalDigits d (List.mem_cons_of_mem _ hd)
    · exact inv.shortBound
    · intro hw
      change wide = true at hw
      cases hb : big with
      | false =>
        simp [wide, hb] at hw
        have impossible := inv.wideIsLong hw
        simp [hb] at impossible
      | true => rfl
    · intro hf hw hb
      change wide = false at hw
      by_contra hn
      have hh : wideThreshold ≤ m := Nat.le_of_not_gt hn
      simp [wide, future, hf, hb, hh] at hw
    · intro hp
      simp [t, f, hp, inv.wholeScale hp]

/-- Every check along a digit group succeeds under the declared prefix and final bounds. -/
theorem run_group_exact (big point after : Bool) (s : State) (digits : List Nat)
    (inv : GroupInvariant big point after s digits) :
    ∃ t, runGroup big point after s digits = some t ∧
      t.magnitude = accumulate s.magnitude digits ∧
      t.scale = s.scale + (if point then digits.length else 0) ∧
      (t.wide = true → big = true) ∧
      (after = true → t.wide = false → big = true → t.magnitude < wideThreshold) := by
  induction digits generalizing s with
  | nil =>
    refine ⟨s,rfl,rfl,?_,inv.wideIsLong,?_⟩
    · cases point <;> rfl
    · intro ha
      exact inv.nextNarrow (by simp [ha])
  | cons digit rest ih =>
    obtain ⟨t,hstep,hm,hf,ht⟩ := digit_progress big point after s digit rest inv
    obtain ⟨u,hu,um,uf,uw,un⟩ := ih t ht
    refine ⟨u,?_,?_,?_,uw,un⟩
    · simpa only [runGroup,hstep] using hu
    · simpa only [hm,accumulate] using um
    · rw [uf,hf]
      cases point <;> simp [Nat.add_comm, Nat.add_left_comm]

/-- Exact-mode accumulator on the already admitted decimal grammar. The boundary
between nonempty integer and fractional groups is the single decimal point. -/
def parseModes (bytes : List U8) : Option (Nat × Nat × Bool) :=
  let (whole, frac) := splitPoint (DecimalStep114.unsignedBytes bytes)
  let big := decide (18 ≤ bytes.length)
  do
    let s ← runGroup big false frac.isSome ⟨0,0,false⟩ (whole.map digitValue)
    let t ← runGroup big true false s ((frac.getD []).map digitValue)
    some (t.magnitude, t.scale, bytes.head?.any (fun b => b.val == 45))

private theorem body_of_gate (bytes : List U8) (h : legacyGate bytes) :
    legacyBody (DecimalStep114.unsignedBytes bytes) := by
  cases bytes with
  | nil => exact h
  | cons b rest =>
    by_cases hm : b.val = 45
    · simpa [legacyGate, DecimalStep114.unsignedBytes, hm] using h
    · have hn : (b.val == 45) = false := beq_eq_false_iff_ne.mpr hm
      simpa [legacyGate, DecimalStep114.unsignedBytes, hm, hn] using h

private theorem to_digits (xs : List U8) (h : Digits xs) : AllDigits (xs.map digitValue) := by
  intro d hd
  obtain ⟨b,hb,rfl⟩ := List.mem_map.mp hd
  have bDigit := h b hb
  unfold DecimalLegacy115.IsDigit at bDigit
  unfold digitValue
  omega

private theorem unsigned_length (bytes : List U8) :
    (DecimalStep114.unsignedBytes bytes).length ≤ bytes.length := by
  cases bytes with
  | nil => rfl
  | cons b rest =>
    by_cases h : b.val = 45 <;> simp [DecimalStep114.unsignedBytes,h]

private theorem split_length (bytes : List U8) :
    (splitPoint bytes).1.length + ((splitPoint bytes).2.getD []).length ≤ bytes.length := by
  induction bytes with
  | nil => rfl
  | cons b rest ih =>
    by_cases dot : b.val = 46
    · simp [splitPoint,dot]
    · cases hr : splitPoint rest
      simp [splitPoint,dot,hr] at ih ⊢
      omega

/-- On every input admitted by the original gate the exact-mode control model
reaches the constructor with the independent coefficient, scale and sign. -/
theorem admitted_modes_exact (bytes : List U8) (h : legacyGate bytes) :
    parseModes bytes = some (sourceParts bytes) := by
  have body := body_of_gate bytes h
  have ⟨magnitudeLimit,scaleLimit⟩ := source_bounds bytes h
  cases hsplit : splitPoint (DecimalStep114.unsignedBytes bytes) with
  | mk whole frac =>
    simp only [legacyBody,hsplit] at body
    let signed := bytes.head?.any (fun b => b.val == 45)
    let big := decide (18 ≤ bytes.length)
    let left := whole.map digitValue
    let right := (frac.getD []).map digitValue
    have leftDigits : AllDigits left := to_digits _ body.1.2
    have fractionalDigits : Digits (frac.getD []) := by
      cases frac with
      | none => simp [Digits]
      | some ds => exact body.2.1.2
    have rightDigits : AllDigits right := to_digits _ fractionalDigits
    have allDigits : AllDigits (left ++ right) := by
      intro d hd
      rcases List.mem_append.mp hd with hl | hr
      · exact leftDigits _ hl
      · exact rightDigits _ hr
    have full : accumulate 0 (left ++ right) < 10^28 := by
      simpa only [sourceParts,hsplit,List.map_append] using magnitudeLimit
    have scale : right.length ≤ 28 := by
      simpa only [sourceParts,hsplit,List.length_map,right] using scaleLimit
    have totalLength : (left ++ right).length ≤ bytes.length := by
      have hb := (split_length (DecimalStep114.unsignedBytes bytes)).trans (unsigned_length bytes)
      simpa only [hsplit,List.length_append,List.length_map,left,right] using hb
    have shortAll : big = false → accumulate 0 (left ++ right) < 2^64 := by
      intro hb
      have hlt : bytes.length < 18 := by
        have hnot : ¬ 18 ≤ bytes.length := by simpa [big] using hb
        omega
      exact DecimalMagnitude117.short_legacy_range _ allDigits (by omega)
    have leftInv : GroupInvariant big false frac.isSome ⟨0,0,false⟩ left := by
      refine ⟨leftDigits,prefix_bound left right _ full,?_,by simp,?_,by simp,by simp,by simp⟩
      · intro hb
        exact prefix_bound left right _ (shortAll hb)
      · intros
        decide
    obtain ⟨s,hl,sm,sf,sw,sn⟩ := run_group_exact big false frac.isSome ⟨0,0,false⟩ left leftInv
    have sScale : s.scale = 0 := by simpa using sf
    have rightInv : GroupInvariant big true false s right := by
      refine ⟨rightDigits,?_,?_,sw,?_,by simp,?_,by simp⟩
      · rw [sm,← accumulate_append]
        exact full
      · intro hb
        rw [sm,← accumulate_append]
        exact shortAll hb
      · intro hn
        have isSome : frac.isSome = true := by
          cases frac with
          | none => simp [right] at hn
          | some ds => rfl
        exact sn isSome
      · simpa [sScale] using scale
    obtain ⟨t,hr,tm,tf,_,_⟩ := run_group_exact big true false s right rightInv
    have mag : t.magnitude = accumulate 0 (left ++ right) := by
      rw [tm,sm,← accumulate_append]
    have units : t.scale = right.length := by
      simp [tf,sScale]
    change parseModes bytes = some (sourceParts bytes)
    simp only [sourceParts, parseModes, hsplit, List.map_append]
    change (do
      let intRun ← runGroup big false frac.isSome ⟨0,0,false⟩ left
      let fracRun ← runGroup big true false intRun right
      some (fracRun.magnitude, fracRun.scale, signed)) =
        some (accumulate 0 (left ++ right), (frac.getD []).length, signed)
    rw [hl]
    change (do
      let fracRun ← runGroup big true false s right
      some (fracRun.magnitude, fracRun.scale, signed)) =
        some (accumulate 0 (left ++ right), (frac.getD []).length, signed)
    rw [hr]
    change some (t.magnitude, t.scale, signed) =
      some (accumulate 0 (left ++ right), (frac.getD []).length, signed)
    simp only [mag, units, right, List.length_map]

#print axioms DecimalExactModes123.run_group_exact
#print axioms DecimalExactModes123.admitted_modes_exact

end DecimalExactModes123
