import Wrapper243.Funs

namespace Admission243

open Aeneas Aeneas.Std Result ControlFlow
open behavior_core.semantic.types

abbrev Operand := behavior_core.semantic.types.Type
abbrev Iter := core.slice.iter.Iter Operand
abbrev Conversions := alloc.vec.Vec Conv

def hasScale : Operand → Bool
  | .Nominal n | .Exact (.Nominal n) => n.scale.isSome
  | _ => false

def conversionFor : Operand → Conv
  | .Int => .ToDecimal
  | _ => .Keep

theorem fixed_tag (operand : Operand) :
    has_exact_scale operand = ok (hasScale operand) := by
  cases operand with
  | Nominal n =>
    change (do
      let payload ← alloc.sync.Arc.Insts.CoreOpsDerefDeref.deref alloc.alloc.Global n
      ok (core.option.Option.is_some payload.scale)) = ok n.scale.isSome
    simp only [alloc.sync.Arc.Insts.CoreOpsDerefDeref.deref]
    erw [Std.bind_ok]; rfl
  | Exact unit =>
    cases unit with
    | Dimensionless => rfl
    | Nominal n =>
      change has_exact_scale (.Nominal n) = ok n.scale.isSome
      change (do
        let payload ← alloc.sync.Arc.Insts.CoreOpsDerefDeref.deref alloc.alloc.Global n
        ok (core.option.Option.is_some payload.scale)) = ok n.scale.isSome
      simp only [alloc.sync.Arc.Insts.CoreOpsDerefDeref.deref]
      erw [Std.bind_ok]; rfl
  | _ => rfl

