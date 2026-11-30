import Core038.Numeric

/- Independent typed mathematical data. Raw declaration descriptors are not
   admission evidence. Decimal carriers overapproximate machine mantissas;
   input grammar, fixed grids and native library correspondence remain separate.
   No Rust execution or whole-language equivalence is asserted here. -/
namespace Core038.Values

set_option warningAsError true

inductive Primitive where
  | boolean | integer | decimal | text
  deriving DecidableEq, Repr

structure Permissions where
  order : Bool
  add : Bool
  scale : Bool
  ratio : Bool
  deriving DecidableEq, Repr

structure EnumDecl where
  name : String
  members : List String
  digest : List UInt8
  deriving DecidableEq, Repr

structure NominalDecl where
  name : String
  underlying : Primitive
  operations : Permissions
  scale : Option Nat
  digest : List UInt8
  deriving DecidableEq, Repr

-- Native hashes have32 bytes. Unvalidated descriptors are deliberately broader;
-- a later program-admission relation must establish this and declaration laws.
def DigestValid (digest : List UInt8) : Prop := digest.length = 32

def sameNominal (a b : NominalDecl) : Bool := decide (a = b)
def sameEnum (a b : EnumDecl) : Bool := decide (a = b)

inductive QuantityUnit where
  | dimensionless
  | nominal (declaration : NominalDecl)
  deriving DecidableEq, Repr

inductive Ty where
  | boolean | integer | decimal | text
  | option (inner : Ty)
  | enumeration (declaration : EnumDecl)
  | nominal (declaration : NominalDecl)
  | exact (unit : QuantityUnit)
  | identifier (entity : String)
  | entity (name : String)
  deriving DecidableEq, Repr

def isOption : Ty → Bool
  | .option _ => true
  | _ => false

def wellFormed : Ty → Bool
  | .option inner => !isOption inner && wellFormed inner
  | _ => true

inductive PrimitiveValue where
  | boolean (value : Bool)
  | integer (value : Int)
  | decimal (value : Rat)
  | text (value : String)
  deriving DecidableEq, Repr

def primitiveKind : PrimitiveValue → Primitive
  | .boolean _ => .boolean
  | .integer _ => .integer
  | .decimal _ => .decimal
  | .text _ => .text

def primitiveType : PrimitiveValue → Ty
  | .boolean _ => .boolean
  | .integer _ => .integer
  | .decimal _ => .decimal
  | .text _ => .text

-- This is a value carrier, not the stricter28-significant-digit input grammar.
def DecimalCarrier (q : Rat) : Prop :=
  ∃ coefficient : Int, ∃ scale : Nat,
    scale ≤ 28 ∧ q = mkRat coefficient (10 ^ scale)

def PrimitiveWellTyped : PrimitiveValue → Prop
  | .integer value => Core038.IntValid value
  | .decimal value => DecimalCarrier value
  | _ => True

mutual
  inductive Value where
    | primitive (value : PrimitiveValue)
    | enumeration (declaration : EnumDecl) (member : String)
    | nominal (declaration : NominalDecl) (value : PrimitiveValue)
    | identifier (entity id : String)
    | absent (inner : Ty)
    | present (value : Value)
    | entity (name : String) (fields : Fields)
    | exact (unit : QuantityUnit) (value : Rat)
  inductive Fields where
    | nil
    | cons (name : String) (value : Value) (rest : Fields)
end

mutual
  inductive RawValue where
    | boolean (value : Bool)
    | integer (value : Int)
    | decimal (value : Rat)
    | text (value : String)
    | absent
    | entity (fields : RawFields)
    | exact (value : Rat)
  inductive RawFields where
    | nil
    | cons (name : String) (value : RawValue) (rest : RawFields)
end

def typeOf : Value → Ty
  | .primitive value => primitiveType value
  | .enumeration declaration _ => .enumeration declaration
  | .nominal declaration _ => .nominal declaration
  | .identifier entity _ => .identifier entity
  | .absent inner => .option inner
  | .present value => .option (typeOf value)
  | .entity name _ => .entity name
  | .exact unit _ => .exact unit

def erasePrimitive : PrimitiveValue → RawValue
  | .boolean value => .boolean value
  | .integer value => .integer value
  | .decimal value => .decimal value
  | .text value => .text value

mutual
  def erase : Value → RawValue
    | .primitive value => erasePrimitive value
    | .enumeration _ member => .text member
    | .nominal _ value => erasePrimitive value
    | .identifier _ id => .text id
    | .absent _ => .absent
    | .present value => erase value
    | .entity _ fields => .entity (eraseFields fields)
    | .exact _ value => .exact value
  def eraseFields : Fields → RawFields
    | .nil => .nil
    | .cons name value rest => .cons name (erase value) (eraseFields rest)
end

def fieldNames : Fields → List String
  | .nil => []
  | .cons name _ rest => name :: fieldNames rest

def fieldCount : Fields → Nat
  | .nil => 0
  | .cons _ _ rest => 1 + fieldCount rest

def rawNames : RawFields → List String
  | .nil => []
  | .cons name _ rest => name :: rawNames rest

def isAbsent : RawValue → Bool
  | .absent => true
  | _ => false

abbrev Context := String → Option (List (String × Ty))

