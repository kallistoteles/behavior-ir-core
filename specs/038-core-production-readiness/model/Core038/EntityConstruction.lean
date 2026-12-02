import Core038.DeclarationValidation

/- Concrete entity-field admission against resolved named declarations.
   This preserves source fields/reference metadata and partial error behaviour.
   Digest computation, complete registry/behaviour construction and actual Rust
   correspondence remain separate production obligations. -/
namespace Core038.EntityConstruction
set_option warningAsError true
set_option autoImplicit false
open Core038.Values Core038.TypeResolution
abbrev Location := Core038.Expressions.Location

structure RawField where
  name : String
  wire : WireType
  location : Location

structure RawEntity where
  name : String
  fields : List RawField
  location : Location

structure FieldState where
  fields : List (String × Ty)
  references : List String := []
  clean : Bool := true
  problems : List Diagnostic := []

structure EntityDraft where
  source : RawEntity
  fields : List (String × Ty)
  references : List String

def referenceWire : WireType → Bool
  | .reference _ => true
  | .option inner => referenceWire inner
  | _ => false

def containsExact : Ty → Bool
  | .exact _ => true
  | .option inner => containsExact inner
  | _ => false

-- Native field admission rejects direct Entity, not Option<Entity>.
def directEntity : Ty → Bool
  | .entity _ => true
  | _ => false

def reserved (source : RawField) : Diagnostic :=
  ⟨"RESERVED_NAME", "`id` is reserved for the entity's identity", source.location⟩

def repeated (source : RawField) : Diagnostic :=
  ⟨"DUPLICATE_NAME", "field `" ++ source.name ++ "` is declared twice", source.location⟩

def entityField (source : RawField) : Diagnostic :=
  ⟨"TYPE_MISMATCH", "fields cannot hold entities", source.location⟩

def exactField (source : RawField) : Diagnostic :=
  ⟨"EXACT_FIELD", "fields hold fixed-scale values, never exact quantities; store a rescale", source.location⟩

def rejectField (before : FieldState) (diagnostic : Diagnostic) : FieldState :=
  {before with clean := false, problems := before.problems ++ [diagnostic]}

def acceptField (before : FieldState) (source : RawField) (ty : Ty) : FieldState :=
  { before with
    fields := before.fields ++ [(source.name, ty)]
    references := if referenceWire source.wire then before.references ++ [source.name] else before.references }

def processField (registry : Registry) (before : FieldState) (source : RawField) : FieldState :=
  if source.name = "id" then rejectField before (reserved source)
  else if source.name ∈ before.fields.map Prod.fst then rejectField before (repeated source)
  else match resolve registry source.location source.wire with
  | .error problem => rejectField before problem
  | .ok ty =>
    if directEntity ty then rejectField before (entityField source)
    else if containsExact ty then rejectField before (exactField source)
    else acceptField before source ty

-- Relational rules make priority and the exact resolver contract explicit.
inductive FieldStep (registry : Registry) : FieldState → RawField → FieldState → Prop where
  | reserved (before : FieldState) (source : RawField) (identity : source.name = "id") :
      FieldStep registry before source (rejectField before (reserved source))
  | repeated (before : FieldState) (source : RawField) (identity : source.name ≠ "id")
      (duplicate : source.name ∈ before.fields.map Prod.fst) :
      FieldStep registry before source (rejectField before (repeated source))
  | unresolved (before : FieldState) (source : RawField) (problem : Diagnostic)
      (identity : source.name ≠ "id") (fresh : source.name ∉ before.fields.map Prod.fst)
      (failed : resolve registry source.location source.wire = .error problem) :
      FieldStep registry before source (rejectField before problem)
  | entity (before : FieldState) (source : RawField) (ty : Ty)
      (identity : source.name ≠ "id") (fresh : source.name ∉ before.fields.map Prod.fst)
      (resolved : Resolves registry source.wire ty) (entity : directEntity ty = true) :
      FieldStep registry before source (rejectField before (entityField source))
  | exact (before : FieldState) (source : RawField) (ty : Ty)
      (identity : source.name ≠ "id") (fresh : source.name ∉ before.fields.map Prod.fst)
      (resolved : Resolves registry source.wire ty) (entity : directEntity ty = false)
      (exact : containsExact ty = true) :
      FieldStep registry before source (rejectField before (exactField source))
  | accepted (before : FieldState) (source : RawField) (ty : Ty)
      (identity : source.name ≠ "id") (fresh : source.name ∉ before.fields.map Prod.fst)
      (resolved : Resolves registry source.wire ty) (entity : directEntity ty = false)
      (exact : containsExact ty = false) :
      FieldStep registry before source (acceptField before source ty)

