import ProjectionAssembly

namespace Admission255

open Aeneas Aeneas.Std Result ControlFlow
open behavior_core.admit.hash

def preimageBytes (over : ProjectionSource) (entity : Str) (items : List Item) : Bytes :=
  headerBytes over entity items.length ++ itemsBytes items

theorem exact_projection_item_loop (it : ItemIterator) (initial : Encoder)
    (names : ∀ item ∈ it.slice.val, supportedName item)
    (space : fits initial.val (itemsBytes (it.slice.val.drop it.i))) :
    admitted_projection_body_loop it initial
      ⦃ output => output.val = initial.val ++ itemsBytes (it.slice.val.drop it.i) ⦄ := by
  let expected := initial.val ++ itemsBytes (it.slice.val.drop it.i)
  let invariant (state : ItemIterator × Encoder) :=
    state.1.slice = it.slice ∧
      state.2.val ++ itemsBytes (state.1.slice.val.drop state.1.i) = expected
  unfold admitted_projection_body_loop
  apply loop.spec_decr_nat (fun (state : ItemIterator × Encoder) => state.1.slice.val.length - state.1.i) invariant
  · intro state hState
    obtain ⟨cursor, enc⟩ := state
    obtain ⟨sameSlice, existing⟩ := hState
    by_cases inside : cursor.i < cursor.slice.val.length
    · have safeIndex : cursor.i < cursor.slice.len := by simpa using inside
      let item := cursor.slice.val[cursor.i]
      have readItem : cursor.slice[cursor.i]'safeIndex = item := rfl
      have useName : supportedName item := by
        apply names item
        rw [← sameSlice]
        exact List.getElem_mem (l := cursor.slice.val) (n := cursor.i) inside
      have next : core.slice.iter.IteratorSliceIter.next cursor =
          ok (some item, { cursor with i := cursor.i + 1 }) := by
        unfold core.slice.iter.IteratorSliceIter.next
        rw [dite_eq_left safeIndex, readItem]
      have encoded : enc.val ++ (itemBytes item ++ itemsBytes (cursor.slice.val.drop (cursor.i + 1))) = expected := by
        rw [List.drop_eq_getElem_cons inside] at existing
        exact existing
      have room : fits enc.val (itemBytes item) := by
        have lengths := congrArg List.length encoded
        have upper : expected.length ≤ Usize.max := by simpa only [expected, List.length_append, fits] using space
        simp only [List.length_append, fits] at lengths ⊢
        omega
      unfold admitted_projection_body_loop.body
      dsimp only
      rw [next]
      erw [Std.bind_ok]
      apply WP.spec_bind (exact_projection_item enc item useName room)
      intro result written
      simp only [WP.spec_ok]
      refine ⟨⟨sameSlice, ?_⟩, ?_⟩
      · change result.val ++ itemsBytes (cursor.slice.val.drop (cursor.i + 1)) = expected
        rw [written, List.append_assoc]
        exact encoded
      · omega
    · have outside : ¬ cursor.i < cursor.slice.len := by simpa using inside
      unfold admitted_projection_body_loop.body core.slice.iter.IteratorSliceIter.next
      simp only [dite_eq_right outside, Std.bind_ok]
      apply (WP.spec_ok (done enc)).mpr
      rw [List.drop_eq_nil_of_le (Nat.le_of_not_gt inside)] at existing
      simpa only [itemsBytes, List.flatMap_nil, List.append_nil, expected] using existing
  · exact ⟨rfl, rfl⟩

theorem exact_admitted_projection_preimage (over : ProjectionSource) (entity : Str) (items : Slice Item)
    (names : ∀ item ∈ items.val, supportedName item)
    (space : (preimageBytes over entity items.val).length ≤ Usize.max) :
    admitted_projection_body over entity items
      ⦃ output => output.val = preimageBytes over entity items.val ⦄ := by
  unfold admitted_projection_body
  have room : fits [] (headerBytes over entity items.len.val) := by
    unfold preimageBytes at space
    simp only [List.length_append] at space
    simp only [fits, List.length_nil, Nat.zero_add]
    change (headerBytes over entity items.val.length).length ≤ Usize.max
    omega
  apply WP.spec_bind (exact_projection_header over entity items.len room)
  intro header seen
  apply WP.spec_bind (core.slice.SharedSlice.into_iter.spec items)
  intro it iterator
  have namesOK : ∀ item ∈ it.slice.val, supportedName item := by
    rw [iterator.1]
    exact names
  have full : fits header.val (itemsBytes (it.slice.val.drop it.i)) := by
    have width : items.len.val = items.val.length := rfl
    rw [seen, width, iterator.1, iterator.2, List.drop_zero]
    simpa only [preimageBytes, fits, List.length_append] using space
  apply WP.spec_mono (exact_projection_item_loop it header namesOK full)
  intro output sequence
  rw [sequence, seen, iterator.1, iterator.2, List.drop_zero]
  rfl

#print axioms exact_projection_header
#print axioms exact_projection_item
#print axioms exact_projection_item_loop
#print axioms exact_admitted_projection_preimage

end Admission255