-- Only a type/data judgment: program declarations, state validity, operations,
-- complete errors and primitive/native refinements are additional obligations.
mutual
  inductive WellTyped (context : Context) : Value → Prop where
    | primitive (value : PrimitiveValue) (valid : PrimitiveWellTyped value) :
        WellTyped context (.primitive value)
    | enumeration (declaration : EnumDecl) (member : String)
        (valid : member ∈ declaration.members) :
        WellTyped context (.enumeration declaration member)
    | nominal (declaration : NominalDecl) (value : PrimitiveValue)
        (kind : primitiveKind value = declaration.underlying)
        (valid : PrimitiveWellTyped value) : WellTyped context (.nominal declaration value)
    | identifier (entity id : String) : WellTyped context (.identifier entity id)
    | absent (inner : Ty) (valid : wellFormed (.option inner) = true) :
        WellTyped context (.absent inner)
    | present (value : Value) (typed : WellTyped context value)
        (valid : wellFormed (.option (typeOf value)) = true) :
        WellTyped context (.present value)
    | entity (name : String) (fields : Fields) (schema : List (String × Ty))
        (declared : context name = some schema) (unique : (schema.map Prod.fst).Nodup)
        (typed : FieldsTyped context fields schema) : WellTyped context (.entity name fields)
    | exact (unit : QuantityUnit) (value : Rat) (valid : Core038.ExactValid value) :
        WellTyped context (.exact unit value)
  inductive FieldsTyped (context : Context) : Fields → List (String × Ty) → Prop where
    | nil : FieldsTyped context .nil []
    | cons {name : String} {value : Value} {rest : Fields} {ty : Ty} {schema : List (String × Ty)}
        (typed : WellTyped context value) (kind : typeOf value = ty)
        (tail : FieldsTyped context rest schema) :
        FieldsTyped context (.cons name value rest) ((name, ty) :: schema)
end

theorem wellFormed_option_iff (t : Ty) :
    wellFormed (.option t) = true ↔ isOption t = false ∧ wellFormed t = true := by
  simp [wellFormed]

theorem nested_option_rejected (t : Ty) : wellFormed (.option (.option t)) = false := by
  simp [wellFormed, isOption]

theorem sameNominal_sound (a b : NominalDecl) (h : sameNominal a b = true) : a = b := by
  simpa [sameNominal] using h

theorem nominal_fields_must_match (a b : NominalDecl) (h : sameNominal a b = true) :
    a.name = b.name ∧ a.underlying = b.underlying ∧ a.operations = b.operations ∧
    a.scale = b.scale ∧ a.digest = b.digest := by
  cases sameNominal_sound a b h
  exact ⟨rfl, rfl, rfl, rfl, rfl⟩

theorem sameEnum_sound (a b : EnumDecl) (h : sameEnum a b = true) : a = b := by
  simpa [sameEnum] using h

theorem primitive_erasure_injective (a b : PrimitiveValue)
    (h : erasePrimitive a = erasePrimitive b) : a = b := by
  cases a <;> cases b <;> simp_all [erasePrimitive]

theorem erase_present (value : Value) : erase (.present value) = erase value := rfl

theorem absent_has_option_type (inner : Ty) : typeOf (.absent inner) = .option inner := rfl

theorem present_has_option_type (value : Value) :
    typeOf (.present value) = .option (typeOf value) := rfl

theorem entity_erasure_names (fields : Fields) :
    rawNames (eraseFields fields) = fieldNames fields := by
  have aux : ∀ (n : Nat) (f : Fields), fieldCount f = n →
      rawNames (eraseFields f) = fieldNames f := by
    intro n
    induction n with
    | zero =>
      intro f h
      cases f with
      | nil => rfl
      | cons name value rest => simp [fieldCount] at h
    | succ n ih =>
      intro f h
      cases f with
      | nil => simp [fieldCount] at h
      | cons name value rest =>
        have tail : fieldCount rest = n := by
          simp only [fieldCount] at h
          omega
        simpa [eraseFields, rawNames, fieldNames] using congrArg (List.cons name) (ih rest tail)
  exact aux (fieldCount fields) fields rfl

theorem fields_typing_complete (context : Context) (fields : Fields)
    (schema : List (String × Ty)) (h : FieldsTyped context fields schema) :
    fieldNames fields = schema.map Prod.fst := by
  induction schema generalizing fields with
  | nil => cases h; rfl
  | cons head tail ih =>
    cases head with
    | mk name ty =>
      cases h with
      | cons typed kind rest => simp [fieldNames, ih _ rest]

theorem well_typed_type (context : Context) (value : Value) (h : WellTyped context value) :
    wellFormed (typeOf value) = true := by
  cases h with
  | primitive p valid => cases p <;> rfl
  | enumeration => rfl
  | nominal => rfl
  | identifier => rfl
  | absent t valid => exact valid
  | present v typed valid => exact valid
  | entity => rfl
  | exact => rfl

theorem nonoptional_not_absent (context : Context) (value : Value)
    (h : WellTyped context value) (nonoptional : isOption (typeOf value) = false) :
    isAbsent (erase value) = false := by
  cases h with
  | primitive p valid => cases p <;> rfl
  | enumeration => rfl
  | nominal n p kind valid => cases p <;> rfl
  | identifier => rfl
  | absent => simp [typeOf, isOption] at nonoptional
  | present => simp [typeOf, isOption] at nonoptional
  | entity => rfl
  | exact => rfl

theorem present_not_absent (context : Context) (value : Value)
    (h : WellTyped context (.present value)) : isAbsent (erase (.present value)) = false := by
  cases h with
  | present v typed valid =>
    exact nonoptional_not_absent context value typed ((wellFormed_option_iff (typeOf value)).mp valid).1

theorem nominal_type_distinct (a b : NominalDecl) (p q : PrimitiveValue) (h : a ≠ b) :
    typeOf (.nominal a p) ≠ typeOf (.nominal b q) := by
  simpa [typeOf] using h

theorem enum_and_id_need_context (d : EnumDecl) (entity member : String) :
    erase (.enumeration d member) = erase (.identifier entity member) ∧
    typeOf (.enumeration d member) ≠ typeOf (.identifier entity member) := by
  exact ⟨rfl, by simp [typeOf]⟩

end Core038.Values