theorem process_complete (registry : Registry) (before : FieldState) (source : RawField)
    (after : FieldState) (related : FieldStep registry before source after) :
    processField registry before source = after := by
  cases related with
  | reserved identity => simp [processField, identity]
  | repeated identity duplicate => simp [processField, identity, duplicate]
  | unresolved _ identity fresh failed => simp [processField, identity, fresh, failed]
  | entity ty identity fresh resolved entity =>
    simp [processField, identity, fresh, resolution_complete registry source.location source.wire ty resolved, entity]
  | exact ty identity fresh resolved entity exact =>
    simp [processField, identity, fresh, resolution_complete registry source.location source.wire ty resolved, entity, exact]
  | accepted ty identity fresh resolved entity exact =>
    simp [processField, identity, fresh, resolution_complete registry source.location source.wire ty resolved, entity, exact]

theorem process_sound (registry : Registry) (before : FieldState) (source : RawField) :
    FieldStep registry before source (processField registry before source) := by
  unfold processField
  split
  · rename_i identity
    exact .reserved before source identity
  · rename_i identity
    split
    · rename_i duplicate
      exact .repeated before source identity duplicate
    · rename_i fresh
      cases result : resolve registry source.location source.wire with
      | error problem =>
        change FieldStep registry before source (rejectField before problem)
        exact .unresolved before source problem identity fresh result
      | ok ty =>
        have resolved := resolution_sound registry source.location source.wire ty result
        change FieldStep registry before source
          (if directEntity ty then rejectField before (entityField source)
           else if containsExact ty then rejectField before (exactField source)
           else acceptField before source ty)
        by_cases entity : directEntity ty = true
        · rw [ite_eq_left entity]
          exact .entity before source ty identity fresh resolved entity
        · rw [ite_eq_right entity]
          have notEntity : directEntity ty = false := Bool.eq_false_iff.mpr entity
          by_cases exact : containsExact ty = true
          · rw [ite_eq_left exact]
            exact .exact before source ty identity fresh resolved notEntity exact
          · rw [ite_eq_right exact]
            exact .accepted before source ty identity fresh resolved notEntity (Bool.eq_false_iff.mpr exact)

theorem process_exact (registry : Registry) (before : FieldState) (source : RawField)
    (after : FieldState) :
    processField registry before source = after ↔ FieldStep registry before source after := by
  constructor
  · intro equal
    rw [← equal]
    exact process_sound registry before source
  · exact process_complete registry before source after

theorem failure_sticky (registry : Registry) (before : FieldState) (source : RawField)
    (failed : before.clean = false) : (processField registry before source).clean = false := by
  have related := process_sound registry before source
  generalize equation : processField registry before source = after at *
  cases related <;> simp_all [rejectField, acceptField]

theorem fields_prefix (registry : Registry) (before : FieldState) (source : RawField) :
    before.fields.IsPrefix (processField registry before source).fields := by
  have related := process_sound registry before source
  generalize equation : processField registry before source = after at *
  cases related <;> simp [rejectField, acceptField, List.IsPrefix]

theorem problems_prefix (registry : Registry) (before : FieldState) (source : RawField) :
    before.problems.IsPrefix (processField registry before source).problems := by
  have related := process_sound registry before source
  generalize equation : processField registry before source = after at *
  cases related <;> simp [rejectField, acceptField, List.IsPrefix]

def Clean (state : FieldState) : Prop := state.clean = true ↔ state.problems = []

theorem clean_preserved (registry : Registry) (before : FieldState) (source : RawField)
    (clean : Clean before) : Clean (processField registry before source) := by
  have related := process_sound registry before source
  generalize equation : processField registry before source = after at *
  cases related <;> simp_all [Clean, rejectField, acceptField]

def initial (entity : String) : FieldState := ⟨[("id", .identifier entity)], [], true, []⟩

def runFields (registry : Registry) (state : FieldState) (sources : List RawField) : FieldState :=
  sources.foldl (processField registry) state

theorem run_fields_prefix (registry : Registry) (state : FieldState) (sources : List RawField) :
    state.fields.IsPrefix (runFields registry state sources).fields := by
  induction sources generalizing state with
  | nil => simp [runFields]
  | cons source rest ih =>
    exact (fields_prefix registry state source).trans (ih (processField registry state source))

theorem run_clean (registry : Registry) (state : FieldState) (sources : List RawField)
    (clean : Clean state) : Clean (runFields registry state sources) := by
  induction sources generalizing state with
  | nil => exact clean
  | cons source rest ih => exact ih _ (clean_preserved registry state source clean)

