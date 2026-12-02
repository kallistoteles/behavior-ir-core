import Core038.EntityConstruction

/- Construct name-bound descriptor registries from the actual validation fold.
   A generic byte-digest boundary is explicit; its native SHA256 instantiation
   and whole admission/source correspondence are not assumed proved. -/
namespace Core038.RegistryConstruction
set_option warningAsError true
set_option autoImplicit false
open Core038.Values Core038.TypeResolution Core038.DeclarationValidation
universe u

abbrev Digest := {bytes : List UInt8 // DigestValid bytes}
abbrev ByteHasher := List UInt8 → Digest

def be32 (value : Nat) : List UInt8 :=
  let bounded := min value (2^32 - 1)
  [UInt8.ofNat (bounded / 2^24), UInt8.ofNat (bounded / 2^16),
   UInt8.ofNat (bounded / 2^8), UInt8.ofNat bounded]

def utf8 (value : String) : List UInt8 := value.toUTF8.toList
def encodedString (value : String) : List UInt8 := be32 (utf8 value).length ++ utf8 value

def taggedMessage (tag : String) (body : List UInt8) : List UInt8 := utf8 tag ++ [0] ++ body

def tagged (hasher : ByteHasher) (tag : String) (body : List UInt8) : Digest :=
  hasher (taggedMessage tag body)

def primitiveByte : Primitive → UInt8
  | .boolean => 1
  | .integer => 2
  | .decimal => 3
  | .text => 4

def permissionByte (permissions : Permissions) : UInt8 :=
  UInt8.ofNat ((if permissions.order then 1 else 0) + (if permissions.add then 2 else 0) +
    (if permissions.scale then 4 else 0) + (if permissions.ratio then 8 else 0))

def enumBody (source : RawEnum) : List UInt8 :=
  encodedString source.name ++ be32 source.members.length ++ source.members.flatMap encodedString

def nominalBody (draft : NominalDraft) : List UInt8 :=
  encodedString draft.source.name ++ [primitiveByte draft.underlying, permissionByte draft.operations] ++
    match draft.scale with
    | none => []
    | some scale => [UInt8.ofNat scale]

def enumDescriptor (hasher : ByteHasher) (source : RawEnum) : EnumDecl :=
  source.toDecl (tagged hasher "behavior.enum.v1" (enumBody source)).val

def nominalDescriptor (hasher : ByteHasher) (draft : NominalDraft) : NominalDecl :=
  draft.toDecl (tagged hasher
    (if draft.scale.isSome then "behavior.nominal.fixed.v1" else "behavior.nominal.v1")
    (nominalBody draft)).val

theorem enum_hash_binding (hasher : ByteHasher) (source : RawEnum) :
    (enumDescriptor hasher source).digest =
      (hasher (taggedMessage "behavior.enum.v1" (enumBody source))).val := by rfl

theorem nominal_hash_binding (hasher : ByteHasher) (draft : NominalDraft) :
    (nominalDescriptor hasher draft).digest =
      (hasher (taggedMessage
        (if draft.scale.isSome then "behavior.nominal.fixed.v1" else "behavior.nominal.v1")
        (nominalBody draft))).val := by rfl

theorem permission_byte_exact (permissions : Permissions) :
    (permissionByte permissions).toNat =
      (if permissions.order then 1 else 0) + (if permissions.add then 2 else 0) +
      (if permissions.scale then 4 else 0) + (if permissions.ratio then 8 else 0) := by
  cases permissions with
  | mk order add scale ratio =>
    cases order <;> cases add <;> cases scale <;> cases ratio <;> decide

def lookup {α : Type u} (key : String) : List (String × α) → Option α
  | [] => none
  | (name, value) :: rest => if key = name then some value else lookup key rest

theorem lookup_member {α : Type u} (key : String) (entries : List (String × α)) (value : α)
    (found : lookup key entries = some value) : (key, value) ∈ entries := by
  induction entries with
  | nil => simp [lookup] at found
  | cons entry rest ih =>
    rcases entry with ⟨name, head⟩
    by_cases same : key = name
    · simp [lookup, same] at found
      subst head
      simp [same]
    · simp [lookup, same] at found
      exact List.mem_cons_of_mem _ (ih found)

def ValidPartial (state : Partial) : Prop :=
  (∀ source, source ∈ state.enums → ∀ digest, DigestValid digest → EnumDeclared (source.toDecl digest)) ∧
  (∀ draft, draft ∈ state.nominals → ∀ digest, DigestValid digest → NominalDeclared (draft.toDecl digest))

theorem option_member {α : Type u} (source : Option α) (value : α)
    (member : value ∈ source.toList) : source = some value := by
  cases source with
  | none => simp at member
  | some present =>
    simp only [Option.toList_some, List.mem_singleton] at member
    subst present
    rfl

theorem empty_valid : ValidPartial ({} : Partial) := by
  constructor <;> intro value member <;> simp at member

theorem enum_step_valid (state : Partial) (source : RawEnum) (valid : ValidPartial state) :
    ValidPartial (processEnum state source) := by
  by_cases used : source.name ∈ state.claimed
  · simpa [processEnum, claim, used, ValidPartial] using valid
  · simp only [processEnum, claim, used, ↓reduceIte]
    constructor
    · intro result member digest bounded
      simp only [List.mem_append] at member
      rcases member with old | new
      · exact valid.1 result old digest bounded
      · exact candidate_enum_declared source result (option_member _ _ new) digest bounded
    · exact valid.2

theorem nominal_step_valid (state : Partial) (source : RawNominal) (valid : ValidPartial state) :
    ValidPartial (processNominal state source) := by
  by_cases used : source.name ∈ state.claimed
  · simpa [processNominal, claim, used, ValidPartial] using valid
  · simp only [processNominal, claim, used, ↓reduceIte]
    constructor
    · exact valid.1
    · intro result member digest bounded
      simp only [List.mem_append] at member
      rcases member with old | new
      · exact valid.2 result old digest bounded
      · exact candidate_nominal_declared source result (option_member _ _ new) digest bounded

theorem entity_name_step_valid (state : Partial) (source : String × Core038.Expressions.Location)
    (valid : ValidPartial state) : ValidPartial (processEntityName state source) := by
  by_cases used : source.1 ∈ state.claimed <;>
    simpa [processEntityName, claim, used, ValidPartial] using valid

theorem fold_valid {α : Type u} (step : Partial → α → Partial)
    (preserves : ∀ state input, ValidPartial state → ValidPartial (step state input))
    (state : Partial) (inputs : List α) (valid : ValidPartial state) :
    ValidPartial (inputs.foldl step state) := by
  induction inputs generalizing state with
  | nil => exact valid
  | cons input rest ih => exact ih _ (preserves state input valid)

theorem predeclare_valid (enums : List RawEnum) (nominals : List RawNominal)
    (entities : List (String × Core038.Expressions.Location)) :
    ValidPartial (predeclare enums nominals entities) := by
  exact fold_valid processEntityName entity_name_step_valid _ entities
    (fold_valid processNominal nominal_step_valid _ nominals
      (fold_valid processEnum enum_step_valid {} enums empty_valid))

def registry (hasher : ByteHasher) (state : Partial) : Registry where
  enums := fun name => lookup name (state.enums.map (fun source => (source.name, enumDescriptor hasher source)))
  nominals := fun name => lookup name (state.nominals.map (fun draft => (draft.source.name, nominalDescriptor hasher draft)))
  entities := fun name => if name ∈ state.entities then some [] else none

theorem registry_sound (hasher : ByteHasher) (state : Partial) (valid : ValidPartial state) :
    RegistrySound (registry hasher state) := by
  constructor
  · intro name declaration found
    have pairMember := lookup_member name _ declaration found
    obtain ⟨draft, sourceMember, same⟩ := List.mem_map.mp pairMember
    have names : draft.source.name = name := congrArg Prod.fst same
    have values : nominalDescriptor hasher draft = declaration := congrArg Prod.snd same
    subst declaration
    constructor
    · exact names
    · exact valid.2 draft sourceMember _ (tagged hasher _ _).property
  · intro name declaration found
    have pairMember := lookup_member name _ declaration found
    obtain ⟨source, sourceMember, same⟩ := List.mem_map.mp pairMember
    have names : source.name = name := congrArg Prod.fst same
    have values : enumDescriptor hasher source = declaration := congrArg Prod.snd same
    subst declaration
    constructor
    · exact names
    · exact valid.1 source sourceMember _ (tagged hasher _ _).property

def predeclaredRegistry (hasher : ByteHasher) (enums : List RawEnum) (nominals : List RawNominal)
    (entities : List (String × Core038.Expressions.Location)) : Registry :=
  registry hasher (predeclare enums nominals entities)

theorem predeclared_registry_sound (hasher : ByteHasher) (enums : List RawEnum) (nominals : List RawNominal)
    (entities : List (String × Core038.Expressions.Location)) :
    RegistrySound (predeclaredRegistry hasher enums nominals entities) :=
  registry_sound hasher _ (predeclare_valid enums nominals entities)

theorem predeclared_resolution_declared (hasher : ByteHasher) (enums : List RawEnum) (nominals : List RawNominal)
    (entities : List (String × Core038.Expressions.Location)) (wire : WireType) (ty : Ty)
    (resolved : Resolves (predeclaredRegistry hasher enums nominals entities) wire ty) :
    DeclaredType (predeclaredRegistry hasher enums nominals entities) ty :=
  resolution_declared _ (predeclared_registry_sound hasher enums nominals entities) wire ty resolved

def buildEntities (registry : Registry) (sources : List Core038.EntityConstruction.RawEntity) :
    Core038.EntityConstruction.EntityState :=
  sources.foldl (Core038.EntityConstruction.processEntity registry) {}

def schemaContext (state : Core038.EntityConstruction.EntityState) : Values.Context :=
  fun name => lookup name (state.items.map (fun draft => (draft.source.name, draft.fields)))

theorem schema_lookup_source (state : Core038.EntityConstruction.EntityState) (name : String)
    (fields : List (String × Ty)) (found : schemaContext state name = some fields) :
    ∃ draft, draft ∈ state.items ∧ draft.source.name = name ∧ draft.fields = fields := by
  have member := lookup_member name _ fields found
  obtain ⟨draft, member, same⟩ := List.mem_map.mp member
  exact ⟨draft, member, congrArg Prod.fst same, congrArg Prod.snd same⟩

def DraftIdentity (draft : Core038.EntityConstruction.EntityDraft) : Prop :=
  ∃ tail, draft.fields = ("id", .identifier draft.source.name) :: tail

def EntityStateSound (state : Core038.EntityConstruction.EntityState) : Prop :=
  ∀ draft, draft ∈ state.items → DraftIdentity draft

theorem checked_identity (registry : Registry) (source : Core038.EntityConstruction.RawEntity)
    (draft : Core038.EntityConstruction.EntityDraft)
    (candidate : (Core038.EntityConstruction.checkEntity registry source).candidate = some draft) :
    DraftIdentity draft := by
  have original := Core038.EntityConstruction.candidate_source_preserved registry source draft candidate
  have identity := Core038.EntityConstruction.candidate_id_first registry source draft candidate
  simpa [DraftIdentity, original] using identity

theorem entity_step_sound (registry : Registry) (state : Core038.EntityConstruction.EntityState)
    (source : Core038.EntityConstruction.RawEntity) (sound : EntityStateSound state) :
    EntityStateSound (Core038.EntityConstruction.processEntity registry state source) := by
  by_cases built : source.name ∈ state.items.map (fun draft => draft.source.name)
  · simpa [Core038.EntityConstruction.processEntity, built] using sound
  · simp only [Core038.EntityConstruction.processEntity, built, ↓reduceIte]
    intro draft member
    simp only [List.mem_append] at member
    rcases member with old | new
    · exact sound draft old
    · exact checked_identity registry source draft (option_member _ _ new)

theorem build_entities_sound (registry : Registry) (sources : List Core038.EntityConstruction.RawEntity) :
    EntityStateSound (buildEntities registry sources) := by
  have foldSound : ∀ (inputs : List Core038.EntityConstruction.RawEntity)
      (state : Core038.EntityConstruction.EntityState), EntityStateSound state →
      EntityStateSound (inputs.foldl (Core038.EntityConstruction.processEntity registry) state) := by
    intro inputs
    induction inputs with
    | nil => intro state sound; exact sound
    | cons source rest ih =>
      intro state sound
      exact ih _ (entity_step_sound registry state source sound)
  exact foldSound sources {} (by intro draft member; simp at member)

theorem built_schema_identity (registry : Registry) (sources : List Core038.EntityConstruction.RawEntity)
    (name : String) (fields : List (String × Ty))
    (found : schemaContext (buildEntities registry sources) name = some fields) :
    ∃ tail, fields = ("id", .identifier name) :: tail := by
  obtain ⟨draft, sourceMember, sameName, sameFields⟩ :=
    schema_lookup_source (buildEntities registry sources) name fields found
  obtain ⟨tail, first⟩ := build_entities_sound registry sources draft sourceMember
  exact ⟨tail, by rw [← sameFields, first, sameName]⟩

structure InformationDraft where
  declarations : Partial
  entities : Core038.EntityConstruction.EntityState

def entityNames (entities : List Core038.EntityConstruction.RawEntity) :
    List (String × Core038.Expressions.Location) :=
  entities.map (fun (source : Core038.EntityConstruction.RawEntity) => (source.name, source.location))

def construct (hasher : ByteHasher) (enums : List RawEnum) (nominals : List RawNominal)
    (entities : List Core038.EntityConstruction.RawEntity) : InformationDraft :=
  let declarations := predeclare enums nominals (entityNames entities)
  ⟨declarations, buildEntities (registry hasher declarations) entities⟩

theorem construct_entities (hasher : ByteHasher) (enums : List RawEnum) (nominals : List RawNominal)
    (entities : List Core038.EntityConstruction.RawEntity) :
    (construct hasher enums nominals entities).entities =
      buildEntities (predeclaredRegistry hasher enums nominals (entityNames entities)) entities := by
  rfl

def problems (draft : InformationDraft) : List Diagnostic :=
  draft.declarations.problems ++ draft.entities.problems

def accept (draft : InformationDraft) : Except (List Diagnostic) InformationDraft :=
  if problems draft = [] then .ok draft else .error (problems draft)

theorem errors_prevent_acceptance (draft : InformationDraft) (failed : problems draft ≠ []) :
    accept draft = .error (problems draft) := by
  simp [accept, failed]

theorem constructed_schema_identity (hasher : ByteHasher) (enums : List RawEnum) (nominals : List RawNominal)
    (entities : List Core038.EntityConstruction.RawEntity) (name : String) (fields : List (String × Ty))
    (found : schemaContext (construct hasher enums nominals entities).entities name = some fields) :
    ∃ tail, fields = ("id", .identifier name) :: tail := by
  rw [construct_entities] at found
  exact built_schema_identity _ entities name fields found

theorem construction_registry_sound (hasher : ByteHasher) (enums : List RawEnum) (nominals : List RawNominal)
    (entities : List Core038.EntityConstruction.RawEntity) :
    RegistrySound (registry hasher (construct hasher enums nominals entities).declarations) := by
  exact predeclared_registry_sound hasher enums nominals (entityNames entities)

end Core038.RegistryConstruction
