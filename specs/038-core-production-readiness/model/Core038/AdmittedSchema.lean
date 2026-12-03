import Core038.CommandConstruction

/- Compose declaration resolution with the actual independent field builders.
   RegistrySound is supplied by the checked declaration construction, not by
   the desired evaluation result. Complete native/context/evaluation refinement
   remains a separate obligation. -/
namespace Core038.AdmittedSchema
set_option warningAsError true
set_option autoImplicit false
open Core038.Values Core038.TypeResolution

def FieldsDeclared (registry : Registry) (fields : List (String × Ty)) : Prop :=
  ∀ field ∈ fields, DeclaredType registry field.2

theorem field_step_declared (registry : Registry) (sound : RegistrySound registry)
    (before : Core038.EntityConstruction.FieldState) (source : Core038.EntityConstruction.RawField)
    (valid : FieldsDeclared registry before.fields) :
    FieldsDeclared registry (Core038.EntityConstruction.processField registry before source).fields := by
  have related := Core038.EntityConstruction.process_sound registry before source
  generalize equation : Core038.EntityConstruction.processField registry before source = after at *
  cases related with
  | reserved _ | repeated _ _ | unresolved _ _ _ _ | entity _ _ _ _ _ | exact _ _ _ _ _ _ =>
    exact valid
  | accepted ty _ _ resolved _ _ =>
    intro field member
    simp only [Core038.EntityConstruction.acceptField, List.mem_append, List.mem_singleton] at member
    rcases member with old | same
    · exact valid field old
    · subst field
      exact resolution_declared registry sound source.wire ty resolved

theorem run_fields_declared (registry : Registry) (sound : RegistrySound registry)
    (before : Core038.EntityConstruction.FieldState) (sources : List Core038.EntityConstruction.RawField)
    (valid : FieldsDeclared registry before.fields) :
    FieldsDeclared registry (Core038.EntityConstruction.runFields registry before sources).fields := by
  induction sources generalizing before with
  | nil => exact valid
  | cons source rest ih => exact ih _ (field_step_declared registry sound before source valid)

theorem initial_declared (registry : Registry) (name : String)
    (declared : ∃ fields, registry.entities name = some fields) :
    FieldsDeclared registry (Core038.EntityConstruction.initial name).fields := by
  intro field member
  simp only [Core038.EntityConstruction.initial, List.mem_singleton] at member
  subst field
  exact declared

theorem entity_candidate_declared (registry : Registry) (sound : RegistrySound registry)
    (source : Core038.EntityConstruction.RawEntity) (draft : Core038.EntityConstruction.EntityDraft)
    (declared : ∃ fields, registry.entities source.name = some fields)
    (candidate : (Core038.EntityConstruction.checkEntity registry source).candidate = some draft) :
    FieldsDeclared registry draft.fields := by
  have valid := run_fields_declared registry sound (Core038.EntityConstruction.initial source.name)
    source.fields (initial_declared registry source.name declared)
  dsimp only [Core038.EntityConstruction.checkEntity] at candidate
  split at candidate
  · simp only [Option.some.injEq] at candidate
    subst draft
    exact valid
  · simp at candidate

def CommandFieldsDeclared (registry : Registry) (fields : List Core038.CommandConstruction.Field) : Prop :=
  ∀ field ∈ fields, DeclaredType registry field.ty

