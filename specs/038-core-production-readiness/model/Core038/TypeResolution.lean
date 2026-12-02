import Core038.EvaluationTyping

/- Independent resolution against a supplied declaration registry. This is the
   type-resolution stage, not wire decoding, declaration construction/hashing,
   whole admission or a Rust correspondence theorem. Errors retain the complete
   message and location; Ref/Id remain distinct until semantic resolution. -/
namespace Core038.TypeResolution
set_option warningAsError true
set_option autoImplicit false
open Core038.Values

inductive WireType where
  | boolean | integer | decimal | text
  | option (inner : WireType)
  | enumeration (name : String)
  | nominal (name : String)
  | exact (name : Option String)
  | identifier (entity : String)
  | reference (entity : String)
  | entity (name : String)
  deriving DecidableEq

structure Registry where
  enums : String → Option EnumDecl
  nominals : String → Option NominalDecl
  entities : Values.Context

structure Diagnostic where
  code : String
  message : String
  location : Core038.Expressions.Location
  deriving DecidableEq

def displayType : Ty → String
  | .boolean => "Bool"
  | .integer => "Int"
  | .decimal => "Decimal"
  | .text => "String"
  | .option inner => "Option<" ++ displayType inner ++ ">"
  | .enumeration e => e.name
  | .nominal n => n.name
  | .exact .dimensionless => "Exact<Decimal>"
  | .exact (.nominal n) => "Exact<" ++ n.name ++ ">"
  | .identifier entity => "Id<" ++ entity ++ ">"
  | .entity name => name

def invalidOption (location : Core038.Expressions.Location) (ty : Ty) : Diagnostic :=
  ⟨"NESTED_OPTION", "`" ++ displayType ty ++ "` is not a valid type", location⟩

def unknownEnum (location : Core038.Expressions.Location) (name : String) : Diagnostic :=
  ⟨"UNKNOWN_TYPE", "unknown enum `" ++ name ++ "`", location⟩

def unknownNominal (location : Core038.Expressions.Location) (name : String) : Diagnostic :=
  ⟨"UNKNOWN_TYPE", "unknown nominal type `" ++ name ++ "`", location⟩

def invalidExact (location : Core038.Expressions.Location) (name : String) : Diagnostic :=
  ⟨"TYPE_MISMATCH", "`exact` needs a decimal-based nominal; `" ++ name ++ "` is not one", location⟩

def unknownEntity (location : Core038.Expressions.Location) (name : String) : Diagnostic :=
  ⟨"UNKNOWN_ENTITY", "unknown entity `" ++ name ++ "`", location⟩

def resolve (registry : Registry) (location : Core038.Expressions.Location) :
    WireType → Except Diagnostic Ty
  | .boolean => .ok .boolean
  | .integer => .ok .integer
  | .decimal => .ok .decimal
  | .text => .ok .text
  | .option inner => do
    let ty ← resolve registry location inner
    if wellFormed (.option ty) then .ok (.option ty)
    else .error (invalidOption location (.option ty))
  | .enumeration name =>
    match registry.enums name with
    | some e => .ok (.enumeration e)
    | none => .error (unknownEnum location name)
  | .nominal name =>
    match registry.nominals name with
    | some n => .ok (.nominal n)
    | none => .error (unknownNominal location name)
  | .exact none => .ok (.exact .dimensionless)
  | .exact (some name) =>
    match registry.nominals name with
    | some n =>
      if n.underlying = .decimal then .ok (.exact (.nominal n))
      else .error (invalidExact location name)
    | none => .error (unknownNominal location name)
  | .identifier name | .reference name =>
    match registry.entities name with
    | some _ => .ok (.identifier name)
    | none => .error (unknownEntity location name)
  | .entity name =>
    match registry.entities name with
    | some _ => .ok (.entity name)
    | none => .error (unknownEntity location name)

