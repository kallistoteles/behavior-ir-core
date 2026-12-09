import ExactEnvelope

open ExactEnvelope

theorem expected_root {Identity Bytes : Type}
    (innerId : Value → Identity) (outerId : Frame → Identity → Identity)
    (render : Frame → Identity → Identity → Bytes)
    (original reconstructed : Frame) (retained : Encoded Identity Bytes)
    (provenance : retained = fresh innerId outerId render original)
    (innerAgrees : EqualTree reconstructed.inner original.inner)
    (outerAgrees : EqualTree reconstructed.outer original.outer) :
    retained = fresh innerId outerId render reconstructed :=
  reuse_exact_constructor_result innerId outerId render original reconstructed retained
    provenance innerAgrees outerAgrees

theorem changed_observation_misses :
    ¬EqualTree (.object [("field", .leaf (.integer 3))]) (.object [("field", .leaf (.integer 4))]) := by
  intro agreement
  cases tree_exact agreement

private def firstField : Value → String
  | .object ((key, _) :: _) => key
  | _ => ""

theorem changed_field_order_misses :
    ¬EqualTree
      (.object [("first", .leaf .null), ("second", .leaf .null)])
      (.object [("second", .leaf .null), ("first", .leaf .null)]) := by
  intro agreement
  have contradiction := congrArg firstField (tree_exact agreement)
  exact (by decide : ("first" : String) ≠ "second") contradiction

#print axioms expected_root
#print axioms changed_observation_misses
#print axioms changed_field_order_misses
