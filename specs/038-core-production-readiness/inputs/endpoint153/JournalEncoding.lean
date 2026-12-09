namespace JournalEncoding

/-- Arrays and objects impose the same strict-codec depth charge. The
    leaf flag abstracts the Rust predicate for canonical scalar values. -/
inductive Shape where
  | leaf : Bool → Shape
  | container : List Shape → Shape

def eligible : Nat → Shape → Bool
  | _, .leaf canonical => canonical
  | 0, .container _ => false
  | n+1, .container children => children.all (eligible n)
termination_by depth _ => depth

/-- Checking the Journal envelope with a null placeholder and separately
    checking its event under one enclosing container suffices for the
    original shallow strict-codec check on the whole entry. -/
theorem envelope_eligible (left right : List Shape) (record : Shape)
    (frame : eligible 64 (.container (left ++ [.leaf true] ++ right)) = true)
    (embedded : eligible 63 record = true) :
    eligible 64 (.container (left ++ [record] ++ right)) = true := by
  simp [eligible, List.all_append, embedded] at frame ⊢
  exact frame

def deep : Nat → Shape
  | 0 => .leaf true
  | n+1 => .container [deep n]

theorem exact_depth (n : Nat) : eligible n (deep n) = true := by
  induction n with
  | zero => simp [deep, eligible]
  | succ n ih => simp [deep, eligible, ih]

theorem one_layer_over (n : Nat) : eligible n (deep (n+1)) = false := by
  induction n with
  | zero => simp [deep, eligible]
  | succ n ih =>
      simpa only [deep, eligible, List.all_cons, List.all_nil, Bool.and_true] using ih

/-- A root-eligible event can fail the conservative child check. This
    case goes through the original codec when published. -/
theorem bare_eligibility_insufficient :
    eligible 64 (deep 64) = true ∧
    eligible 64 (.container [deep 64]) = false := by
  change eligible 64 (deep 64) = true ∧ eligible 64 (deep (64+1)) = false
  exact ⟨exact_depth 64, one_layer_over 64⟩

#print axioms envelope_eligible
#print axioms bare_eligibility_insufficient

end JournalEncoding