theorem command_resolution_declared (registry : Registry) (sound : RegistrySound registry)
    (before : Core038.CommandConstruction.FieldState) (source : Core038.CommandConstruction.RawField)
    (valid : CommandFieldsDeclared registry before.fields) :
    CommandFieldsDeclared registry (Core038.CommandConstruction.resolveField registry before source).fields := by
  by_cases reference : Core038.EntityConstruction.referenceWire source.wire = true
  · simpa [Core038.CommandConstruction.resolveField, reference, Core038.CommandConstruction.reject] using valid
  · cases outcome : resolve registry source.location source.wire with
    | error problem =>
      simpa [Core038.CommandConstruction.resolveField, reference, outcome, Core038.CommandConstruction.reject] using valid
    | ok ty =>
      by_cases scalar : Core038.CommandConstruction.payloadScalar ty = true
      · simp only [Core038.CommandConstruction.resolveField, reference, outcome, scalar, ↓reduceIte]
        intro field member
        change field ∈ before.fields ++ [⟨source, ty⟩] at member
        rcases List.mem_append.mp member with old | same
        · exact valid field old
        · have equal := List.mem_singleton.mp same
          subst field
          exact resolution_declared registry sound source.wire ty
            (resolution_sound registry source.location source.wire ty outcome)
      · simpa [Core038.CommandConstruction.resolveField, reference, outcome, scalar,
          Core038.CommandConstruction.reject] using valid

theorem command_step_declared (registry : Registry) (sound : RegistrySound registry)
    (before : Core038.CommandConstruction.FieldState) (source : Core038.CommandConstruction.RawField)
    (valid : CommandFieldsDeclared registry before.fields) :
    CommandFieldsDeclared registry (Core038.CommandConstruction.processField registry before source).fields :=
  command_resolution_declared registry sound (Core038.CommandConstruction.claimField before source) source valid

theorem command_run_declared (registry : Registry) (sound : RegistrySound registry)
    (before : Core038.CommandConstruction.FieldState) (sources : List Core038.CommandConstruction.RawField)
    (valid : CommandFieldsDeclared registry before.fields) :
    CommandFieldsDeclared registry (Core038.CommandConstruction.runFields registry before sources).fields := by
  induction sources generalizing before with
  | nil => exact valid
  | cons source rest ih => exact ih _ (command_step_declared registry sound before source valid)

theorem sorted_command_declared (registry : Registry) (fields : List Core038.CommandConstruction.Field)
    (valid : CommandFieldsDeclared registry fields) :
    CommandFieldsDeclared registry (Core038.CommandConstruction.sortedFields fields) := by
  intro field member
  exact valid field ((Core038.CommandConstruction.sorted_fields_permutation fields).mem_iff.mp member)

theorem command_candidate_declared (hasher : Core038.RegistryConstruction.ByteHasher)
    (registry : Registry) (sound : RegistrySound registry) (source : Core038.CommandConstruction.RawCommand)
    (draft : Core038.CommandConstruction.Draft)
    (candidate : (Core038.CommandConstruction.checkCommand hasher registry source).candidate = some draft) :
    CommandFieldsDeclared registry draft.fields := by
  rw [Core038.CommandConstruction.candidate_fields_sorted hasher registry source draft candidate]
  exact sorted_command_declared registry _
    (command_run_declared registry sound {} source.fields (by intro field member; simp at member))

theorem field_well_formed (registry : Registry) (fields : List (String × Ty))
    (valid : FieldsDeclared registry fields) (field : String × Ty) (member : field ∈ fields) :
    wellFormed field.2 = true := declared_well_formed registry field.2 (valid field member)

theorem malformed_field_excluded (registry : Registry) (fields : List (String × Ty))
    (valid : FieldsDeclared registry fields) (name : String) :
    (name, .nominal Core038.EvaluationTyping.malformed) ∉ fields := by
  intro member
  exact malformed_not_declared registry (valid _ member)

open Core038.DeclarationValidation

theorem name_step_prefix (state : Partial) (source : String × Core038.Expressions.Location) :
    state.entities.IsPrefix (processEntityName state source).entities ∧
    state.problems.IsPrefix (processEntityName state source).problems := by
  by_cases used : source.1 ∈ state.claimed <;>
    simp [processEntityName, claim, used, List.IsPrefix]

theorem name_fold_prefix (sources : List (String × Core038.Expressions.Location)) (state : Partial) :
    state.entities.IsPrefix (sources.foldl processEntityName state).entities ∧
    state.problems.IsPrefix (sources.foldl processEntityName state).problems := by
  induction sources generalizing state with
  | nil => simp [List.IsPrefix]
  | cons source rest ih =>
    have first := name_step_prefix state source
    have later := ih (processEntityName state source)
    exact ⟨first.1.trans later.1, first.2.trans later.2⟩

