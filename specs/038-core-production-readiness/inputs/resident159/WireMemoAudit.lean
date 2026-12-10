import WireMemo

open WireMemo

theorem expected_root {Program Bytes : Type}
    (render : Program → Bytes) (program : Program) (memo : Option Bytes)
    (prior : valid render program memo) (count : Nat) :
    outputs render program memo count = List.replicate count (render program) :=
  all_reads_exact render program memo prior count

structure Program where
  behavior : Bool
  metadata : Bool

def render (program : Program) : Bool := program.metadata

theorem same_behavior_distinct_wire :
    let original : Program := ⟨true, false⟩
    let changed : Program := ⟨true, true⟩
    original.behavior = changed.behavior ∧
      (encode render original none).1 ≠ (encode render changed none).1 :=
  ⟨rfl, by decide⟩

theorem stale_metadata_memo_not_valid :
    let original : Program := ⟨true, false⟩
    let changed : Program := ⟨true, true⟩
    ¬valid render changed (encode render original none).2 := by
  change ¬(some false = none ∨ some false = some true)
  decide

#print axioms expected_root
#print axioms same_behavior_distinct_wire
#print axioms stale_metadata_memo_not_valid
