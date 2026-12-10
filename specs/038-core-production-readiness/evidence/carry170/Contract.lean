import NativeCarry

open NativeCarry

namespace CarryContract

/-- Independently stated admission rule. The current published coordinate, the
    exact retained parent, exclusive ownership, and applicable epoch all bind. -/
def established (pending removalsEmpty state position record schema parent facts
    hasPrepared prepared epoch : Bool) : Prop :=
  pending = true ∧ removalsEmpty = true ∧ state = true ∧ position = true ∧
  record = true ∧ schema = true ∧ parent = true ∧ facts = true ∧
  (hasPrepared = false ∨ (prepared = true ∧ epoch = true))

theorem installs_iff
    (pending removalsEmpty state position record schema parent facts hasPrepared prepared epoch : Bool) :
    decision pending removalsEmpty state position record schema parent facts hasPrepared prepared epoch
        = .install ↔
      established pending removalsEmpty state position record schema parent facts
        hasPrepared prepared epoch := by
  cases pending <;> cases hasPrepared <;> cases prepared <;> cases epoch <;>
  simp [decision, established, publicationMismatch]
  all_goals
    cases removalsEmpty <;> cases state <;> cases position <;> cases record <;>
    cases schema <;> cases parent <;> cases facts <;> simp

theorem absent_pending_keeps (removalsEmpty state position record schema parent facts hasPrepared prepared epoch : Bool) :
    decision false removalsEmpty state position record schema parent facts hasPrepared prepared epoch = .keep := by
  rfl

theorem same_state_wrong_record_discarded (parent facts hasPrepared prepared epoch : Bool) :
    decision true true true true false true parent facts hasPrepared prepared epoch = .discard := by
  rfl

theorem shared_facts_discarded (hasPrepared prepared epoch : Bool) :
    decision true true true true true true true false hasPrepared prepared epoch = .discard := by
  rfl

theorem stale_epoch_discarded :
    decision true true true true true true true true true true false = .discard := by
  rfl

/-- Extending a finite lookup by a list of overlay writes preserves any key
    outside that list, including authoritative absence. The source loops use
    insertion into the original unique map and never enumerate untouched rows. -/
def installRows [DecidableEq K] (current : K → Option V) : List (K × V) → K → Option V
  | [], key => current key
  | row :: rest, key =>
      installRows (fun existing => if existing = row.1 then some row.2 else current existing) rest key

theorem untouched_unchanged [DecidableEq K] (current : K → Option V)
    (changed : List (K × V)) (key : K)
    (outside : ∀ row ∈ changed, key ≠ row.1) :
    installRows current changed key = current key := by
  induction changed generalizing current with
  | nil => rfl
  | cons row rest ih =>
    have distinct := outside row (by simp)
    have restOutside : ∀ item ∈ rest, key ≠ item.1 := by
      intro item member
      exact outside item (by simp [member])
    calc
      installRows current (row :: rest) key
          = (if key = row.1 then some row.2 else current key) :=
        ih (fun existing => if existing = row.1 then some row.2 else current existing) restOutside
      _ = current key := by simp [distinct]

/-- Abstract coordinates of the native equality subject. The remaining fields
    can carry arbitrary data because a changed position alone rules out equality. -/
structure LookupIdentity (Rest : Type) where
  position : Nat
  other : Rest

theorem later_position_cannot_hit (old current : LookupIdentity Rest)
    (advanced : old.position < current.position) : old ≠ current := by
  intro exact
  have same := congrArg LookupIdentity.position exact
  rw [same] at advanced
  exact Nat.lt_irrefl _ advanced

#print axioms installs_iff
#print axioms absent_pending_keeps
#print axioms same_state_wrong_record_discarded
#print axioms shared_facts_discarded
#print axioms stale_epoch_discarded
#print axioms untouched_unchanged
#print axioms later_position_cannot_hit

end CarryContract