theorem fixed_scale_scan (operands : Slice Operand) (seen : Bool) (start : Usize) :
    exact_op_loop0 operands seen start
      ⦃ found => found = (seen || (operands.val.drop start.val).any hasScale) ⦄ := by
  unfold exact_op_loop0
  let expected := seen || (operands.val.drop start.val).any hasScale
  let invariant (state : Bool × Usize) :=
    (state.1 || (operands.val.drop state.2.val).any hasScale) = expected
  apply loop.spec_decr_nat (fun (state : Bool × Usize) => operands.val.length - state.2.val) invariant
  · intro state hState
    obtain ⟨prior, index⟩ := state
    cases prior with
    | true =>
      simp only [exact_op_loop0.body, ite_true, WP.spec_ok]
      exact hState
    | false =>
      by_cases inside : index < operands.len
      · have atOperand : index.val < operands.val.length := by scalar_tac
        have fits : index.val + (1#usize).val ≤ Usize.max := by scalar_tac
        simp only [exact_op_loop0.body, Bool.false_eq_true, ite_false, ite_eq_left inside]
        apply WP.spec_bind (Slice.index_usize_spec operands index atOperand)
        intro operand hOperand
        rw [fixed_tag]
        erw [Std.bind_ok]
        apply WP.spec_bind (Usize.add_spec fits)
        intro next hNext
        simp only [WP.spec_ok]
        have nextValue : next.val = index.val + 1 := by simpa using hNext
        constructor
        · change (hasScale operand || (operands.val.drop next.val).any hasScale) = expected
          have previous : (operands.val.drop index.val).any hasScale = expected := by
            simpa [invariant] using hState
          rw [List.drop_eq_getElem_cons atOperand, List.any_cons, ← hOperand] at previous
          simpa [nextValue] using previous
        · omega
      · have past : operands.val.length ≤ index.val := by scalar_tac
        simp only [exact_op_loop0.body, Bool.false_eq_true, ite_false, ite_eq_right inside, WP.spec_ok]
        have previous : (operands.val.drop index.val).any hasScale = expected := hState
        rw [List.drop_eq_nil_of_le past] at previous
        exact previous
  · rfl

private theorem conversion_step {β : Type} (operand : Operand) (conversions : Conversions)
    (next : Conversions → Result β) :
    Std.bind (is_plain_int operand) (fun integer =>
      Std.bind (if integer = true then ok Conv.ToDecimal else ok Conv.Keep) (fun conversion =>
        Std.bind (alloc.vec.Vec.push conversions conversion) next)) =
      Std.bind (alloc.vec.Vec.push conversions (conversionFor operand)) next := by
  cases operand <;> simp [is_plain_int, conversionFor]

private theorem lift_body_continue (cursor : Iter) (conversions : Conversions)
    (inside : cursor.i < cursor.slice.val.length) :
    exact_op_loop1.body cursor conversions =
      (do
        let lifted ← alloc.vec.Vec.push conversions (conversionFor cursor.slice.val[cursor.i])
        ok (ControlFlow.cont ({ cursor with i := cursor.i + 1 }, lifted))) := by
  let operand := cursor.slice.val[cursor.i]
  have fits : cursor.i < cursor.slice.len := by simpa using inside
  have indexed : cursor.slice[cursor.i]'fits = operand := rfl
  have next :
      core.slice.iter.IteratorSliceIter.next cursor =
        ok (some operand, { cursor with i := cursor.i + 1 }) := by
    unfold core.slice.iter.IteratorSliceIter.next
    rw [dite_eq_left fits, indexed]
  unfold exact_op_loop1.body
  rw [next]
  erw [Std.bind_ok]
  change Std.bind (is_plain_int operand) (fun integer =>
    Std.bind (if integer = true then ok Conv.ToDecimal else ok Conv.Keep) (fun conversion =>
      Std.bind (alloc.vec.Vec.push conversions conversion) (fun lifted =>
        ok (ControlFlow.cont ({ cursor with i := cursor.i + 1 }, lifted))))) = _
  exact conversion_step operand conversions _

theorem lift_scan (it : Iter) (initial : Conversions)
    (room : initial.val.length + (it.slice.val.drop it.i).length ≤ Usize.max) :
    exact_op_loop1 it initial
      ⦃ output => output.val = initial.val ++ (it.slice.val.drop it.i).map conversionFor ⦄ := by
  unfold exact_op_loop1
  let expected := initial.val ++ (it.slice.val.drop it.i).map conversionFor
  let invariant (state : Iter × Conversions) :=
    state.2.val ++ (state.1.slice.val.drop state.1.i).map conversionFor = expected
  apply loop.spec_decr_nat (fun (state : Iter × Conversions) => state.1.slice.val.length - state.1.i) invariant
  · intro state hState
    obtain ⟨cursor, conversions⟩ := state
    have old : conversions.val ++ (cursor.slice.val.drop cursor.i).map conversionFor = expected := hState
    by_cases inside : cursor.i < cursor.slice.val.length
    · have step := lift_body_continue cursor conversions inside
      simp only at step ⊢
      rw [step]
      have write : conversions.val.length < Usize.max := by
        have lengths := congrArg List.length old
        simp only [List.length_append, List.length_map, List.length_drop, expected] at lengths
        simp only [List.length_drop] at room
        omega
      apply WP.spec_bind (alloc.vec.Vec.push_spec conversions
        (conversionFor cursor.slice.val[cursor.i]) write)
      intro next hNext
      simp only [WP.spec_ok]
      constructor
      · change next.val ++ (cursor.slice.val.drop (cursor.i + 1)).map conversionFor = expected
        rw [hNext, List.append_assoc]
        have suffix := List.drop_eq_getElem_cons inside
        rw [suffix, List.map_cons] at old
        exact old
      · omega
    · have fits : ¬ cursor.i < cursor.slice.len := by simpa using inside
      unfold exact_op_loop1.body core.slice.iter.IteratorSliceIter.next
      simp only [dite_eq_right fits, Std.bind_ok]
      apply (WP.spec_ok (done conversions)).mpr
      rw [List.drop_eq_nil_of_le (Nat.le_of_not_gt inside)] at old
      simpa [expected] using old
  · rfl

#print axioms fixed_tag
#print axioms fixed_scale_scan
#print axioms lift_scan

end Admission243
