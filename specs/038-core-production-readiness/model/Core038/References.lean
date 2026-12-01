import Core038.ValueDomain

/- Independent reference interpretation over a complete state carrier. This
   layer does not validate all ordinary fields or assert native correspondence.
   In particular, observed incoming references do not imply a globally valid
   state: an intermediate state may contain a surviving dangling reference. -/
namespace Core038.References
set_option warningAsError true
set_option autoImplicit false

structure Identity where
  entity : String
  id : String
  deriving DecidableEq, Repr

structure ReferenceDecl where
  field : String
  targetEntity : String
  optional : Bool
  deriving DecidableEq, Repr

abbrev Schema := String → Option (List ReferenceDecl)

structure Row where
  key : Identity
  fields : Core038.Values.Fields

structure State where
  rows : List Row
  used : List Identity

structure Edge where
  source : Identity
  field : String
  target : Identity
  deriving DecidableEq, Repr

inductive Cause where
  | unknownEntity | missingField | wrongEntity | wrongValue
  deriving DecidableEq, Repr

structure Error where
  source : Identity
  field : String
  cause : Cause
  deriving DecidableEq, Repr

def lookupField (name : String) : Core038.Values.Fields → Option Core038.Values.Value
  | .nil => none
  | .cons field value rest => if name = field then some value else lookupField name rest

def hasEntity (state : State) (key : Identity) : Bool :=
  state.rows.any (fun row => decide (row.key = key))

def wasUsed (state : State) (key : Identity) : Bool :=
  state.used.any (fun previous => decide (previous = key))

private def directTarget (source : Identity) (decl : ReferenceDecl)
    (value : Core038.Values.Value) : Except Error Identity :=
  match value with
  | .identifier entity id =>
    if entity = decl.targetEntity then .ok ⟨entity, id⟩
    else .error ⟨source, decl.field, .wrongEntity⟩
  | _ => .error ⟨source, decl.field, .wrongValue⟩

def decodeReference (source : Identity) (decl : ReferenceDecl)
    (value : Option Core038.Values.Value) : Except Error (Option Identity) :=
  match value with
  | none => .error ⟨source, decl.field, .missingField⟩
  | some value =>
    if decl.optional then
      match value with
      | .absent (.identifier entity) =>
        if entity = decl.targetEntity then .ok none
        else .error ⟨source, decl.field, .wrongEntity⟩
      | .absent _ => .error ⟨source, decl.field, .wrongEntity⟩
      | .present inner => (directTarget source decl inner).map some
      | _ => .error ⟨source, decl.field, .wrongValue⟩
    else (directTarget source decl value).map some

def edgesForDeclarations (source : Identity) (fields : Core038.Values.Fields) :
    List ReferenceDecl → Except Error (List Edge)
  | [] => .ok []
  | decl :: rest => do
    let target ← decodeReference source decl (lookupField decl.field fields)
    let later ← edgesForDeclarations source fields rest
    match target with
    | none => .ok later
    | some key => .ok (⟨source, decl.field, key⟩ :: later)

def rowEdges (schema : Schema) (row : Row) : Except Error (List Edge) :=
  match schema row.key.entity with
  | none => .error ⟨row.key, "", .unknownEntity⟩
  | some declarations => edgesForDeclarations row.key row.fields declarations

def edgesForRows (schema : Schema) : List Row → Except Error (List Edge)
  | [] => .ok []
  | row :: rest => do
    let first ← rowEdges schema row
    let later ← edgesForRows schema rest
    .ok (first ++ later)

def allEdges (schema : Schema) (state : State) : Except Error (List Edge) :=
  edgesForRows schema state.rows

def incoming (schema : Schema) (state : State) (target : Identity) :
    Except Error (List Edge) :=
  (allEdges schema state).map (fun edges => edges.filter (fun edge => decide (edge.target = target)))

def referenced (schema : Schema) (state : State) (target : Identity) : Except Error Bool :=
  (allEdges schema state).map (fun edges => edges.any (fun edge => decide (edge.target = target)))

def removeEntity (state : State) (key : Identity) : State :=
  {state with rows := state.rows.filter (fun row => decide (row.key ≠ key))}

theorem missing_reference_field (source : Identity) (decl : ReferenceDecl) :
    decodeReference source decl none = .error ⟨source, decl.field, .missingField⟩ := rfl

theorem unknown_entity_error (schema : Schema) (row : Row)
    (missing : schema row.key.entity = none) :
    rowEdges schema row = .error ⟨row.key, "", .unknownEntity⟩ := by
  simp [rowEdges, missing]

theorem first_reference_error (source : Identity) (fields : Core038.Values.Fields)
    (decl : ReferenceDecl) (rest : List ReferenceDecl) (error : Error)
    (failed : decodeReference source decl (lookupField decl.field fields) = .error error) :
    edgesForDeclarations source fields (decl :: rest) = .error error := by
  simp only [edgesForDeclarations, failed]
  rfl

theorem first_row_error (schema : Schema) (row : Row) (rest : List Row) (error : Error)
    (failed : rowEdges schema row = .error error) :
    edgesForRows schema (row :: rest) = .error error := by
  simp only [edgesForRows, failed]
  rfl

theorem incoming_exact (schema : Schema) (state : State) (target : Identity)
    (edges : List Edge) (complete : allEdges schema state = .ok edges) :
    incoming schema state target =
      .ok (edges.filter (fun edge => decide (edge.target = target))) := by
  simp only [incoming, complete]
  rfl

theorem referenced_exact (schema : Schema) (state : State) (target : Identity)
    (edges : List Edge) (complete : allEdges schema state = .ok edges) :
    referenced schema state target =
      .ok (edges.any (fun edge => decide (edge.target = target))) := by
  simp only [referenced, complete]
  rfl

theorem remove_preserves_used (state : State) (key : Identity) :
    (removeEntity state key).used = state.used := rfl

theorem removal_never_forgets_identity (state : State) (removed queried : Identity) :
    wasUsed (removeEntity state removed) queried = wasUsed state queried := rfl

theorem empty_state_has_no_entity (used : List Identity) (key : Identity) :
    hasEntity ⟨[], used⟩ key = false := rfl

theorem empty_state_has_no_edges (schema : Schema) (used : List Identity) :
    allEdges schema ⟨[], used⟩ = .ok [] := rfl

theorem empty_state_has_no_incoming (schema : Schema) (used : List Identity) (key : Identity) :
    incoming schema ⟨[], used⟩ key = .ok [] := rfl

theorem lookup_first_field (name : String) (value : Core038.Values.Value)
    (rest : Core038.Values.Fields) : lookupField name (.cons name value rest) = some value := by
  simp [lookupField]

theorem incoming_membership (schema : Schema) (state : State) (target : Identity)
    (complete visible : List Edge) (edge : Edge)
    (all : allEdges schema state = .ok complete)
    (found : incoming schema state target = .ok visible) :
    edge ∈ visible ↔ edge ∈ complete ∧ edge.target = target := by
  rw [incoming_exact schema state target complete all] at found
  cases found
  simp

theorem negative_reference_complete (schema : Schema) (state : State) (target : Identity)
    (complete : List Edge) (all : allEdges schema state = .ok complete)
    (negative : referenced schema state target = .ok false) :
    ∀ edge ∈ complete, edge.target ≠ target := by
  rw [referenced_exact schema state target complete all] at negative
  simp_all [List.any_eq_false]

theorem removed_entity_absent (state : State) (key : Identity) :
    hasEntity (removeEntity state key) key = false := by
  simp [hasEntity, removeEntity, List.any_eq_false]

end Core038.References