def checkEntity (registry : Registry) (source : RawEntity) : Core038.DeclarationValidation.Validation EntityDraft :=
  let state := runFields registry (initial source.name) source.fields
  ⟨if state.clean then some ⟨source, state.fields, state.references⟩ else none, state.problems⟩

theorem candidate_source_preserved (registry : Registry) (source : RawEntity) (draft : EntityDraft)
    (candidate : (checkEntity registry source).candidate = some draft) : draft.source = source := by
  dsimp only [checkEntity] at candidate
  split at candidate
  · simp only [Option.some.injEq] at candidate
    subst draft
    rfl
  · simp at candidate

theorem candidate_iff_no_errors (registry : Registry) (source : RawEntity) :
    (checkEntity registry source).candidate.isSome = true ↔ (checkEntity registry source).problems = [] := by
  have clean := run_clean registry (initial source.name) source.fields (by simp [Clean, initial])
  simpa [checkEntity, Clean] using clean

theorem candidate_id_first (registry : Registry) (source : RawEntity) (draft : EntityDraft)
    (candidate : (checkEntity registry source).candidate = some draft) :
    ∃ tail, draft.fields = ("id", .identifier source.name) :: tail := by
  have fieldPrefix := run_fields_prefix registry (initial source.name) source.fields
  dsimp only [checkEntity] at candidate
  split at candidate
  · simp only [Option.some.injEq] at candidate
    subst draft
    simpa [List.IsPrefix, initial, eq_comm] using fieldPrefix
  · simp at candidate

theorem reserved_priority (registry : Registry) (state : FieldState) (source : RawField)
    (identity : source.name = "id") :
    (processField registry state source).fields = state.fields ∧
    (processField registry state source).problems = state.problems ++ [reserved source] := by
  simp [processField, identity, rejectField]

theorem accepted_reference (registry : Registry) (state : FieldState) (source : RawField) (ty : Ty)
    (identity : source.name ≠ "id") (fresh : source.name ∉ state.fields.map Prod.fst)
    (resolved : Resolves registry source.wire ty) (entity : directEntity ty = false)
    (exact : containsExact ty = false) (reference : referenceWire source.wire = true) :
    (processField registry state source).fields = state.fields ++ [(source.name, ty)] ∧
    (processField registry state source).references = state.references ++ [source.name] := by
  rw [process_complete registry state source _ (.accepted state source ty identity fresh resolved entity exact)]
  simp [acceptField, reference]

theorem rejected_does_not_reserve (state : FieldState) (problem : Diagnostic) :
    (rejectField state problem).fields = state.fields ∧
    (rejectField state problem).references = state.references := by
  exact ⟨rfl, rfl⟩

theorem exact_field_rejected (registry : Registry) (state : FieldState) (source : RawField)
    (unit : QuantityUnit) (identity : source.name ≠ "id")
    (fresh : source.name ∉ state.fields.map Prod.fst)
    (resolved : Resolves registry source.wire (.exact unit)) :
    (processField registry state source).fields = state.fields ∧
    (processField registry state source).problems = state.problems ++ [exactField source] := by
  rw [process_complete registry state source _
    (.exact state source (.exact unit) identity fresh resolved rfl rfl)]
  exact ⟨rfl, rfl⟩

theorem option_entity_allowed (registry : Registry) (state : FieldState) (source : RawField)
    (target : String) (fields : List (String × Ty)) (identity : source.name ≠ "id")
    (fresh : source.name ∉ state.fields.map Prod.fst)
    (wire : source.wire = .option (.entity target)) (found : registry.entities target = some fields) :
    (processField registry state source).fields = state.fields ++ [(source.name, .option (.entity target))] := by
  have related : Resolves registry source.wire (.option (.entity target)) := by
    rw [wire]
    exact .option (.entity target fields found) rfl
  rw [process_complete registry state source _
    (.accepted state source (.option (.entity target)) identity fresh related rfl rfl)]
  rfl

structure EntityState where
  items : List EntityDraft := []
  problems : List Diagnostic := []

def processEntity (registry : Registry) (before : EntityState) (source : RawEntity) : EntityState :=
  if source.name ∈ before.items.map (fun draft => draft.source.name) then before
  else
    let checked := checkEntity registry source
    {items := before.items ++ checked.candidate.toList, problems := before.problems ++ checked.problems}

theorem built_entity_skips_fields (registry : Registry) (state : EntityState) (source : RawEntity)
    (built : source.name ∈ state.items.map (fun draft => draft.source.name)) :
    processEntity registry state source = state := by
  simp [processEntity, built]

end Core038.EntityConstruction
