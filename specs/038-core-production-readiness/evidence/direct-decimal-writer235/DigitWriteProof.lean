import Format235.Funs
import AsciiHelpers101Support

open Aeneas Aeneas.Std Result ControlFlow Error

namespace Admission235

def DecimalDigits (digits : Slice U8) : Prop :=
  ∀ offset (inside : offset < digits.val.length), (digits.val[offset]'inside).val < 10

def digitAt (digits : Slice U8) (offset : Nat) : U8 :=
  digits.val[offset]?.getD 0#u8

def emitted (digits : Slice U8) (scale current : Nat) : List Char :=
  let digit := Char.ofNat (48 + (digitAt digits (current - 1)).val)
  if current = scale then ['.', digit] else [digit]

def renderTail (digits : Slice U8) (scale least : Nat) : Nat → List Char
  | 0 => []
  | next + 1 =>
    if least < next + 1 then
      emitted digits scale (next + 1) ++ renderTail digits scale least next
    else []

private theorem lookup_char (digit : U8) (index : Usize)
    (indexValue : index.val = digit.val) (bound : digit.val < 10) :
    Array.index_usize behavior_core.exact.write_decimal_digits.DECIMAL index
      ⦃ char => char = Char.ofNat (48 + digit.val) ⦄ := by
  let alphabet := behavior_core.exact.write_decimal_digits.DECIMAL
  have len : alphabet.length = 10 := by simp [alphabet, behavior_core.exact.write_decimal_digits.DECIMAL]
  have inside : index.val < alphabet.length := by omega
  apply WP.spec_mono (Array.index_usize_spec alphabet index inside)
  intro char value
  have table : ∀ i : Fin 10,
      ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9'][i.val]? =
        some (Char.ofNat (48 + i.val)) := by decide
  have lookup : alphabet.val[index.val]? = some (Char.ofNat (48 + index.val)) := by
    simpa [alphabet, behavior_core.exact.write_decimal_digits.DECIMAL] using table ⟨index.val, by omega⟩
  rw [List.getElem?_eq_getElem (by simpa using inside), ← value] at lookup
  exact Option.some.inj (indexValue ▸ lookup)

private theorem body_emit (digits : Slice U8) (scale least current : Usize) (text : String)
    (valid : DecimalDigits digits) (running : least < current) :
    behavior_core.exact.write_decimal_digits_loop1.body digits scale least current text ⦃ r =>
      match r with
      | .done _ => False
      | .cont (next, written) => next.val + 1 = current.val ∧
          written.toList = text.toList ++ emitted digits scale.val current.val ⦄ := by
  unfold behavior_core.exact.write_decimal_digits_loop1.body
  simp only [ite_eq_left running]
  have initial : (if current = scale then alloc.string.String.push text '.' else ok text) =
      ok (if current = scale then text.push '.' else text) := by
    split <;> simp [alloc.string.String.push]
  rw [initial]
  erw [Std.bind_ok]
  have below : (1#usize).val ≤ current.val := by scalar_tac
  apply WP.spec_bind (Usize.sub_spec below)
  intro next subtraction
  have step : next.val = current.val - 1 := by simpa using subtraction.1
  have equalStep : next.val + 1 = current.val := by scalar_tac
  have readValue :
      (if next < Slice.len digits then Slice.index_usize digits next else ok 0#u8) =
        ok (digitAt digits next.val) := by
    by_cases inside : next < Slice.len digits
    · simp only [ite_eq_left inside, digitAt]
      have idx : next.val < digits.val.length := by scalar_tac
      rw [List.getElem?_eq_getElem idx]
      apply AsciiHelpers101.eq_ok_of_spec
      exact Slice.index_usize_spec digits next idx
    · simp only [ite_eq_right inside, digitAt]
      have none : digits.val[next.val]? = none := by simp; scalar_tac
      simp [none]
  rw [readValue]
  erw [Std.bind_ok]
  have bound : (digitAt digits next.val).val < 10 := by
    by_cases inside : next.val < digits.val.length
    · simpa [digitAt, List.getElem?_eq_getElem inside] using valid next.val inside
    · have none : digits.val[next.val]? = none := by simp; omega
      simp [digitAt, none]
  have fitsWord : (digitAt digits next.val).val ≤ UScalar.max .Usize := by scalar_tac
  apply WP.spec_bind (UScalar.cast_inBounds_spec .Usize (digitAt digits next.val) fitsWord)
  intro index indexValue
  apply WP.spec_bind (lookup_char (digitAt digits next.val) index indexValue bound)
  intro char value
  subst char
  simp only [alloc.string.String.push]
  erw [Std.bind_ok]
  apply (WP.spec_ok (cont (next, _))).mpr
  refine ⟨equalStep, ?_⟩
  have relation : current = scale ↔ current.val = scale.val :=
    ⟨congrArg UScalar.val, UScalar.eq_of_val_eq⟩
  by_cases boundary : current = scale
  · have boundaryNat := relation.mp boundary
    have atScale : next.val = scale.val - 1 := by omega
    simp [boundary, emitted, atScale, String.toList_push, List.append_assoc]
  · have boundaryNat : current.val ≠ scale.val := fun h => boundary (relation.mpr h)
    simp [boundary, emitted, boundaryNat, ← step, String.toList_push]

theorem generated_writer (digits : Slice U8) (scale least cursor : Usize) (initial : String)
    (valid : DecimalDigits digits) :
    behavior_core.exact.write_decimal_digits_loop1 digits scale least cursor initial ⦃ text =>
      text.toList = initial.toList ++ renderTail digits scale.val least.val cursor.val ⦄ := by
  unfold behavior_core.exact.write_decimal_digits_loop1
  let expected := initial.toList ++ renderTail digits scale.val least.val cursor.val
  let invariant (state : Usize × String) :=
    state.2.toList ++ renderTail digits scale.val least.val state.1.val = expected
  apply loop.spec_decr_nat (fun (state : Usize × String) => state.1.val) invariant
  · intro state hState
    obtain ⟨remaining, text⟩ := state
    by_cases running : least < remaining
    · apply WP.spec_mono (body_emit digits scale least remaining text valid running)
      intro step relation
      cases step with
      | done value => exact False.elim relation
      | cont state =>
        obtain ⟨next, written⟩ := state
        have positive : least.val < remaining.val := by scalar_tac
        have decrease : next.val < remaining.val := by omega
        refine ⟨?_, decrease⟩
        unfold invariant at hState ⊢
        simp only at hState ⊢
        rw [relation.2, List.append_assoc]
        have identity : renderTail digits scale.val least.val remaining.val =
            emitted digits scale.val remaining.val ++ renderTail digits scale.val least.val next.val := by
          have nextPos : least.val < next.val + 1 := by omega
          rw [← relation.1]
          simp only [renderTail, ite_eq_left nextPos]
        rw [← identity]
        exact hState
    · unfold behavior_core.exact.write_decimal_digits_loop1.body
      simp only [ite_eq_right running, WP.spec_ok]
      have outside : ¬ least.val < remaining.val := by scalar_tac
      have emptyTail : renderTail digits scale.val least.val remaining.val = [] := by
        cases h : remaining.val with
        | zero => rfl
        | succ next => simp [renderTail, ← h, outside]
      unfold invariant at hState
      simp only [emptyTail, List.append_nil] at hState
      exact hState
  · rfl

#print axioms generated_writer
end Admission235
