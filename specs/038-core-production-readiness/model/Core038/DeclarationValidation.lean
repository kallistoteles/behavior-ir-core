import Core038.TypeResolution

/- Concrete pre-hash information-model validation. Original wire data and
   partial candidates remain available for diagnostics. A candidate is not an
   admitted module. Digest computation, fields/behavior construction, decoding
   and native correspondence are separate remaining admission obligations. -/
namespace Core038.DeclarationValidation
set_option warningAsError true
set_option autoImplicit false
open Core038.Values Core038.TypeResolution
abbrev Location := Core038.Expressions.Location

structure RawEnum where
  name : String
  members : List String
  location : Location

structure RawNominal where
  name : String
  underlying : WireType
  operations : List String
  scale : Option Nat
  location : Location

structure Validation (α : Type) where
  candidate : Option α
  problems : List Diagnostic

structure NominalDraft where
  source : RawNominal
  underlying : Primitive
  operations : Permissions
  scale : Option Nat

def NominalDraft.toDecl (draft : NominalDraft) (digest : List UInt8) : NominalDecl :=
  ⟨draft.source.name, draft.underlying, draft.operations, draft.scale, digest⟩

def RawEnum.toDecl (source : RawEnum) (digest : List UInt8) : EnumDecl :=
  ⟨source.name, source.members, digest⟩

def problem (location : Location) (code message : String) : Diagnostic :=
  ⟨code, message, location⟩

def duplicate (name : String) (location : Location) : Diagnostic :=
  problem location "DUPLICATE_NAME" ("`" ++ name ++ "` is declared more than once")

def wirePrimitive : WireType → Option Primitive
  | .boolean => some .boolean
  | .integer => some .integer
  | .decimal => some .decimal
  | .text => some .text
  | _ => none

def emptyPermissions : Permissions := ⟨false,false,false,false⟩

def addPermission (name : String) (previous : Permissions) : Option Permissions :=
  match name with
  | "order" => some {previous with order := true}
  | "add" => some {previous with add := true}
  | "scale" => some {previous with scale := true}
  | "ratio" => some {previous with ratio := true}
  | _ => none

def parseOperations (location : Location) : List String → Permissions → Permissions × List Diagnostic
  | [], permissions => (permissions, [])
  | op :: rest, permissions =>
    match addPermission op permissions with
    | some updated => parseOperations location rest updated
    | none =>
      let later := parseOperations location rest permissions
      (later.1, problem location "DECODE_ERROR" ("unknown operation `" ++ op ++ "`") :: later.2)

def anyPermission (permissions : Permissions) : Bool :=
  permissions.order || permissions.add || permissions.scale || permissions.ratio

def numeric (underlying : Primitive) : Bool :=
  decide (underlying = .integer ∨ underlying = .decimal)

def allowed (underlying : Primitive) (permissions : Permissions) : Bool :=
  !anyPermission permissions || numeric underlying

def checkScale (underlying : Primitive) (name : String) (location : Location) :
    Option Nat → Option Nat × List Diagnostic
  | none => (none, [])
  | some scale =>
    if underlying ≠ .decimal then
      (none, [problem location "SCALE_NOT_DECIMAL"
        ("only decimal-based nominals can have a scale (`" ++ name ++ "`)")])
    else if scale ≤ 28 then (some scale, [])
    else (none, [problem location "SCALE_OUT_OF_RANGE"
      ("the scale of `" ++ name ++ "` must be 0–28, not " ++ toString scale)])

def makeNominal (source : RawNominal) (underlying : Primitive) (permissions : Permissions) : NominalDraft :=
  ⟨source, underlying, permissions, (checkScale underlying source.name source.location source.scale).1⟩

