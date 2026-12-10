namespace Cardinality

def insertUnique [DecidableEq Key] (base : List Key) (key : Key) : List Key :=
  if key ∈ base then base else base ++ [key]

def rebuild [DecidableEq Key] (base : List Key) : List Key → List Key
  | [] => base
  | key :: rest => rebuild (insertUnique base key) rest

/-- A complete Select universe has each identity once. The native shortcut
    uses the existing keys and a map of unique creations of the selected type. -/
theorem disjoint_rebuild [DecidableEq Key] (base added : List Key)
    (unique : added.Nodup) (disjoint : ∀ key ∈ added, key ∉ base) :
    rebuild base added = base ++ added := by
  induction added generalizing base with
  | nil => simp [rebuild]
  | cons key rest ih =>
    have newKey : key ∉ base := disjoint key (by simp)
    have restUnique := (List.nodup_cons.mp unique).2
    have headAbsent := (List.nodup_cons.mp unique).1
    have restDisjoint : ∀ item ∈ rest, item ∉ base ++ [key] := by
      intro candidate member collision
      rcases List.mem_append.mp collision with already | atHead
      · exact disjoint candidate (by simp [member]) already
      · have same : candidate = key := by simpa using atHead
        exact headAbsent (by simpa [same] using member)
    calc
      rebuild base (key :: rest) = rebuild (base ++ [key]) rest := by simp [rebuild, insertUnique, newKey]
      _ = (base ++ [key]) ++ rest := ih (base ++ [key]) restUnique restDisjoint
      _ = base ++ (key :: rest) := by simp

theorem exact_child_count [DecidableEq Key] (base added : List Key)
    (unique : added.Nodup) (disjoint : ∀ key ∈ added, key ∉ base) :
    (rebuild base added).length = base.length + added.length := by
  rw [disjoint_rebuild base added unique disjoint, List.length_append]

def checkedTicks (limit total : Nat) : Nat → Option Nat
  | 0 => some total
  | ticks + 1 =>
      if total + 1 ≤ limit then checkedTicks limit (total + 1) ticks else none

/-- Abstract machine-word bound for the repeated native checked increment. -/
theorem checked_result (limit total ticks : Nat) (valid : total ≤ limit) :
    checkedTicks limit total ticks =
      if total + ticks ≤ limit then some (total + ticks) else none := by
  induction ticks generalizing total with
  | zero => simp [checkedTicks, valid]
  | succ ticks ih =>
    by_cases next : total + 1 ≤ limit
    · have commuted : total + 1 + ticks = total + (ticks + 1) := by omega
      simp [checkedTicks, next, ih (total+1) next, commuted]
    · have over : ¬ total + (ticks + 1) ≤ limit := by omega
      simp [checkedTicks, next, over]

theorem same_key_is_no_growth [DecidableEq Key] (base : List Key) (key : Key)
    (used : key ∈ base) : rebuild base [key] = base := by
  simp [rebuild, insertUnique, used]

theorem equality_and_one_above (limit : Nat) :
    (limit ≤ limit) ∧ ¬ (limit + 1 ≤ limit) := by omega

#print axioms disjoint_rebuild
#print axioms exact_child_count
#print axioms checked_result
#print axioms same_key_is_no_growth
#print axioms equality_and_one_above

end Cardinality
