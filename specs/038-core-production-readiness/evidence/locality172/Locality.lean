namespace Locality

abbrev Observation := Except String Bool × List Nat
abbrev Reader := Nat → Except String Bool

inductive Shape where
  | literal : Bool → Shape
  | row : Nat → Shape
  | outside : Nat → Shape
  | unary : (Bool → Except String Bool) → Shape → Shape
  | binary : (Bool → Bool → Except String Bool) → Shape → Shape → Shape
  | andThen : Shape → Shape → Shape
  | orElse : Shape → Shape → Shape
  | fallback : Option Bool → Shape → Shape
  | derived : Bool → (Nat → Nat) → Shape → Shape

/-- All syntactic operands must be accepted, including suppressed branches. The
    derived flag abstracts native resolution, argument binding and cycle checks. -/
def eligible : Shape → Bool
  | .literal _ | .row _ => true
  | .outside _ => false
  | .unary _ body | .fallback _ body => eligible body
  | .binary _ left right | .andThen left right | .orElse left right =>
      eligible left && eligible right
  | .derived valid _ body => valid && eligible body

def followedBy (first : Observation) (next : Bool → Observation) : Observation :=
  match first.1 with
  | .error problem => (.error problem, first.2)
  | .ok value =>
    let later := next value
    (later.1, first.2 ++ later.2)

def evaluate (row facts : Reader) : Shape → Observation
  | .literal value => (.ok value, [])
  | .row key => (row key, [])
  | .outside key => (facts key, [key])
  | .unary op child =>
      followedBy (evaluate row facts child) (fun value => (op value, []))
  | .binary op left right =>
      followedBy (evaluate row facts left) (fun l =>
        followedBy (evaluate row facts right) (fun r => (op l r, [])))
  | .andThen left right =>
      followedBy (evaluate row facts left) (fun value =>
        if value then evaluate row facts right else (.ok false, []))
  | .orElse left right =>
      followedBy (evaluate row facts left) (fun value =>
        if value then (.ok true, []) else evaluate row facts right)
  | .fallback (some value) _ => (.ok value, [])
  | .fallback none child => evaluate row facts child
  | .derived _ rename body => evaluate (fun key => row (rename key)) facts body

theorem provider_independent (shape : Shape) (accepted : eligible shape = true)
    (row left right : Reader) : evaluate row left shape = evaluate row right shape := by
  induction shape generalizing row with
  | literal value => rfl
  | row key => rfl
  | outside key => simp [eligible] at accepted
  | unary op child ih => simp only [evaluate, ih accepted row]
  | binary op a b ihA ihB =>
    have roots := Bool.and_eq_true_iff.mp accepted
    simp only [evaluate, ihA roots.1 row, ihB roots.2 row]
  | andThen a b ihA ihB =>
    have roots := Bool.and_eq_true_iff.mp accepted
    simp only [evaluate, ihA roots.1 row, ihB roots.2 row]
  | orElse a b ihA ihB =>
    have roots := Bool.and_eq_true_iff.mp accepted
    simp only [evaluate, ihA roots.1 row, ihB roots.2 row]
  | fallback value child ih =>
    cases value with
    | none => exact ih accepted row
    | some value => rfl
  | derived valid rename body ih =>
    have bodyLocal := (Bool.and_eq_true_iff.mp accepted).2
    exact ih bodyLocal (fun key => row (rename key))

theorem append_empty_if_local (first : Observation) (later : Bool → Observation)
    (left : first.2 = []) (right : ∀ value, (later value).2 = []) :
    (followedBy first later).2 = [] := by
  unfold followedBy
  split
  · exact left
  · simp [left, right]

theorem no_outside_trace (shape : Shape) (accepted : eligible shape = true)
    (row facts : Reader) : (evaluate row facts shape).2 = [] := by
  induction shape generalizing row with
  | literal value => rfl
  | row key => rfl
  | outside key => simp [eligible] at accepted
  | unary op child ih =>
    exact append_empty_if_local _ _ (ih accepted row) (fun _ => rfl)
  | binary op a b ihA ihB =>
    have roots := Bool.and_eq_true_iff.mp accepted
    exact append_empty_if_local _ _ (ihA roots.1 row) (fun _ =>
      append_empty_if_local _ _ (ihB roots.2 row) (fun _ => rfl))
  | andThen a b ihA ihB =>
    have roots := Bool.and_eq_true_iff.mp accepted
    apply append_empty_if_local _ _ (ihA roots.1 row)
    intro value
    cases value
    · rfl
    · exact ihB roots.2 row
  | orElse a b ihA ihB =>
    have roots := Bool.and_eq_true_iff.mp accepted
    apply append_empty_if_local _ _ (ihA roots.1 row)
    intro value
    cases value
    · exact ihB roots.2 row
    · rfl
  | fallback value child ih =>
    cases value with
    | none => exact ih accepted row
    | some value => rfl
  | derived valid rename body ih =>
    have bodyLocal := (Bool.and_eq_true_iff.mp accepted).2
    exact ih bodyLocal (fun key => row (rename key))

theorem suppressed_still_nonlocal (row facts : Reader) :
    evaluate row facts (.andThen (.literal false) (.outside 0)) = (.ok false, []) ∧
    eligible (.andThen (.literal false) (.outside 0)) = false := by
  exact ⟨rfl, rfl⟩

theorem alias_requires_transitive_body (valid : Bool) (rename : Nat → Nat) (body : Shape)
    (accept : eligible (.derived valid rename body) = true) :
    valid = true ∧ eligible body = true :=
  Bool.and_eq_true_iff.mp accept

#print axioms provider_independent
#print axioms no_outside_trace
#print axioms suppressed_still_nonlocal
#print axioms alias_requires_transitive_body

end Locality