def checkNominal (source : RawNominal) : Validation NominalDraft :=
  match wirePrimitive source.underlying with
  | none => ⟨none, [problem source.location "TYPE_MISMATCH"
      ("nominal `" ++ source.name ++ "` must wrap a primitive")]⟩
  | some underlying =>
    let parsed := parseOperations source.location source.operations emptyPermissions
    let validPermissions := allowed underlying parsed.1
    let permissionErrors := if validPermissions then [] else
      [problem source.location "TYPE_MISMATCH"
        ("operations on `" ++ source.name ++ "` require a numeric underlying type")]
    let scaled := checkScale underlying source.name source.location source.scale
    ⟨if parsed.2.isEmpty && validPermissions then some (makeNominal source underlying parsed.1) else none,
      parsed.2 ++ permissionErrors ++ scaled.2⟩

def checkEnum (source : RawEnum) : Validation RawEnum :=
  if source.members = [] then
    ⟨none, [problem source.location "DECODE_ERROR" ("enum `" ++ source.name ++ "` has no values")]⟩
  else if source.members.Nodup then ⟨some source, []⟩
  else ⟨none, [problem source.location "DUPLICATE_NAME" ("enum `" ++ source.name ++ "` repeats a value")]⟩

structure Partial where
  claimed : List String := []
  enums : List RawEnum := []
  nominals : List NominalDraft := []
  entities : List String := []
  problems : List Diagnostic := []

def claim (state : Partial) (name : String) (location : Location) : Partial × Bool :=
  if name ∈ state.claimed then
    ({state with problems := state.problems ++ [duplicate name location]}, false)
  else ({state with claimed := state.claimed ++ [name]}, true)

def processEnum (state : Partial) (source : RawEnum) : Partial :=
  let (claimed, fresh) := claim state source.name source.location
  if fresh then
    let checked := checkEnum source
    {claimed with enums := claimed.enums ++ checked.candidate.toList, problems := claimed.problems ++ checked.problems}
  else claimed

def processNominal (state : Partial) (source : RawNominal) : Partial :=
  let (claimed, fresh) := claim state source.name source.location
  if fresh then
    let checked := checkNominal source
    {claimed with nominals := claimed.nominals ++ checked.candidate.toList, problems := claimed.problems ++ checked.problems}
  else claimed

def processEntityName (state : Partial) (source : String × Location) : Partial :=
  let (claimed, fresh) := claim state source.1 source.2
  if fresh then {claimed with entities := claimed.entities ++ [source.1]} else claimed

def predeclare (enums : List RawEnum) (nominals : List RawNominal)
    (entities : List (String × Location)) : Partial :=
  entities.foldl processEntityName ((nominals.foldl processNominal (enums.foldl processEnum {})))

-- Admission continues only with no accumulated problems. The temporary
-- candidates above deliberately cannot override this gate.
def continueAdmission (state : Partial) : Except (List Diagnostic) Partial :=
  if state.problems = [] then .ok state else .error state.problems

def ScaleValid (underlying : Primitive) (scale : Option Nat) : Prop :=
  ∀ value, scale = some value → underlying = .decimal ∧ value ≤ 28

theorem normalized_scale_valid (underlying : Primitive) (name : String) (location : Location)
    (scale : Option Nat) : ScaleValid underlying (checkScale underlying name location scale).1 := by
  cases scale with
  | none => simp [ScaleValid, checkScale]
  | some value =>
    by_cases small : value ≤ 28 <;>
      cases underlying <;> simp [ScaleValid, checkScale, small]

theorem scale_preserved_without_errors (underlying : Primitive) (name : String) (location : Location)
    (scale : Option Nat) (clean : (checkScale underlying name location scale).2 = []) :
    (checkScale underlying name location scale).1 = scale := by
  cases scale with
  | none => rfl
  | some value =>
    by_cases small : value ≤ 28 <;>
      cases underlying <;> simp [checkScale, small] at clean ⊢

