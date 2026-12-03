import Core038.RegistryConstruction
import Init.Data.List.Sort.Lemmas
import Init.Data.String.Lemmas.StringOrder

/- Concrete command-declaration construction against a supplied declaration
   registry. Wire decoding, whole behavior admission, native SHA/compiler/value
   correspondence and whole-Core Safety remain separate obligations. -/
namespace Core038.CommandConstruction
set_option warningAsError true
set_option autoImplicit false
open Core038.Values Core038.TypeResolution
abbrev Location := Core038.Expressions.Location
abbrev RawField := Core038.EntityConstruction.RawField

structure RawCommand where
  name : String
  fields : List RawField
  location : Location

structure Field where
  source : RawField
  ty : Ty

structure FieldState where
  claimed : List String := []
  fields : List Field := []
  problems : List Diagnostic := []

def asciiAlpha (value : Char) : Bool :=
  decide ((65 ≤ value.toNat ∧ value.toNat ≤ 90) ∨ (97 ≤ value.toNat ∧ value.toNat ≤ 122))

def asciiDigit (value : Char) : Bool := decide (48 ≤ value.toNat ∧ value.toNat ≤ 57)

def identifier (value : String) : Bool :=
  match value.toList with
  | [] => false
  | first :: rest => (asciiAlpha first || first == '_') &&
      rest.all (fun value => asciiAlpha value || asciiDigit value || value == '_')

def payloadScalar : Ty → Bool
  | .option inner => !isOption inner && payloadScalar inner
  | .entity _ | .exact _ => false
  | _ => true

def nameProblems (state : FieldState) (source : RawField) : List Diagnostic :=
  (if identifier source.name then [] else
    [⟨"DECODE_ERROR", "command field is not an identifier", source.location⟩]) ++
  (if source.name ∈ state.claimed then
    [⟨"DUPLICATE_NAME", "command field `" ++ source.name ++ "` is repeated", source.location⟩] else [])

def claimField (state : FieldState) (source : RawField) : FieldState :=
  {state with
    claimed := if source.name ∈ state.claimed then state.claimed else state.claimed ++ [source.name]
    problems := state.problems ++ nameProblems state source}

def reject (state : FieldState) (problem : Diagnostic) : FieldState :=
  {state with problems := state.problems ++ [problem]}

def referenceProblem (source : RawField) : Diagnostic :=
  ⟨"TYPE_MISMATCH", "Ref is not a command payload type; use inert Id", source.location⟩

def scalarProblem (source : RawField) : Diagnostic :=
  ⟨"TYPE_MISMATCH", "command payload fields must be supported stored scalar types", source.location⟩

def resolveField (registry : Registry) (state : FieldState) (source : RawField) : FieldState :=
  if Core038.EntityConstruction.referenceWire source.wire then reject state (referenceProblem source)
  else match resolve registry source.location source.wire with
  | .error problem => reject state problem
  | .ok ty => if payloadScalar ty then
      {state with fields := state.fields ++ [⟨source, ty⟩]}
    else reject state (scalarProblem source)

def processField (registry : Registry) (state : FieldState) (source : RawField) : FieldState :=
  resolveField registry (claimField state source) source

theorem resolve_claims (registry : Registry) (state : FieldState) (source : RawField) :
    (resolveField registry state source).claimed = state.claimed := by
  by_cases reference : Core038.EntityConstruction.referenceWire source.wire = true
  · simp [resolveField, reference, reject]
  · cases outcome : resolve registry source.location source.wire with
    | error problem => simp [resolveField, reference, outcome, reject]
    | ok ty =>
      by_cases scalar : payloadScalar ty = true <;> simp [resolveField, reference, outcome, scalar, reject]

theorem name_reserved (registry : Registry) (state : FieldState) (source : RawField) :
    source.name ∈ (processField registry state source).claimed := by
  rw [processField, resolve_claims]
  by_cases used : source.name ∈ state.claimed <;> simp [claimField, used]

theorem resolve_problems_prefix (registry : Registry) (state : FieldState) (source : RawField) :
    state.problems.IsPrefix (resolveField registry state source).problems := by
  by_cases reference : Core038.EntityConstruction.referenceWire source.wire = true
  · simp [resolveField, reference, reject, List.IsPrefix]
  · cases outcome : resolve registry source.location source.wire with
    | error problem => simp [resolveField, reference, outcome, reject, List.IsPrefix]
    | ok ty =>
      by_cases scalar : payloadScalar ty = true <;>
        simp [resolveField, reference, outcome, scalar, reject, List.IsPrefix]

theorem named_problems_prefix (registry : Registry) (state : FieldState) (source : RawField) :
    (state.problems ++ nameProblems state source).IsPrefix (processField registry state source).problems :=
  resolve_problems_prefix registry (claimField state source) source

