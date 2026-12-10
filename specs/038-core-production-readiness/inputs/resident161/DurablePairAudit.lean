import DurablePair

open DurablePair

theorem expected_root [DecidableEq Head] [DecidableEq Material]
    (state result : Repository Head OperationId Material) (event : Event Head OperationId Material)
    (prior : backed state) (done : publish state event = some result) :
    state.head = event.parent ∧ state.support event.operation = some event.material ∧
      result.events = event :: state.events ∧ result.head = event.result ∧ backed result :=
  publish_extends_exact_history state result event prior done

def empty : Repository Nat Nat Nat := ⟨0, fun _ => none, []⟩
def first : Event Nat Nat Nat := ⟨0, 1, 0, 42⟩

theorem missing_support_refuses_event : publish empty first = none := rfl

theorem competing_writer_sees_changed_parent :
    let saved : Repository Nat Nat Nat := ⟨0, fun _ => some 42, []⟩
    let committed : Repository Nat Nat Nat := ⟨1, fun _ => some 42, [first]⟩
    publish saved first = some committed ∧ (publish committed first).isNone = true :=
  ⟨rfl, rfl⟩

#print axioms expected_root
#print axioms retain_preserves_history
#print axioms retain_preserves_backing
#print axioms missing_support_refuses_event
#print axioms competing_writer_sees_changed_parent
