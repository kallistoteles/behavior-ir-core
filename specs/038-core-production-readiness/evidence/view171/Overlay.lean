namespace Overlay

def put [DecidableEq Key] (base : Key → Option Row) (entry : Key × Row) :
    Key → Option Row :=
  fun key => if key = entry.1 then some entry.2 else base key

/-- Last-write precedence, as in the actual collection from changes followed by creations. -/
def apply [DecidableEq Key] (base : Key → Option Row) : List (Key × Row) → Key → Option Row
  | [] => base
  | entry :: rest => apply (put base entry) rest

/-- The order of the actual borrowed lookup. A present replacement masks the entire old row. -/
def choose (updated fallback : Option Row) : Option Row :=
  match updated with
  | some value => some value
  | none => fallback

def lookup [DecidableEq Key] (base : Key → Option Row) (edits : List (Key × Row))
    (key : Key) : Option Row :=
  choose (apply (fun _ => none) edits key) (base key)

theorem rebuilt_lookup [DecidableEq Key] (base : Key → Option Row)
    (edits : List (Key × Row)) (key : Key) :
    apply base edits key = lookup base edits key := by
  induction edits generalizing base with
  | nil => rfl
  | cons entry rest ih =>
    change apply (put base entry) rest key =
      choose (apply (put (fun _ => none) entry) rest key) (base key)
    rw [ih (put base entry), ih (put (fun _ => none) entry)]
    unfold lookup
    cases updated : apply (fun _ => none) rest key <;> by_cases equal : key = entry.1 <;>
      simp [choose, put, equal]

theorem absent_key_preserved [DecidableEq Key] (base : Key → Option Row)
    (edits : List (Key × Row)) (key : Key)
    (wasAbsent : base key = none) (unchanged : apply (fun _ => none) edits key = none) :
    lookup base edits key = none := by
  simp [lookup, choose, wasAbsent, unchanged]

theorem replacement_field_shadow [DecidableEq Key] (base : Key → Option Row)
    (edits : List (Key × Row)) (key : Key) (replacement : Row)
    (field : Row → Option Value)
    (present : apply (fun _ => none) edits key = some replacement)
    (noField : field replacement = none) :
    (lookup base edits key).bind field = none := by
  simp [lookup, choose, present, noField]

def select (keys : List Key) (rows : Key → Option Row) : List Key :=
  keys.filter (fun key => (rows key).isSome)

def incoming [DecidableEq Key] (keys : List Key) (rows : Key → Option Row)
    (owner : Row → Option Key) (target : Key) : List Key :=
  keys.filter (fun source => decide ((rows source).bind owner = some target))

theorem select_rebuilt [DecidableEq Key] (keys : List Key) (base : Key → Option Row)
    (edits : List (Key × Row)) :
    select keys (lookup base edits) = select keys (apply base edits) := by
  have same : lookup base edits = apply base edits := funext (fun key => (rebuilt_lookup base edits key).symm)
  rw [same]

theorem incoming_rebuilt [DecidableEq Key] (keys : List Key) (base : Key → Option Row)
    (edits : List (Key × Row)) (owner : Row → Option Key) (target : Key) :
    incoming keys (lookup base edits) owner target =
      incoming keys (apply base edits) owner target := by
  have same : lookup base edits = apply base edits := funext (fun key => (rebuilt_lookup base edits key).symm)
  rw [same]

theorem incoming_membership [DecidableEq Key] (keys : List Key) (rows : Key → Option Row)
    (owner : Row → Option Key) (target source : Key) :
    source ∈ incoming keys rows owner target ↔
      source ∈ keys ∧ (rows source).bind owner = some target := by
  simp [incoming]

#print axioms rebuilt_lookup
#print axioms absent_key_preserved
#print axioms replacement_field_shadow
#print axioms select_rebuilt
#print axioms incoming_rebuilt
#print axioms incoming_membership

end Overlay
