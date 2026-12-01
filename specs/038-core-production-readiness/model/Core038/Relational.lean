import Core038.Sequencing

/- Independent finite relational evaluation. Body denotations and candidate
   order are explicit semantic inputs, not assumed native equivalence. Native
   acquisition, captures/phases, full expression execution and observation/key
   encodings still require their own representation relations. -/
namespace Core038.Relational
set_option warningAsError true
set_option autoImplicit false
open Core038.Sequencing

private theorem bindPure {ε event α β : Type} (value : α)
    (next : α → Evaluation ε event β) :
    Sequencing.bind (Sequencing.pure value) next = next value := rfl

inductive SetOp where
  | union | intersection | difference
  deriving DecidableEq, Repr

def setBoolean (op : SetOp) (a b : Bool) : Bool :=
  match op with
  | .union => a || b
  | .intersection => a && b
  | .difference => a && !b

inductive Query (ε event α : Type) where
  | select
  | where (base : Query ε event α) (predicate : α → Evaluation ε event Bool)
  | set (op : SetOp) (a b : Query ε event α)

def accepts {ε event α : Type} : Query ε event α → α → Evaluation ε event Bool
  | .select, _ => Sequencing.pure true
  | .where base predicate, candidate =>
    Sequencing.bind (accepts base candidate) (fun included =>
      if included then predicate candidate else Sequencing.pure false)
  | .set op a b, candidate =>
    Sequencing.bind (accepts a candidate) (fun x =>
      Sequencing.bind (accepts b candidate) (fun y => Sequencing.pure (setBoolean op x y)))

def members {ε event α : Type} (query : Query ε event α) :
    List α → Evaluation ε event (List α)
  | [] => Sequencing.pure []
  | candidate :: rest =>
    Sequencing.bind (accepts query candidate) (fun included =>
      Sequencing.bind (members query rest) (fun later =>
        Sequencing.pure (if included then candidate :: later else later)))

-- want=true gives any; want=false gives all. Stop at the first witness or
-- counterexample, including its performed events and excluding the suffix.
def anyAll {ε event α : Type} (want : Bool) (body : α → Evaluation ε event Bool) :
    List α → Evaluation ε event Bool
  | [] => Sequencing.pure (!want)
  | candidate :: rest => Sequencing.bind (body candidate) (fun value =>
    if value = want then Sequencing.pure want else anyAll want body rest)

def uniqueFrom {ε event α key : Type} [DecidableEq key] (seen : List key)
    (body : α → Evaluation ε event key) : List α → Evaluation ε event Bool
  | [] => Sequencing.pure true
  | candidate :: rest => Sequencing.bind (body candidate) (fun value =>
    if value ∈ seen then Sequencing.pure false else uniqueFrom (value :: seen) body rest)

def unique {ε event α key : Type} [DecidableEq key]
    (body : α → Evaluation ε event key) (candidates : List α) : Evaluation ε event Bool :=
  uniqueFrom [] body candidates

-- Keep both the original payload and its exact numeric interpretation. Ties
-- retain the first payload; no conversion silently replaces that value.
def extremeFrom {ε event α payload : Type} (minimum : Bool)
    (body : α → Evaluation ε event (payload × Rat)) (best : Option (payload × Rat)) :
    List α → Evaluation ε event (Option (payload × Rat))
  | [] => Sequencing.pure best
  | candidate :: rest => Sequencing.bind (body candidate) (fun value =>
    let better := match best with
      | none => true
      | some previous => if minimum then decide (value.2 < previous.2)
                         else decide (previous.2 < value.2)
    extremeFrom minimum body (if better then some value else best) rest)

def extreme {ε event α payload : Type} (minimum : Bool)
    (body : α → Evaluation ε event (payload × Rat)) (candidates : List α) :
    Evaluation ε event (Option (payload × Rat)) :=
  extremeFrom minimum body none candidates

def checked {ε event α : Type} (onNumeric : NumericError → ε)
    (result : Except NumericError α) : Evaluation ε event α :=
  match result with
  | .ok value => Sequencing.pure value
  | .error error => ⟨.error (onNumeric error), []⟩

def sumIntFrom {ε event α : Type} (onNumeric : NumericError → ε)
    (body : α → Evaluation ε event Int) (acc : Int) : List α → Evaluation ε event Int
  | [] => Sequencing.pure acc
  | candidate :: rest => Sequencing.bind (body candidate) (fun value =>
    Sequencing.bind (checked onNumeric (checkedInt (acc + value))) (fun next =>
      sumIntFrom onNumeric body next rest))

