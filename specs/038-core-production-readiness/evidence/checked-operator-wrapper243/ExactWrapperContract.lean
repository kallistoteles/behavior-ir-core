import ExactWrapperScan

namespace Admission243

open Aeneas Aeneas.Std Result ControlFlow
open behavior_core.semantic.types

abbrev TypedOutcome := core.result.Result (Operand × Conversions) TypeCode

def lifts : OpSig → Bool
  | .Cmp _ | .Arith _ => true
  | _ => false

def expectedWrapper (sig : OpSig) (operands : List Operand) (raw observed : Option TypedOutcome) : Prop :=
  match raw with
  | some (.Ok (result, _)) =>
    if lifts sig && Bool.not (operands.any hasScale) then
      ∃ replacement : Conversions,
        observed = some (.Ok (result, replacement)) ∧ replacement.val = operands.map conversionFor
    else observed = raw
  | _ => observed = raw

private def completeSuccess (sig : OpSig) (operands : Slice Operand)
    (result : Operand) (original : Conversions) : Result (Option TypedOutcome) := do
  if lifts sig then
    let fixed ← exact_op_loop0 operands false 0#usize
    if fixed then
      ok (some (.Ok (result, original)))
    else
      let buffer := alloc.vec.Vec.with_capacity Conv operands.len
      let it ← SharedSlice.Insts.CoreIterTraitsCollectIntoIteratorSharedIter.into_iter operands
      let replacement ← exact_op_loop1 it buffer
      ok (some (.Ok (result, replacement)))
  else ok (some (.Ok (result, original)))

private def finishWrapper (sig : OpSig) (operands : Slice Operand)
    (raw : Option TypedOutcome) : Result (Option TypedOutcome) :=
  match raw with
  | some (.Ok (result, original)) => completeSuccess sig operands result original
  | _ => ok raw

private theorem split_inner_result (sig : OpSig) (operands : Slice Operand) (raw : Option TypedOutcome)
    (inner : exact_op_inner sig operands = ok raw) :
    exact_op sig operands = finishWrapper sig operands raw := by
  unfold exact_op
  rw [inner]
  erw [Std.bind_ok]
  unfold finishWrapper
  cases raw with
  | none => rfl
  | some innerResult =>
    cases innerResult with
    | Err code => rfl
    | Ok value =>
      obtain ⟨result, original⟩ := value
      cases sig <;> simp only [completeSuccess, lifts, Std.bind_ok] <;> rfl

theorem generated_wrapper (sig : OpSig) (operands : Slice Operand) (raw : Option TypedOutcome)
    (inner : exact_op_inner sig operands = ok raw) :
    exact_op sig operands ⦃ observed => expectedWrapper sig operands.val raw observed ⦄ := by
  rw [split_inner_result sig operands raw inner]
  unfold finishWrapper
  cases raw with
  | none => simp [expectedWrapper, WP.spec_ok]
  | some innerResult =>
    cases innerResult with
    | Err code => simp [expectedWrapper, WP.spec_ok]
    | Ok value =>
      obtain ⟨result, original⟩ := value
      unfold completeSuccess
      cases mode : lifts sig with
      | false => simp [mode, WP.spec_ok, expectedWrapper]
      | true =>
        simp only [ite_true]
        apply WP.spec_bind (fixed_scale_scan operands false 0#usize)
        intro fixed hFixed
        have fixedEq : fixed = operands.val.any hasScale := by simpa using hFixed
        cases hasOne : operands.val.any hasScale with
        | true =>
          have h : fixed = true := fixedEq.trans hasOne
          simp [h, mode, hasOne, WP.spec_ok, expectedWrapper]
        | false =>
          have h : fixed = false := fixedEq.trans hasOne
          simp only [h, Bool.false_eq_true, ite_false]
          apply WP.spec_bind (core.slice.SharedSlice.into_iter.spec operands)
          intro it repr
          let buffer := alloc.vec.Vec.with_capacity Conv operands.len
          have empty : buffer.val = [] := rfl
          have bound : buffer.val.length + (it.slice.val.drop it.i).length ≤ Usize.max := by
            rw [empty, repr.1, repr.2]
            simp only [List.length_nil, Nat.zero_add, List.drop_zero]
            scalar_tac
          apply WP.spec_bind (lift_scan it buffer bound)
          intro replacement content
          simp only [WP.spec_ok, expectedWrapper, mode, hasOne, Bool.not_false, Bool.and_self,
            ite_true]
          exact ⟨replacement, rfl, by simpa [empty, repr.1, repr.2] using content⟩

#print axioms generated_wrapper

end Admission243