theorem problems_prefix (registry : Registry) (state : FieldState) (source : RawField) :
    state.problems.IsPrefix (processField registry state source).problems := by
  have named : state.problems.IsPrefix (state.problems ++ nameProblems state source) := by
    simp [List.IsPrefix]
  exact named.trans (named_problems_prefix registry state source)

theorem reference_priority (registry : Registry) (state : FieldState) (source : RawField)
    (reference : Core038.EntityConstruction.referenceWire source.wire = true) :
    (processField registry state source).fields = state.fields ∧
    (processField registry state source).problems =
      (state.problems ++ nameProblems state source) ++ [referenceProblem source] := by
  simp [processField, resolveField, reference, reject, claimField]

theorem accepted_field (registry : Registry) (state : FieldState) (source : RawField) (ty : Ty)
    (notReference : Core038.EntityConstruction.referenceWire source.wire = false)
    (resolved : resolve registry source.location source.wire = .ok ty)
    (scalar : payloadScalar ty = true) :
    (processField registry state source).fields = state.fields ++ [⟨source, ty⟩] ∧
    (processField registry state source).problems = state.problems ++ nameProblems state source := by
  simp [processField, resolveField, notReference, resolved, scalar, claimField]

def runFields (registry : Registry) (state : FieldState) (sources : List RawField) : FieldState :=
  sources.foldl (processField registry) state

theorem run_problems_prefix (registry : Registry) (state : FieldState) (sources : List RawField) :
    state.problems.IsPrefix (runFields registry state sources).problems := by
  induction sources generalizing state with
  | nil => simp [runFields]
  | cons source rest ih => exact (problems_prefix registry state source).trans (ih _)

def sortedFields (fields : List Field) : List Field :=
  fields.mergeSort (fun a b => decide (a.source.name ≤ b.source.name))

theorem sorted_fields_permutation (fields : List Field) : (sortedFields fields).Perm fields :=
  List.mergeSort_perm fields _

theorem sorted_fields_ordered (fields : List Field) :
    (sortedFields fields).Pairwise (fun a b => a.source.name ≤ b.source.name) := by
  have ordered := List.pairwise_mergeSort (le := fun (a b : Field) => decide (a.source.name ≤ b.source.name))
    (by
      intro a b c ab bc
      simp only [decide_eq_true_eq] at ab bc ⊢
      exact Std.le_trans ab bc)
    (by
      intro a b
      simp only [Bool.or_eq_true, decide_eq_true_eq]
      exact (Std.le_total : a.source.name ≤ b.source.name ∨ b.source.name ≤ a.source.name)) fields
  simpa only [sortedFields, decide_eq_true_eq] using ordered

def count (value : Nat) : Except Unit (List UInt8) :=
  if value ≤ 2^32 - 1 then .ok (Core038.RegistryConstruction.be32 value) else .error ()

theorem count_exact (value : Nat) (bounded : value ≤ 2^32 - 1) :
    count value = .ok (Core038.RegistryConstruction.be32 value) := by simp [count, bounded]

theorem count_rejects (value : Nat) (large : 2^32 - 1 < value) : count value = .error () := by
  simp [count, Nat.not_le.mpr large]

def encodedString (value : String) : Except Unit (List UInt8) := do
  let header ← count (Core038.RegistryConstruction.utf8 value).length
  pure (header ++ Core038.RegistryConstruction.utf8 value)

def encodedType : Ty → Except Unit (List UInt8)
  | .boolean => .ok [1]
  | .integer => .ok [2]
  | .decimal => .ok [3]
  | .text => .ok [4]
  | .option inner => do
    let bytes ← encodedType inner
    pure (16 :: bytes)
  | .enumeration declaration => .ok (32 :: declaration.digest)
  | .nominal declaration => .ok (34 :: declaration.digest)
  | .exact .dimensionless => .ok [36]
  | .exact (.nominal declaration) => .ok (35 :: declaration.digest)
  | .identifier entity => do
    let bytes ← encodedString entity
    pure (33 :: bytes)
  | .entity entity => do
    let bytes ← encodedString entity
    pure (48 :: bytes)

def encodedFields : List Field → Except Unit (List UInt8)
  | [] => .ok []
  | field :: rest => do
    let label ← encodedString field.source.name
    let ty ← encodedType field.ty
    let remaining ← encodedFields rest
    pure (label ++ ty ++ remaining)

def commandBody (source : RawCommand) (fields : List Field) : Except Unit (List UInt8) := do
  let label ← encodedString source.name
  let size ← count fields.length
  let body ← encodedFields fields
  pure (label ++ size ++ body)

def commandMessage (source : RawCommand) (fields : List Field) : Except Unit (List UInt8) := do
  let body ← commandBody source fields
  pure (Core038.RegistryConstruction.taggedMessage "behavior.command_declaration.v1" body)

