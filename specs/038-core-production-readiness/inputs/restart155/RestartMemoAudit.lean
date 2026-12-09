import RestartMemo

namespace RestartMemoAudit

open RestartMemo

theorem expected_root {Key Value Result : Type} [DecidableEq Key]
    (requested cached : Object Key Value) (recordKey readFactsKey : Key)
    (cardinality : requested.keys.length = cached.keys.length)
    (sameRecord : requested.get recordKey = cached.get recordKey)
    (sameReadFacts : requested.get readFactsKey = cached.get readFactsKey)
    (sameHeader : ∀ key ∈ requested.keys, key ≠ recordKey → key ≠ readFactsKey →
      requested.get key = cached.get key)
    (run : (Key → Option Value) → Option Result) (result : Result)
    (cachedSuccess : run cached.get = some result) :
    run requested.get = some result :=
  RestartMemo.reuse_successful_normalization requested cached recordKey readFactsKey
    cardinality sameRecord sameReadFacts sameHeader run result cachedSuccess

private def twoFields (fact : Nat) : Object Nat Nat where
  keys := [0, 1]
  unique := by decide
  get key := if key = 0 then some 9 else if key = 1 then some fact else none
  hasKey key := by
    by_cases zero : key = 0 <;> by_cases one : key = 1 <;> simp [zero, one]

private def withExtra : Object Nat Nat where
  keys := [0, 1, 2]
  unique := by decide
  get key :=
    if key = 0 then some 9 else
    if key = 1 then some 42 else
    if key = 2 then some 23 else none
  hasKey key := by
    by_cases zero : key = 0 <;> by_cases one : key = 1 <;> by_cases two : key = 2 <;>
      simp [zero, one, two]

theorem extra_key_without_size :
    (twoFields 42).get 0 = withExtra.get 0 ∧
    (twoFields 42).get 1 = withExtra.get 1 ∧
    (∀ key ∈ (twoFields 42).keys, key ≠ 0 → key ≠ 1 →
      (twoFields 42).get key = withExtra.get key) ∧
    (twoFields 42).get 2 ≠ withExtra.get 2 := by decide

theorem changed_facts_without_comparison :
    (twoFields 42).keys.length = (twoFields 43).keys.length ∧
    (twoFields 42).get 0 = (twoFields 43).get 0 ∧
    (∀ key ∈ (twoFields 42).keys, key ≠ 0 → key ≠ 1 →
      (twoFields 42).get key = (twoFields 43).get key) ∧
    (twoFields 42).get 1 ≠ (twoFields 43).get 1 := by decide

#print axioms expected_root
#print axioms extra_key_without_size
#print axioms changed_facts_without_comparison

end RestartMemoAudit