theorem clean_name_step_covers (state : Partial) (source : String × Core038.Expressions.Location)
    (clean : (processEntityName state source).problems = []) :
    source.1 ∈ (processEntityName state source).entities := by
  by_cases used : source.1 ∈ state.claimed
  · simp [processEntityName, claim, used] at clean
  · simp [processEntityName, claim, used]

theorem clean_name_fold_covers (sources : List (String × Core038.Expressions.Location)) (state : Partial)
    (clean : (sources.foldl processEntityName state).problems = [])
    (source : String × Core038.Expressions.Location) (member : source ∈ sources) :
    source.1 ∈ (sources.foldl processEntityName state).entities := by
  induction sources generalizing state with
  | nil => simp at member
  | cons first rest ih =>
    have retained := name_fold_prefix rest (processEntityName state first)
    have firstClean : (processEntityName state first).problems = [] := by
      obtain ⟨suffix, same⟩ := retained.2
      exact (List.append_eq_nil_iff.mp (same.trans clean)).1
    rcases List.mem_cons.mp member with same | later
    · subst source
      have present := clean_name_step_covers state first firstClean
      obtain ⟨suffix, same⟩ := retained.1
      change first.1 ∈ (rest.foldl processEntityName (processEntityName state first)).entities
      rw [← same]
      exact List.mem_append_left suffix present
    · exact ih (processEntityName state first) clean later

theorem clean_predeclared_entity_bound (hasher : Core038.RegistryConstruction.ByteHasher)
    (enums : List RawEnum) (nominals : List RawNominal)
    (entities : List Core038.EntityConstruction.RawEntity)
    (clean : (predeclare enums nominals (Core038.RegistryConstruction.entityNames entities)).problems = [])
    (source : Core038.EntityConstruction.RawEntity) (member : source ∈ entities) :
    (Core038.RegistryConstruction.predeclaredRegistry hasher enums nominals
      (Core038.RegistryConstruction.entityNames entities)).entities source.name = some [] := by
  have mapped : (source.name, source.location) ∈ Core038.RegistryConstruction.entityNames entities :=
    List.mem_map.mpr ⟨source, member, rfl⟩
  have present := clean_name_fold_covers (Core038.RegistryConstruction.entityNames entities)
    (nominals.foldl processNominal (enums.foldl processEnum {})) clean _ mapped
  simp [Core038.RegistryConstruction.predeclaredRegistry, Core038.RegistryConstruction.registry,
    predeclare, present]

def EntityItemsDeclared (registry : Registry) (state : Core038.EntityConstruction.EntityState) : Prop :=
  ∀ draft ∈ state.items, FieldsDeclared registry draft.fields

theorem entity_items_step_declared (registry : Registry) (sound : RegistrySound registry)
    (state : Core038.EntityConstruction.EntityState) (source : Core038.EntityConstruction.RawEntity)
    (valid : EntityItemsDeclared registry state)
    (bound : ∃ fields, registry.entities source.name = some fields) :
    EntityItemsDeclared registry (Core038.EntityConstruction.processEntity registry state source) := by
  by_cases built : source.name ∈ state.items.map (fun draft => draft.source.name)
  · simpa [Core038.EntityConstruction.processEntity, built] using valid
  · simp only [Core038.EntityConstruction.processEntity, built, ↓reduceIte]
    intro draft member
    simp only [List.mem_append] at member
    rcases member with old | new
    · exact valid draft old
    · exact entity_candidate_declared registry sound source draft bound
        (Core038.RegistryConstruction.option_member _ _ new)