theorem message_domain (source : RawCommand) (fields : List Field) (body : List UInt8)
    (encoded : commandBody source fields = .ok body) :
    commandMessage source fields = .ok
      (Core038.RegistryConstruction.taggedMessage "behavior.command_declaration.v1" body) := by
  simp [commandMessage, encoded, Bind.bind, Except.bind, pure, Except.pure]

structure Draft where
  source : RawCommand
  fields : List Field
  message : List UInt8
  digest : Core038.RegistryConstruction.Digest

def encodingProblem (source : RawCommand) : Diagnostic :=
  ⟨"ENCODING_LIMIT", "length or count exceeds u32 encoding", source.location⟩

def checkCommand (hasher : Core038.RegistryConstruction.ByteHasher) (registry : Registry)
    (source : RawCommand) : Core038.DeclarationValidation.Validation Draft :=
  let state := runFields registry {} source.fields
  if state.problems = [] then
    let fields := sortedFields state.fields
    match commandMessage source fields with
    | .error () => ⟨none, [encodingProblem source]⟩
    | .ok message => ⟨some ⟨source, fields, message, hasher message⟩, []⟩
  else ⟨none, state.problems⟩

theorem field_errors_prevent_candidate (hasher : Core038.RegistryConstruction.ByteHasher)
    (registry : Registry) (source : RawCommand)
    (failed : (runFields registry {} source.fields).problems ≠ []) :
    (checkCommand hasher registry source).candidate = none ∧
    (checkCommand hasher registry source).problems = (runFields registry {} source.fields).problems := by
  simp [checkCommand, failed]

theorem encoded_candidate (hasher : Core038.RegistryConstruction.ByteHasher) (registry : Registry)
    (source : RawCommand) (message : List UInt8)
    (clean : (runFields registry {} source.fields).problems = [])
    (encoded : commandMessage source (sortedFields (runFields registry {} source.fields).fields) = .ok message) :
    (checkCommand hasher registry source).candidate =
      some ⟨source, sortedFields (runFields registry {} source.fields).fields, message, hasher message⟩ := by
  simp [checkCommand, clean, encoded]

theorem encoding_error_propagates (hasher : Core038.RegistryConstruction.ByteHasher) (registry : Registry)
    (source : RawCommand) (clean : (runFields registry {} source.fields).problems = [])
    (failed : commandMessage source (sortedFields (runFields registry {} source.fields).fields) = .error ()) :
    (checkCommand hasher registry source).candidate = none ∧
    (checkCommand hasher registry source).problems = [encodingProblem source] := by
  simp [checkCommand, clean, failed]

theorem candidate_source_preserved (hasher : Core038.RegistryConstruction.ByteHasher) (registry : Registry)
    (source : RawCommand) (draft : Draft)
    (candidate : (checkCommand hasher registry source).candidate = some draft) : draft.source = source := by
  dsimp only [checkCommand] at candidate
  split at candidate
  · split at candidate
    · simp at candidate
    · simp only [Option.some.injEq] at candidate
      subst draft
      rfl
  · simp at candidate

theorem candidate_fields_sorted (hasher : Core038.RegistryConstruction.ByteHasher) (registry : Registry)
    (source : RawCommand) (draft : Draft)
    (candidate : (checkCommand hasher registry source).candidate = some draft) :
    draft.fields = sortedFields (runFields registry {} source.fields).fields := by
  dsimp only [checkCommand] at candidate
  split at candidate
  · split at candidate
    · simp at candidate
    · simp only [Option.some.injEq] at candidate
      subst draft
      rfl
  · simp at candidate

theorem candidate_digest_binding (hasher : Core038.RegistryConstruction.ByteHasher) (registry : Registry)
    (source : RawCommand) (draft : Draft)
    (candidate : (checkCommand hasher registry source).candidate = some draft) :
    draft.digest = hasher draft.message := by
  dsimp only [checkCommand] at candidate
  split at candidate
  · split at candidate
    · simp at candidate
    · simp only [Option.some.injEq] at candidate
      subst draft
      rfl
  · simp at candidate

structure NameGroups where
  enums : List (String × Location) := []
  nominals : List (String × Location) := []
  entities : List (String × Location) := []
  derived : List (String × Location) := []
  invariants : List (String × Location) := []
  globals : List (String × Location) := []
  constraints : List (String × Location) := []
  actions : List (String × Location) := []
  reads : List (String × Location) := []

def nameSources (groups : NameGroups) (commands : List RawCommand) : List (String × Location) :=
  groups.enums ++ groups.nominals ++ groups.entities ++ groups.derived ++ groups.invariants ++
    groups.globals ++ groups.constraints ++ groups.actions ++ groups.reads ++
    commands.map (fun source => (source.name, source.location))

