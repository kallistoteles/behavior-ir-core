import Exact240.Funs

namespace Admission240

open Aeneas Aeneas.Std Result ControlFlow
open behavior_core.semantic.types

abbrev Operand := behavior_core.semantic.types.Type
abbrev Flags := Bool × Bool × Bool
abbrev Iter := core.slice.iter.Iter Operand

def isExact : Operand → Bool
  | .Exact _ => true
  | _ => false

def usesExactComparison : Operand → Bool
  | .Exact _ => true
  | .Nominal n =>
    match n.underlying with
    | .Decimal => n.scale.isSome
    | _ => false
  | _ => false

def usesExactArithmetic : Operand → Bool
  | .Exact _ | .Decimal => true
  | .Nominal n =>
    match n.underlying with
    | .Decimal => true
    | _ => false
  | _ => false

def addOperand (flags : Flags) (operand : Operand) : Flags :=
  (flags.1 || isExact operand,
   flags.2.1 || usesExactComparison operand,
   flags.2.2 || usesExactArithmetic operand)

theorem fold_flags (operands : List Operand) (flags : Flags) :
    operands.foldl addOperand flags =
      (flags.1 || operands.any isExact,
       flags.2.1 || operands.any usesExactComparison,
       flags.2.2 || operands.any usesExactArithmetic) := by
  induction operands generalizing flags with
  | nil => simp
  | cons head tail ih => simp [ih, addOperand, Bool.or_assoc]

private theorem body_match (state : Iter × Flags) :
    exact_op_inner_loop.body state.1 state.2.1 state.2.2.1 state.2.2.2 =
      match state.1.slice.val.drop state.1.i with
      | [] => ok (done state.2)
      | x :: _ => ok (cont ({ state.1 with i := state.1.i + 1 }, addOperand state.2 x)) := by
  obtain ⟨it, flags⟩ := state
  unfold exact_op_inner_loop.body core.slice.iter.IteratorSliceIter.next
  by_cases inside : it.i < it.slice.val.length
  · have fits : it.i < it.slice.len := by simpa using inside
    simp only [dite_eq_left fits, Std.bind_ok, List.drop_eq_getElem_cons inside]
    generalize it.slice.val[it.i] = operand
    cases operand <;> simp [addOperand, isExact, usesExactComparison, usesExactArithmetic]
    case Nominal n =>
      simp only [alloc.sync.Arc.Insts.CoreOpsDerefDeref.deref]
      erw [Std.bind_ok]
      cases h : n.underlying <;>
        simp [Prim.Insts.CoreCmpPartialEqPrim.eq, Prim.read_discriminant]
  · have fits : ¬ it.i < it.slice.len := by simpa using inside
    simp only [dite_eq_right fits, Std.bind_ok, List.drop_eq_nil_of_le (Nat.le_of_not_gt inside)]
    rfl

theorem generated_flags_fold (it : Iter) (initial : Flags) :
    exact_op_inner_loop it initial.1 initial.2.1 initial.2.2
      ⦃ flags => flags = (it.slice.val.drop it.i).foldl addOperand initial ⦄ := by
  unfold exact_op_inner_loop
  let expected := (it.slice.val.drop it.i).foldl addOperand initial
  let invariant (state : Iter × Flags) :=
    (state.1.slice.val.drop state.1.i).foldl addOperand state.2 = expected
  apply loop.spec_decr_nat (fun state : Iter × Flags => state.1.slice.val.length - state.1.i) invariant
  · intro state hState
    obtain ⟨cursor, seen, cmp, arith⟩ := state
    have original : (cursor.slice.val.drop cursor.i).foldl addOperand (seen, cmp, arith) = expected := hState
    have step := body_match (cursor, seen, cmp, arith)
    simp only at step ⊢
    rw [step]
    cases suffix : cursor.slice.val.drop cursor.i with
    | nil =>
      simp only [WP.spec_ok]
      simpa [suffix] using original
    | cons x tail =>
      have inside : cursor.i < cursor.slice.val.length := by
        by_contra impossible
        rw [List.drop_eq_nil_of_le (Nat.le_of_not_gt impossible)] at suffix
        contradiction
      have tailEq : cursor.slice.val.drop (cursor.i + 1) = tail := by
        rw [List.drop_eq_getElem_cons inside] at suffix
        exact (List.cons.inj suffix).2
      simp only [WP.spec_ok]
      constructor
      · change (cursor.slice.val.drop (cursor.i + 1)).foldl addOperand
          (addOperand (seen, cmp, arith) x) = expected
        rw [tailEq]
        simpa [suffix] using original
      · omega
  · rfl

theorem generated_flags (operands : Slice Operand) :
    (do
      let it ← SharedSlice.Insts.CoreIterTraitsCollectIntoIteratorSharedIter.into_iter operands
      exact_op_inner_loop it false false false)
      ⦃ flags => flags =
        (operands.val.any isExact, operands.val.any usesExactComparison,
          operands.val.any usesExactArithmetic) ⦄ := by
  apply WP.spec_bind (core.slice.SharedSlice.into_iter.spec operands)
  intro it repr
  apply WP.spec_mono (generated_flags_fold it (false, false, false))
  intro value hValue
  simpa [repr.1, repr.2, fold_flags] using hValue

#print axioms generated_flags_fold
#print axioms generated_flags

end Admission240