theorem made_nominal_shape (source : RawNominal) (underlying : Primitive) (permissions : Permissions)
    (permitted : allowed underlying permissions = true) (digest : List UInt8) :
    Core038.EvaluationTyping.NominalShape ((makeNominal source underlying permissions).toDecl digest) := by
  change (anyPermission permissions = true → underlying = .integer ∨ underlying = .decimal) ∧
    ScaleValid underlying (checkScale underlying source.name source.location source.scale).1
  constructor
  · intro present
    have alternatives : anyPermission permissions = false ∨ underlying = .integer ∨ underlying = .decimal := by
      simpa [allowed, numeric] using permitted
    rcases alternatives with empty | numeric
    · rw [present] at empty
      contradiction
    · exact numeric
  · exact normalized_scale_valid underlying source.name source.location source.scale

theorem candidate_nominal_declared (source : RawNominal) (draft : NominalDraft)
    (candidate : (checkNominal source).candidate = some draft) (digest : List UInt8)
    (bounded : DigestValid digest) : NominalDeclared (draft.toDecl digest) := by
  cases primitive : wirePrimitive source.underlying with
  | none => simp [checkNominal, primitive] at candidate
  | some underlying =>
    simp [checkNominal, primitive] at candidate
    obtain ⟨⟨_, permitted⟩, same⟩ := candidate
    subst draft
    exact ⟨bounded, made_nominal_shape source underlying _ permitted digest⟩

theorem candidate_source_preserved (source : RawNominal) (draft : NominalDraft)
    (candidate : (checkNominal source).candidate = some draft) : draft.source = source := by
  cases primitive : wirePrimitive source.underlying with
  | none => simp [checkNominal, primitive] at candidate
  | some underlying =>
    simp [checkNominal, primitive] at candidate
    obtain ⟨_, same⟩ := candidate
    subst draft
    rfl

theorem candidate_enum_declared (source result : RawEnum)
    (candidate : (checkEnum source).candidate = some result) (digest : List UInt8)
    (bounded : DigestValid digest) : EnumDeclared (result.toDecl digest) := by
  by_cases empty : source.members = []
  · simp [checkEnum, empty] at candidate
  · by_cases unique : source.members.Nodup
    · have same : source = result := by simpa [checkEnum, empty, unique] using candidate
      subst result
      exact ⟨bounded, empty, unique⟩
    · simp [checkEnum, empty, unique] at candidate

theorem unknown_operation_retained (location : Location) (op : String) (rest : List String)
    (permissions : Permissions) (unknown : addPermission op permissions = none) :
    (parseOperations location (op :: rest) permissions).2 =
      problem location "DECODE_ERROR" ("unknown operation `" ++ op ++ "`") ::
        (parseOperations location rest permissions).2 := by
  simp [parseOperations, unknown]

theorem invalid_enum_still_claims (state : Partial) (source : RawEnum)
    (fresh : source.name ∉ state.claimed) :
    source.name ∈ (processEnum state source).claimed := by
  simp [processEnum, claim, fresh]

theorem claimed_nominal_rejected (state : Partial) (source : RawNominal)
    (used : source.name ∈ state.claimed) :
    (processNominal state source).nominals = state.nominals ∧
    (processNominal state source).problems = state.problems ++ [duplicate source.name source.location] := by
  simp [processNominal, claim, used]

theorem errors_prevent_admission (state : Partial) (failed : state.problems ≠ []) :
    continueAdmission state = .error state.problems := by
  simp [continueAdmission, failed]

theorem clean_continues (state : Partial) (clean : state.problems = []) :
    continueAdmission state = .ok state := by
  simp [continueAdmission, clean]

theorem invalid_scale_retains_candidate (name : String) (location : Location) (scale : Nat) :
    let source : RawNominal := ⟨name, .boolean, [], some scale, location⟩
    (checkNominal source).candidate = some (makeNominal source .boolean emptyPermissions) ∧
      (checkNominal source).problems = [problem location "SCALE_NOT_DECIMAL"
        ("only decimal-based nominals can have a scale (`" ++ name ++ "`)")] := by
  simp [checkNominal, wirePrimitive, parseOperations, allowed, anyPermission, emptyPermissions, checkScale]

end Core038.DeclarationValidation
