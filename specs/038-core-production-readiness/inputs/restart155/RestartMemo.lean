import Init.Data.List.Erase
import Init.Omega

namespace RestartMemo

private theorem length_le_of_unique_subset {Key : Type} [DecidableEq Key]
    (required available : List Key) (unique : required.Nodup)
    (subset : required ⊆ available) : required.length ≤ available.length := by
  induction required generalizing available with
  | nil => simp
  | cons key rest smaller =>
    obtain ⟨fresh, restUnique⟩ := List.nodup_cons.mp unique
    obtain ⟨keyPresent, restPresent⟩ := List.cons_subset.mp subset
    have inRest : rest ⊆ available.erase key := by
      intro candidate here
      have different : candidate ≠ key := by
        intro same
        subst candidate
        exact fresh here
      exact (List.mem_erase_of_ne different).mpr (restPresent here)
    have bound := smaller (available.erase key) restUnique inRest
    rw [List.length_erase_of_mem keyPresent] at bound
    have nonempty : 0 < available.length := by
      cases available with
      | nil => simp at keyPresent
      | cons => simp
    simp only [List.length_cons]
    omega

private theorem same_keys {Key : Type} [DecidableEq Key]
    (required available : List Key) (unique : required.Nodup)
    (subset : required ⊆ available) (size : required.length = available.length) :
    available ⊆ required := by
  intro candidate here
  by_cases present : candidate ∈ required
  · exact present
  · have bigger := length_le_of_unique_subset (candidate :: required) available
      (List.nodup_cons.mpr ⟨present, unique⟩) (List.cons_subset.mpr ⟨here, subset⟩)
    simp only [List.length_cons] at bigger
    omega

structure Object (Key Value : Type) where
  keys : List Key
  unique : keys.Nodup
  get : Key → Option Value
  hasKey : ∀ key, key ∈ keys ↔ (get key).isSome

theorem checked_fields_determine_object {Key Value : Type} [DecidableEq Key]
    (wanted stored : Object Key Value) (recordKey factsKey : Key)
    (size : wanted.keys.length = stored.keys.length)
    (record : wanted.get recordKey = stored.get recordKey)
    (facts : wanted.get factsKey = stored.get factsKey)
    (remaining : ∀ key ∈ wanted.keys, key ≠ recordKey → key ≠ factsKey →
      wanted.get key = stored.get key) :
    wanted.get = stored.get := by
  have supplied (key) (present : key ∈ wanted.keys) : wanted.get key = stored.get key := by
    by_cases isRecord : key = recordKey
    · simpa [isRecord] using record
    by_cases isFacts : key = factsKey
    · simpa [isFacts] using facts
    exact remaining key present isRecord isFacts
  have subset : wanted.keys ⊆ stored.keys := by
    intro key present
    apply (stored.hasKey key).mpr
    rw [← supplied key present]
    exact (wanted.hasKey key).mp present
  have reverse := same_keys wanted.keys stored.keys wanted.unique subset size
  funext key
  by_cases present : key ∈ wanted.keys
  · exact supplied key present
  · have oldAbsent : key ∉ stored.keys := fun found => present (reverse found)
    cases h₁ : wanted.get key <;> cases h₂ : stored.get key
    · rfl
    · exact False.elim (oldAbsent ((stored.hasKey key).mpr (by simp [h₂])))
    · exact False.elim (present ((wanted.hasKey key).mpr (by simp [h₁])))
    · exact False.elim (present ((wanted.hasKey key).mpr (by simp [h₁])))

theorem reuse_successful_normalization {Key Value Result : Type} [DecidableEq Key]
    (wanted stored : Object Key Value) (recordKey factsKey : Key)
    (size : wanted.keys.length = stored.keys.length)
    (record : wanted.get recordKey = stored.get recordKey)
    (facts : wanted.get factsKey = stored.get factsKey)
    (remaining : ∀ key ∈ wanted.keys, key ≠ recordKey → key ≠ factsKey →
      wanted.get key = stored.get key)
    (normalize : (Key → Option Value) → Option Result) (result : Result)
    (previous : normalize stored.get = some result) :
    normalize wanted.get = some result := by
  rw [checked_fields_determine_object wanted stored recordKey factsKey size record facts remaining]
  exact previous

#print axioms checked_fields_determine_object
#print axioms reuse_successful_normalization

end RestartMemo
