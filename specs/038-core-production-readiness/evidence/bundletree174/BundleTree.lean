namespace BundleTree

/-- Update a field already present in an ordered object. -/
def replaceField (key : String) (value : α) : List (String × α) → List (String × α)
  | [] => []
  | field :: rest =>
    if field.1 = key then (key, value) :: rest else field :: replaceField key value rest

theorem replace_at_original_slot (before after : List (String × α))
    (key : String) (placeholder original : α)
    (fresh : ∀ field ∈ before, field.1 ≠ key) :
    replaceField key original (before ++ (key, placeholder) :: after) =
      before ++ (key, original) :: after := by
  induction before with
  | nil => simp [replaceField]
  | cons field rest ih =>
    have absent := fresh field (by simp)
    have restFresh : ∀ entry ∈ rest, entry.1 ≠ key := fun entry member =>
      fresh entry (by simp [member])
    simp [replaceField, absent, ih restFresh]

theorem keys_and_values_unchanged
    (before after : List (String × α)) (key : String) (placeholder original : α)
    (fresh : ∀ field ∈ before, field.1 ≠ key) (encode : List (String × α) → β) :
    encode (replaceField key original (before ++ (key, placeholder) :: after)) =
      encode (before ++ (key, original) :: after) := by
  rw [replace_at_original_slot before after key placeholder original fresh]

/-- Bundle validation, then event-kind validation, then full event encoding.
    The serializer's original bundle field and sibling order are explicit premises. -/
theorem error_and_artifact_unchanged
    (before after : List (String × α)) (key : String) (placeholder : α)
    (fresh : ∀ field ∈ before, field.1 ≠ key)
    (bundleHash : Except ε (α × String))
    (checkKind : String → Except ε Unit)
    (encode : String → List (String × α) → Except ε β) :
    (do
      let (value, hash) ← bundleHash
      checkKind hash
      encode hash (replaceField key value (before ++ (key, placeholder) :: after))) =
    (do
      let (value, hash) ← bundleHash
      checkKind hash
      encode hash (before ++ (key, value) :: after)) := by
  cases bundleHash with
  | error error => rfl
  | ok pair =>
    rcases pair with ⟨value, hash⟩
    change (do
      checkKind hash
      encode hash (replaceField key value (before ++ (key, placeholder) :: after))) =
      (do
        checkKind hash
        encode hash (before ++ (key, value) :: after))
    rw [replace_at_original_slot before after key placeholder value fresh]

#print axioms replace_at_original_slot
#print axioms keys_and_values_unchanged
#print axioms error_and_artifact_unchanged

end BundleTree
