namespace WireMemo

def valid (render : Program → Bytes) (program : Program) (memo : Option Bytes) : Prop :=
  memo = none ∨ memo = some (render program)

def encode (render : Program → Bytes) (program : Program) (memo : Option Bytes) :
    Bytes × Option Bytes :=
  let bytes := memo.getD (render program)
  (bytes, some bytes)

theorem exact_result {Program Bytes : Type}
    (render : Program → Bytes) (program : Program) (memo : Option Bytes)
    (prior : valid render program memo) :
    encode render program memo = (render program, some (render program)) := by
  rcases prior with cold | ready
  · rw [cold]
    rfl
  · rw [ready]
    rfl

def outputs (render : Program → Bytes) (program : Program) (memo : Option Bytes) :
    Nat → List Bytes
  | 0 => []
  | n + 1 =>
    let (result, updated) := encode render program memo
    result :: outputs render program updated n

theorem all_reads_exact {Program Bytes : Type}
    (render : Program → Bytes) (program : Program) (memo : Option Bytes)
    (prior : valid render program memo) (reads : Nat) :
    outputs render program memo reads = List.replicate reads (render program) := by
  induction reads generalizing memo with
  | zero => rfl
  | succ n ih =>
    simp only [outputs, exact_result render program memo prior, List.replicate_succ]
    rw [ih (some (render program)) (Or.inr rfl)]

end WireMemo