def sumInt {ε event α : Type} (onNumeric : NumericError → ε)
    (body : α → Evaluation ε event Int) (candidates : List α) : Evaluation ε event Int :=
  sumIntFrom onNumeric body 0 candidates

def losslessFixed (scale : Nat) (q : Rat) : Except NumericError Rat := do
  let value ← rescale .down scale q
  if value = q then .ok q else .error .overflow

def decimalAt (q : Rat) (scale : Nat) : Bool :=
  let coefficient := roundInteger .down (q * ((10 ^ scale : Nat) : Rat))
  decide (coefficient.natAbs < 10 ^ 28 ∧ mkRat coefficient (10 ^ scale) = q)

def checkedDecimal (q : Rat) : Except NumericError Rat :=
  if (List.range 29).any (fun scale => decimalAt q scale) then .ok q else .error .notRepresentable

inductive SumDomain where
  | exact | decimal | fixed (scale : Nat)
  deriving DecidableEq, Repr

def finishRat (domain : SumDomain) (q : Rat) : Except NumericError Rat :=
  match domain with
  | .exact => .ok q
  | .decimal => checkedDecimal q
  | .fixed scale => losslessFixed scale q

def stepRat (domain : SumDomain) (acc value : Rat) : Except NumericError Rat := do
  let next ← exactAdd acc value
  match domain with
  | .fixed scale => losslessFixed scale next
  | _ => .ok next

def sumRatFrom {ε event α : Type} (domain : SumDomain) (onNumeric : NumericError → ε)
    (body : α → Evaluation ε event Rat) (acc : Rat) : List α → Evaluation ε event Rat
  | [] => checked onNumeric (finishRat domain acc)
  | candidate :: rest => Sequencing.bind (body candidate) (fun value =>
    Sequencing.bind (checked onNumeric (stepRat domain acc value)) (fun next =>
      sumRatFrom domain onNumeric body next rest))

def sumRat {ε event α : Type} (domain : SumDomain) (onNumeric : NumericError → ε)
    (body : α → Evaluation ε event Rat) (candidates : List α) : Evaluation ε event Rat :=
  sumRatFrom domain onNumeric body 0 candidates

theorem anyAll_empty (ε event α : Type) (want : Bool)
    (body : α → Evaluation ε event Bool) : anyAll want body [] = Sequencing.pure (!want) := rfl

theorem anyAll_stops (ε event α : Type) (want : Bool)
    (body : α → Evaluation ε event Bool) (candidate : α) (rest : List α)
    (events : List event) (hit : body candidate = ⟨.ok want, events⟩) :
    anyAll want body (candidate :: rest) = ⟨.ok want, events⟩ := by
  simp [anyAll, hit, Sequencing.bind, Sequencing.pure]

theorem set_right_error (ε event α : Type) (op : SetOp)
    (a b : Query ε event α) (candidate : α) (left : Bool)
    (before after : List event) (error : ε)
    (first : accepts a candidate = ⟨.ok left, before⟩)
    (second : accepts b candidate = ⟨.error error, after⟩) :
    accepts (.set op a b) candidate = ⟨.error error, before ++ after⟩ := by
  simp [accepts, first, second, Sequencing.bind]

theorem where_skips_false (ε event α : Type) (base : Query ε event α)
    (predicate : α → Evaluation ε event Bool) (candidate : α) (events : List event)
    (negative : accepts base candidate = ⟨.ok false, events⟩) :
    accepts (.where base predicate) candidate = ⟨.ok false, events⟩ := by
  simp [accepts, negative, Sequencing.bind, Sequencing.pure]

theorem members_pure_complete (ε event α : Type) (query : Query ε event α)
    (predicate : α → Bool) (complete : ∀ candidate, accepts query candidate = Sequencing.pure (predicate candidate))
    (candidates : List α) : members query candidates = Sequencing.pure (candidates.filter predicate) := by
  induction candidates with
  | nil => rfl
  | cons candidate rest ih =>
    cases h : predicate candidate <;> simp [members, complete, Sequencing.bind, Sequencing.pure, ih, h]

