import Core038.Numeric

/- Logical evaluation sequencing. Events describe performed semantic work;
   the actual Core observation encoding/canonicalization still needs P6. -/
namespace Core038.Sequencing

set_option warningAsError true

structure Evaluation (ε observation α : Type) where
  outcome : Except ε α
  events : List observation

def pure {ε observation α : Type} (value : α) : Evaluation ε observation α :=
  ⟨.ok value, []⟩

def bind {ε observation α β : Type} (first : Evaluation ε observation α)
    (next : α → Evaluation ε observation β) : Evaluation ε observation β :=
  match first.outcome with
  | .error error => ⟨.error error, first.events⟩
  | .ok value =>
    let second := next value
    ⟨second.outcome, first.events ++ second.events⟩

def andThen {ε observation : Type} (first : Evaluation ε observation Bool)
    (later : Unit → Evaluation ε observation Bool) : Evaluation ε observation Bool :=
  bind first (fun value => if value then later () else pure false)

def orThen {ε observation : Type} (first : Evaluation ε observation Bool)
    (later : Unit → Evaluation ε observation Bool) : Evaluation ε observation Bool :=
  bind first (fun value => if value then pure true else later ())

def valueOr {ε observation α : Type} (first : Evaluation ε observation (Option α))
    (fallback : Unit → Evaluation ε observation α) : Evaluation ε observation α :=
  bind first (fun value => match value with | some v => pure v | none => fallback ())

def guarded {ε observation α : Type} (condition : Evaluation ε observation Bool)
    (payload : Unit → Evaluation ε observation α) : Evaluation ε observation (Option α) :=
  bind condition (fun value => if value then bind (payload ()) (fun v => pure (some v)) else pure none)

theorem bind_error (ε observation α β : Type) (error : ε) (events : List observation)
    (next : α → Evaluation ε observation β) :
    bind ⟨.error error, events⟩ next = ⟨.error error, events⟩ := rfl

theorem bind_success (ε observation α β : Type) (value : α) (events : List observation)
    (next : α → Evaluation ε observation β) :
    bind ⟨.ok value, events⟩ next = ⟨(next value).outcome, events ++ (next value).events⟩ := rfl

theorem and_false (ε observation : Type) (events : List observation)
    (later : Unit → Evaluation ε observation Bool) :
    andThen ⟨.ok false, events⟩ later = ⟨.ok false, events⟩ := by
  simp [andThen, bind, pure]

theorem or_true (ε observation : Type) (events : List observation)
    (later : Unit → Evaluation ε observation Bool) :
    orThen ⟨.ok true, events⟩ later = ⟨.ok true, events⟩ := by
  simp [orThen, bind, pure]

theorem present_skips_default (ε observation α : Type) (value : α) (events : List observation)
    (fallback : Unit → Evaluation ε observation α) :
    valueOr ⟨.ok (some value), events⟩ fallback = ⟨.ok value, events⟩ := by
  simp [valueOr, bind, pure]

theorem false_guard_skips_payload (ε observation α : Type) (events : List observation)
    (payload : Unit → Evaluation ε observation α) :
    guarded ⟨.ok false, events⟩ payload = ⟨.ok none, events⟩ := by
  simp [guarded, bind, pure]

theorem guard_error (ε observation α : Type) (error : ε) (events : List observation)
    (payload : Unit → Evaluation ε observation α) :
    guarded ⟨.error error, events⟩ payload = ⟨.error error, events⟩ := rfl

end Core038.Sequencing
