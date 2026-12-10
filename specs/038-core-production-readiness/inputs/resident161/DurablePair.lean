namespace DurablePair

structure Event (Head OperationId Material : Type) where
  parent : Head
  result : Head
  operation : OperationId
  material : Material

structure Repository (Head OperationId Material : Type) where
  head : Head
  support : OperationId → Option Material
  events : List (Event Head OperationId Material)

def backed (state : Repository Head OperationId Material) : Prop :=
  ∀ event ∈ state.events, state.support event.operation = some event.material

def retain [DecidableEq OperationId] [DecidableEq Material]
    (state : Repository Head OperationId Material) (id : OperationId) (material : Material) :
    Option (Repository Head OperationId Material) :=
  match state.support id with
  | none => some { state with support := fun key => if key = id then some material else state.support key }
  | some original => if original = material then some state else none

def publish [DecidableEq Head] [DecidableEq Material]
    (state : Repository Head OperationId Material) (event : Event Head OperationId Material) :
    Option (Repository Head OperationId Material) :=
  if state.head = event.parent ∧ state.support event.operation = some event.material then
    some { state with head := event.result, events := event :: state.events }
  else none

theorem retain_preserves_history [DecidableEq OperationId] [DecidableEq Material]
    (state result : Repository Head OperationId Material) (id : OperationId) (material : Material)
    (done : retain state id material = some result) :
    result.head = state.head ∧ result.events = state.events := by
  unfold retain at done
  split at done
  · cases done
    exact ⟨rfl, rfl⟩
  · split at done
    · cases done
      exact ⟨rfl, rfl⟩
    · contradiction

theorem retain_preserves_backing [DecidableEq OperationId] [DecidableEq Material]
    (state result : Repository Head OperationId Material) (id : OperationId) (material : Material)
    (prior : backed state) (done : retain state id material = some result) :
    backed result := by
  unfold retain at done
  split at done
  next absent =>
    cases done
    intro event member
    have old := prior event member
    have distinct : event.operation ≠ id := by
      intro same
      rw [same, absent] at old
      contradiction
    change (if event.operation = id then some material else state.support event.operation) = _
    rw [if_neg distinct]
    exact old
  next original present =>
    split at done
    · cases done
      exact prior
    · contradiction

theorem publish_extends_exact_history [DecidableEq Head] [DecidableEq Material]
    (state result : Repository Head OperationId Material) (event : Event Head OperationId Material)
    (prior : backed state) (done : publish state event = some result) :
    state.head = event.parent ∧ state.support event.operation = some event.material ∧
      result.events = event :: state.events ∧ result.head = event.result ∧ backed result := by
  unfold publish at done
  split at done
  next ready =>
    cases done
    refine ⟨ready.1, ready.2, rfl, rfl, ?_⟩
    intro member membership
    rw [List.mem_cons] at membership
    rcases membership with current | past
    · subst member
      exact ready.2
    · exact prior member past
  · contradiction

theorem stale_parent_rejected [DecidableEq Head] [DecidableEq Material]
    (state : Repository Head OperationId Material) (event : Event Head OperationId Material)
    (obsolete : state.head ≠ event.parent) :
    publish state event = none := by simp [publish, obsolete]

end DurablePair