-- Independent relational rules do not mention the executable resolver.
inductive Resolves (registry : Registry) : WireType → Ty → Prop where
  | boolean : Resolves registry .boolean .boolean
  | integer : Resolves registry .integer .integer
  | decimal : Resolves registry .decimal .decimal
  | text : Resolves registry .text .text
  | option {wire : WireType} {ty : Ty} (child : Resolves registry wire ty)
      (formed : wellFormed (.option ty) = true) :
      Resolves registry (.option wire) (.option ty)
  | enumeration (name : String) (e : EnumDecl) (found : registry.enums name = some e) :
      Resolves registry (.enumeration name) (.enumeration e)
  | nominal (name : String) (n : NominalDecl) (found : registry.nominals name = some n) :
      Resolves registry (.nominal name) (.nominal n)
  | exact : Resolves registry (.exact none) (.exact .dimensionless)
  | exactNominal (name : String) (n : NominalDecl) (found : registry.nominals name = some n)
      (decimal : n.underlying = .decimal) :
      Resolves registry (.exact (some name)) (.exact (.nominal n))
  | identifier (name : String) (fields : List (String × Ty))
      (found : registry.entities name = some fields) :
      Resolves registry (.identifier name) (.identifier name)
  | reference (name : String) (fields : List (String × Ty))
      (found : registry.entities name = some fields) :
      Resolves registry (.reference name) (.identifier name)
  | entity (name : String) (fields : List (String × Ty))
      (found : registry.entities name = some fields) :
      Resolves registry (.entity name) (.entity name)

def NominalDeclared (n : NominalDecl) : Prop :=
  DigestValid n.digest ∧ Core038.EvaluationTyping.NominalShape n

def EnumDeclared (e : EnumDecl) : Prop :=
  DigestValid e.digest ∧ e.members ≠ [] ∧ e.members.Nodup

-- These are necessary semantic descriptor premises. Digest length is not hash
-- derivation, and a supplied functional registry is not declaration admission.
structure RegistrySound (registry : Registry) : Prop where
  nominals : ∀ name n, registry.nominals name = some n →
    n.name = name ∧ NominalDeclared n
  enums : ∀ name e, registry.enums name = some e →
    e.name = name ∧ EnumDeclared e

def DeclaredType (registry : Registry) : Ty → Prop
  | .boolean | .integer | .decimal | .text | .exact .dimensionless => True
  | .option inner => isOption inner = false ∧ DeclaredType registry inner
  | .enumeration e => registry.enums e.name = some e ∧ EnumDeclared e
  | .nominal n => registry.nominals n.name = some n ∧ NominalDeclared n
  | .exact (.nominal n) => registry.nominals n.name = some n ∧ NominalDeclared n ∧ n.underlying = .decimal
  | .identifier name | .entity name => ∃ fields, registry.entities name = some fields

theorem resolution_complete (registry : Registry) (location : Core038.Expressions.Location)
    (wire : WireType) (ty : Ty) (related : Resolves registry wire ty) :
    resolve registry location wire = .ok ty := by
  induction related with
  | option _ formed ih => simp [resolve, ih, Bind.bind, Except.bind, formed]
  | exactNominal _ _ found decimal => simp [resolve, found, decimal]
  | enumeration _ _ found | nominal _ _ found | identifier _ _ found
  | reference _ _ found | entity _ _ found => simp [resolve, found]
  | boolean | integer | decimal | text | exact => rfl

theorem resolution_sound (registry : Registry) (location : Core038.Expressions.Location)
    (wire : WireType) (ty : Ty) (result : resolve registry location wire = .ok ty) :
    Resolves registry wire ty := by
  induction wire generalizing ty with
  | boolean | integer | decimal | text =>
    simp only [resolve, Except.ok.injEq] at result
    subst ty
    constructor
  | option child ih =>
    cases h : resolve registry location child with
    | error err => simp [resolve, h, Bind.bind, Except.bind] at result
    | ok inner =>
      by_cases formed : wellFormed (.option inner) = true
      · simp [resolve, h, Bind.bind, Except.bind, formed] at result
        subst ty
        exact .option (ih inner h) formed
      · simp [resolve, h, Bind.bind, Except.bind, formed] at result
  | enumeration name =>
    cases h : registry.enums name with
    | none => simp [resolve, h] at result
    | some e =>
      simp [resolve, h] at result
      subst ty
      exact .enumeration name e h
  | nominal name =>
    cases h : registry.nominals name with
    | none => simp [resolve, h] at result
    | some n =>
      simp [resolve, h] at result
      subst ty
      exact .nominal name n h
  | exact name =>
    cases name with
    | none =>
      simp [resolve] at result
      subst ty
      exact .exact
    | some name =>
      cases h : registry.nominals name with
      | none => simp [resolve, h] at result
      | some n =>
        by_cases decimal : n.underlying = .decimal
        · simp [resolve, h, decimal] at result
          subst ty
          exact .exactNominal name n h decimal
        · simp [resolve, h, decimal] at result
  | identifier name | reference name | entity name =>
    cases h : registry.entities name with
    | none => simp [resolve, h] at result
    | some fields =>
      simp [resolve, h] at result
      subst ty
      constructor
      exact h