theorem build_entities_declared (registry : Registry) (sound : RegistrySound registry)
    (sources : List Core038.EntityConstruction.RawEntity)
    (bound : ∀ source ∈ sources, ∃ fields, registry.entities source.name = some fields) :
    EntityItemsDeclared registry (Core038.RegistryConstruction.buildEntities registry sources) := by
  have foldValid : ∀ (inputs : List Core038.EntityConstruction.RawEntity)
      (state : Core038.EntityConstruction.EntityState), EntityItemsDeclared registry state →
      (∀ source ∈ inputs, ∃ fields, registry.entities source.name = some fields) →
      EntityItemsDeclared registry (inputs.foldl (Core038.EntityConstruction.processEntity registry) state) := by
    intro inputs
    induction inputs with
    | nil => intro state valid _; exact valid
    | cons source rest ih =>
      intro state valid names
      exact ih _ (entity_items_step_declared registry sound state source valid (names source (by simp)))
        (fun child member => names child (List.mem_cons_of_mem _ member))
  exact foldValid sources {} (by intro draft member; simp at member) bound

theorem constructed_fields_declared (hasher : Core038.RegistryConstruction.ByteHasher)
    (enums : List RawEnum) (nominals : List RawNominal) (entities : List Core038.EntityConstruction.RawEntity)
    (clean : Core038.RegistryConstruction.problems
      (Core038.RegistryConstruction.construct hasher enums nominals entities) = [])
    (name : String) (fields : List (String × Ty))
    (found : Core038.RegistryConstruction.schemaContext
      (Core038.RegistryConstruction.construct hasher enums nominals entities).entities name = some fields) :
    FieldsDeclared (Core038.RegistryConstruction.predeclaredRegistry hasher enums nominals
      (Core038.RegistryConstruction.entityNames entities)) fields := by
  have declarationsClean : (predeclare enums nominals
      (Core038.RegistryConstruction.entityNames entities)).problems = [] :=
    (List.append_eq_nil_iff.mp clean).1
  have names : ∀ source ∈ entities, ∃ fields,
      (Core038.RegistryConstruction.predeclaredRegistry hasher enums nominals
        (Core038.RegistryConstruction.entityNames entities)).entities source.name = some fields := by
    intro source member
    exact ⟨[], clean_predeclared_entity_bound hasher enums nominals entities declarationsClean source member⟩
  rw [Core038.RegistryConstruction.construct_entities] at found
  obtain ⟨draft, member, _, sameFields⟩ := Core038.RegistryConstruction.schema_lookup_source _ name fields found
  rw [← sameFields]
  exact build_entities_declared _
    (Core038.RegistryConstruction.predeclared_registry_sound hasher enums nominals
      (Core038.RegistryConstruction.entityNames entities)) entities names draft member

def withEntities (registry : Registry) (entities : Values.Context) : Registry :=
  {registry with entities := entities}

theorem registry_sound_with_entities (registry : Registry) (entities : Values.Context)
    (sound : RegistrySound registry) : RegistrySound (withEntities registry entities) :=
  ⟨sound.nominals, sound.enums⟩

theorem declared_type_entity_transfer (registry : Registry) (entities : Values.Context)
    (covered : ∀ name fields, registry.entities name = some fields → ∃ actual, entities name = some actual)
    (ty : Ty) (declared : DeclaredType registry ty) :
    DeclaredType (withEntities registry entities) ty := by
  induction ty with
  | option inner ih => exact ⟨declared.1, ih declared.2⟩
  | identifier name | entity name =>
    obtain ⟨fields, found⟩ := declared
    exact covered name fields found
  | exact unit => cases unit <;> exact declared
  | boolean | integer | decimal | text | enumeration _ | nominal _ => exact declared

theorem fields_entity_transfer (registry : Registry) (entities : Values.Context)
    (covered : ∀ name fields, registry.entities name = some fields → ∃ actual, entities name = some actual)
    (fields : List (String × Ty)) (valid : FieldsDeclared registry fields) :
    FieldsDeclared (withEntities registry entities) fields := by
  intro field member
  exact declared_type_entity_transfer registry entities covered field.2 (valid field member)

end Core038.AdmittedSchema