theorem any_pure_complete (ε event α : Type) (predicate : α → Bool) (candidates : List α) :
    anyAll true (fun candidate => (Sequencing.pure (predicate candidate) : Evaluation ε event Bool)) candidates =
      Sequencing.pure (candidates.any predicate) := by
  induction candidates with
  | nil => rfl
  | cons candidate rest ih =>
    simp only [anyAll, bindPure]
    cases h : predicate candidate <;> simp [h, ih]

theorem all_pure_complete (ε event α : Type) (predicate : α → Bool) (candidates : List α) :
    anyAll false (fun candidate => (Sequencing.pure (predicate candidate) : Evaluation ε event Bool)) candidates =
      Sequencing.pure (candidates.all predicate) := by
  induction candidates with
  | nil => rfl
  | cons candidate rest ih =>
    simp only [anyAll, bindPure]
    cases h : predicate candidate <;> simp [h, ih]

theorem unique_stops_duplicate (ε event α key : Type) [DecidableEq key]
    (seen : List key) (body : α → Evaluation ε event key) (candidate : α) (rest : List α)
    (value : key) (events : List event) (hit : body candidate = ⟨.ok value, events⟩)
    (duplicate : value ∈ seen) :
    uniqueFrom seen body (candidate :: rest) = ⟨.ok false, events⟩ := by
  simp [uniqueFrom, hit, duplicate, Sequencing.bind, Sequencing.pure]

theorem unique_pure_complete (ε event key : Type) [DecidableEq key] (seen candidates : List key) :
    (uniqueFrom seen (fun value => (Sequencing.pure value : Evaluation ε event key)) candidates).outcome = .ok true ↔
      candidates.Nodup ∧ ∀ value ∈ candidates, value ∉ seen := by
  induction candidates generalizing seen with
  | nil => simp [uniqueFrom, Sequencing.pure]
  | cons candidate rest ih =>
    by_cases duplicate : candidate ∈ seen
    · simp [uniqueFrom, Sequencing.bind, Sequencing.pure, duplicate]
    · simp only [uniqueFrom, bindPure, ite_eq_right duplicate]
      rw [ih]
      simp only [List.nodup_cons, List.mem_cons, not_or]
      grind

theorem extreme_empty (ε event α payload : Type) (minimum : Bool)
    (body : α → Evaluation ε event (payload × Rat)) : extreme minimum body [] = Sequencing.pure none := rfl

theorem extreme_equal_keeps_first (ε event α payload : Type) (minimum : Bool)
    (body : α → Evaluation ε event (payload × Rat)) (candidate : α)
    (old value : payload) (q : Rat) (events : List event)
    (evaluated : body candidate = ⟨.ok (value, q), events⟩) :
    extremeFrom minimum body (some (old, q)) [candidate] = ⟨.ok (some (old, q)), events⟩ := by
  cases minimum <;> simp [extremeFrom, evaluated, Sequencing.bind, Sequencing.pure]

theorem sumInt_first_overflow (ε event α : Type) (onNumeric : NumericError → ε)
    (body : α → Evaluation ε event Int) (acc : Int) (candidate : α) (rest : List α)
    (value : Int) (events : List event) (evaluated : body candidate = ⟨.ok value, events⟩)
    (overflow : ¬ IntValid (acc + value)) :
    sumIntFrom onNumeric body acc (candidate :: rest) = ⟨.error (onNumeric .overflow), events⟩ := by
  simp [sumIntFrom, evaluated, Sequencing.bind, checked, checkedInt, overflow]

theorem losslessFixed_sound (scale : Nat) (q value : Rat)
    (success : losslessFixed scale q = .ok value) : value = q ∧ FixedValid scale value := by
  unfold losslessFixed at success
  cases h : rescale .down scale q with
  | error error => simp [h, Bind.bind, Except.bind] at success
  | ok rounded =>
    simp only [h, Bind.bind, Except.bind] at success
    split at success
    next same =>
      cases success
      exact ⟨rfl, same ▸ rescale_sound .down scale q rounded h⟩
    next => cases success

theorem checkedDecimal_sound (q value : Rat) (success : checkedDecimal q = .ok value) :
    value = q ∧ DecimalValid value := by
  unfold checkedDecimal at success
  split at success
  next represented =>
    cases success
    obtain ⟨scale, member, valid⟩ := List.any_eq_true.mp represented
    have bound : scale ≤ 28 := by have := List.mem_range.mp member; omega
    unfold decimalAt at valid
    have facts := of_decide_eq_true valid
    exact ⟨rfl, _, scale, bound, facts.1, facts.2.symm⟩
  next => cases success

end Core038.Relational