theorem resolution_exact (registry : Registry) (location : Core038.Expressions.Location)
    (wire : WireType) (ty : Ty) :
    resolve registry location wire = .ok ty ↔ Resolves registry wire ty :=
  ⟨resolution_sound registry location wire ty, resolution_complete registry location wire ty⟩

theorem resolution_declared (registry : Registry) (sound : RegistrySound registry)
    (wire : WireType) (ty : Ty) (related : Resolves registry wire ty) :
    DeclaredType registry ty := by
  induction related with
  | option _ formed ih => exact ⟨(wellFormed_option_iff _).mp formed |>.1, ih⟩
  | enumeration name e found =>
    obtain ⟨same, valid⟩ := sound.enums name e found
    exact ⟨same ▸ found, valid⟩
  | nominal name n found =>
    obtain ⟨same, valid⟩ := sound.nominals name n found
    exact ⟨same ▸ found, valid⟩
  | exactNominal name n found decimal =>
    obtain ⟨same, valid⟩ := sound.nominals name n found
    exact ⟨same ▸ found, valid, decimal⟩
  | identifier _ fields found | reference _ fields found | entity _ fields found => exact ⟨fields, found⟩
  | boolean | integer | decimal | text | exact => trivial

theorem declared_well_formed (registry : Registry) (ty : Ty)
    (declared : DeclaredType registry ty) : wellFormed ty = true := by
  induction ty with
  | option inner ih =>
    obtain ⟨notOption, child⟩ := declared
    simp [wellFormed, notOption, ih child]
  | exact unit => cases unit <;> rfl
  | boolean | integer | decimal | text | enumeration _ | nominal _ | identifier _ | entity _ => rfl

theorem resolution_functional (registry : Registry) (wire : WireType) (a b : Ty)
    (first : Resolves registry wire a) (second : Resolves registry wire b) : a = b := by
  exact Except.ok.inj ((resolution_complete registry {} wire a first).symm.trans
    (resolution_complete registry {} wire b second))

theorem malformed_not_declared (registry : Registry) :
    ¬ DeclaredType registry (.nominal Core038.EvaluationTyping.malformed) := by
  rintro ⟨_,_,shape⟩
  have checked := (Core038.EvaluationTyping.nominal_shape_exact _).mpr shape
  rw [Core038.EvaluationTyping.malformed_shape_rejected] at checked
  contradiction

theorem inner_error_first (registry : Registry) (location : Core038.Expressions.Location)
    (wire : WireType) (err : Diagnostic) (failed : resolve registry location wire = .error err) :
    resolve registry location (.option wire) = .error err := by
  simp [resolve, failed, Bind.bind, Except.bind]

theorem reference_identity (registry : Registry) (location : Core038.Expressions.Location) (name : String) :
    resolve registry location (.reference name) = resolve registry location (.identifier name) := rfl

theorem exact_rejects_nondecimal (registry : Registry) (location : Core038.Expressions.Location)
    (name : String) (n : NominalDecl) (found : registry.nominals name = some n)
    (nondecimal : n.underlying ≠ .decimal) :
    resolve registry location (.exact (some name)) = .error (invalidExact location name) := by
  simp [resolve, found, nondecimal]

theorem nominal_metadata (registry : Registry) (location : Core038.Expressions.Location)
    (name : String) (n : NominalDecl) (found : registry.nominals name = some n) :
    resolve registry location (.nominal name) = .ok (.nominal n) := by
  simp [resolve, found]

theorem nested_unknown_first (registry : Registry) (location : Core038.Expressions.Location)
    (name : String) (missing : registry.enums name = none) :
    resolve registry location (.option (.option (.enumeration name))) =
      .error (unknownEnum location name) := by
  simp [resolve, missing, Bind.bind, Except.bind]

end Core038.TypeResolution
