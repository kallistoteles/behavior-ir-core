import ExactCharge

open ExactCharge

theorem expected_root (payload opening closing : List UInt8) (limit : Nat) :
    measuredCharge payload opening closing ≤ limit ↔
      payload.length + (opening ++ payload ++ closing).length ≤ limit :=
  limit_equivalent payload opening closing limit

theorem omitted_content_charge_changes_boundary :
    ¬((measuredCharge [1, 2, 3] [4] [5] ≤ 7) ↔
      (([4, 1, 2, 3, 5] : List UInt8).length ≤ 7)) := by decide

theorem erroneous_decision_keeps_error :
    borrow (fun _ : Unit => (.error true : Except Bool Unit)) () = .error true := rfl

#print axioms expected_root
#print axioms same_validation_outcome
#print axioms omitted_content_charge_changes_boundary
#print axioms erroneous_decision_keeps_error