theorem name_sources_exact (groups : NameGroups) (commands : List RawCommand) :
    nameSources groups commands = groups.enums ++ groups.nominals ++ groups.entities ++ groups.derived ++
      groups.invariants ++ groups.globals ++ groups.constraints ++ groups.actions ++ groups.reads ++
      commands.map (fun source => (source.name, source.location)) := by rfl

structure NameState where
  claimed : List String := []
  problems : List Diagnostic := []

def nameStep (state : NameState) (input : String × Location) : NameState :=
  let invalid := if identifier input.1 then [] else
    [⟨"DECODE_ERROR", "name is not an identifier", input.2⟩]
  let duplicate := if input.1 ∈ state.claimed then
    [⟨"DUPLICATE_NAME", "`" ++ input.1 ++ "` is declared more than once", input.2⟩] else []
  ⟨if input.1 ∈ state.claimed then state.claimed else state.claimed ++ [input.1],
   state.problems ++ invalid ++ duplicate⟩

theorem namespace_name_reserved (state : NameState) (input : String × Location) :
    input.1 ∈ (nameStep state input).claimed := by
  by_cases used : input.1 ∈ state.claimed <;> simp [nameStep, used]

theorem duplicate_namespace_error (state : NameState) (input : String × Location)
    (duplicate : input.1 ∈ state.claimed) :
    (nameStep state input).problems =
      state.problems ++ (if identifier input.1 then [] else
        [⟨"DECODE_ERROR", "name is not an identifier", input.2⟩]) ++
        [⟨"DUPLICATE_NAME", "`" ++ input.1 ++ "` is declared more than once", input.2⟩] := by
  simp [nameStep, duplicate]

def namespaceProblems (commandProfile : Bool) (groups : NameGroups) (commands : List RawCommand) : List Diagnostic :=
  if commandProfile then ((nameSources groups commands).foldl nameStep {}).problems else []

theorem legacy_namespace_unchanged (groups : NameGroups) (commands : List RawCommand) :
    namespaceProblems false groups commands = [] := by rfl

structure CommandsState where
  items : String → Option Draft := fun _ => none
  problems : List Diagnostic := []

def processCommand (hasher : Core038.RegistryConstruction.ByteHasher) (registry : Registry)
    (state : CommandsState) (source : RawCommand) : CommandsState :=
  let checked := checkCommand hasher registry source
  { items := match checked.candidate with
      | none => state.items
      | some draft => fun key => if key = source.name then some draft else state.items key
    problems := state.problems ++ checked.problems }

theorem successful_command_installed (hasher : Core038.RegistryConstruction.ByteHasher) (registry : Registry)
    (state : CommandsState) (source : RawCommand) (draft : Draft)
    (candidate : (checkCommand hasher registry source).candidate = some draft) :
    (processCommand hasher registry state source).items source.name = some draft := by
  simp [processCommand, candidate]

theorem rejected_command_keeps_items (hasher : Core038.RegistryConstruction.ByteHasher) (registry : Registry)
    (state : CommandsState) (source : RawCommand)
    (candidate : (checkCommand hasher registry source).candidate = none) :
    (processCommand hasher registry state source).items = state.items := by
  simp [processCommand, candidate]

theorem command_problems_prefix (hasher : Core038.RegistryConstruction.ByteHasher) (registry : Registry)
    (state : CommandsState) (source : RawCommand) :
    state.problems.IsPrefix (processCommand hasher registry state source).problems := by
  simp [processCommand, List.IsPrefix]

def construct (hasher : Core038.RegistryConstruction.ByteHasher) (registry : Registry)
    (informationProblems : List Diagnostic) (commandProfile : Bool) (groups : NameGroups)
    (commands : List RawCommand) : CommandsState :=
  if informationProblems = [] then
    commands.foldl (processCommand hasher registry)
      {problems := namespaceProblems commandProfile groups commands}
  else {problems := informationProblems}

theorem information_errors_skip (hasher : Core038.RegistryConstruction.ByteHasher) (registry : Registry)
    (informationProblems : List Diagnostic) (commandProfile : Bool) (groups : NameGroups)
    (commands : List RawCommand) (failed : informationProblems ≠ []) :
    (construct hasher registry informationProblems commandProfile groups commands).items = (fun _ => none) ∧
    (construct hasher registry informationProblems commandProfile groups commands).problems = informationProblems := by
  simp [construct, failed]

def accept (state : CommandsState) : Except (List Diagnostic) CommandsState :=
  if state.problems = [] then .ok state else .error state.problems

theorem errors_prevent_acceptance (state : CommandsState) (failed : state.problems ≠ []) :
    accept state = .error state.problems := by simp [accept, failed]

end Core038.CommandConstruction
