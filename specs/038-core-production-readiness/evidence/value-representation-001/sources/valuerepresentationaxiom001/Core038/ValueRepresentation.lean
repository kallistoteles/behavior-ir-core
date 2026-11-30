import Core038.ValueDomain

/- Mathematical representation uniqueness at a fixed type and context. This is
   not a native Rust/JSON adapter theorem and grants no execution authority. -/
namespace Core038.Values
set_option warningAsError true

theorem entity_schema_declared (context : Context) (name : String) (fields : Fields)
    (typed : WellTyped context (.entity name fields)) :
    ∃ schema, context name = some schema ∧ FieldsTyped context fields schema := by
  cases typed with
  | entity _ _ schema declared _ fieldTypes => exact ⟨schema, declared, fieldTypes⟩

theorem field_type_matches (context : Context) (name : String) (value : Value) (rest : Fields)
    (ty : Ty) (schema : List (String × Ty))
    (typed : FieldsTyped context (.cons name value rest) ((name, ty) :: schema)) :
    typeOf value = ty := by
  cases typed with
  | cons _ kind _ => exact kind

private def ValueUnique (context : Context) (value : Value) : Prop :=
  ∀ other, WellTyped context other → typeOf value = typeOf other →
    erase value = erase other → value = other

private def FieldsUnique (context : Context) (fields : Fields) (schema : List (String × Ty)) : Prop :=
  ∀ other, FieldsTyped context other schema → eraseFields fields = eraseFields other → fields = other

private theorem primitive_unique (context : Context) (p : PrimitiveValue)
    (_valid : PrimitiveWellTyped p) : ValueUnique context (.primitive p) := by
  intro other _typed ht he
  cases other
  case primitive q => exact congrArg Value.primitive (primitive_erasure_injective p q he)
  all_goals cases p <;> simp [typeOf, primitiveType] at ht

private theorem enumeration_unique (context : Context) (d : EnumDecl) (member : String)
    (_valid : member ∈ d.members) : ValueUnique context (.enumeration d member) := by
  intro other _typed ht he
  cases other
  case primitive q => cases q <;> simp [typeOf, primitiveType] at ht
  case enumeration e s =>
    have hd : d = e := Ty.enumeration.inj ht
    have hs : member = s := RawValue.text.inj he
    cases hd; cases hs; rfl
  all_goals simp [typeOf] at ht

private theorem nominal_unique (context : Context) (d : NominalDecl) (p : PrimitiveValue)
    (_kind : primitiveKind p = d.underlying) (_valid : PrimitiveWellTyped p) :
    ValueUnique context (.nominal d p) := by
  intro other _typed ht he
  cases other
  case primitive q => cases q <;> simp [typeOf, primitiveType] at ht
  case nominal e q =>
    have hd : d = e := Ty.nominal.inj ht
    have hp : p = q := primitive_erasure_injective p q he
    cases hd; cases hp; rfl
  all_goals simp [typeOf] at ht

private theorem identifier_unique (context : Context) (entity id : String) :
    ValueUnique context (.identifier entity id) := by
  intro other _typed ht he
  cases other
  case primitive q => cases q <;> simp [typeOf, primitiveType] at ht
  case identifier e s =>
    have hn : entity = e := Ty.identifier.inj ht
    have hs : id = s := RawValue.text.inj he
    cases hn; cases hs; rfl
  all_goals simp [typeOf] at ht

private theorem absent_unique (context : Context) (inner : Ty)
    (_valid : wellFormed (.option inner) = true) : ValueUnique context (.absent inner) := by
  intro other typed ht he
  cases other
  case primitive q => cases q <;> simp [typeOf, primitiveType] at ht
  case absent t =>
    have h : inner = t := Ty.option.inj ht
    cases h; rfl
  case present v =>
    have impossible := present_not_absent context v typed
    have raw : erase (.present v) = .absent := he.symm
    rw [raw] at impossible
    contradiction
  all_goals simp [typeOf] at ht

private theorem present_unique (context : Context) (value : Value)
    (typed : WellTyped context value) (valid : wellFormed (.option (typeOf value)) = true)
    (ih : ValueUnique context value) : ValueUnique context (.present value) := by
  intro other otherTyped ht he
  cases other
  case primitive q => cases q <;> simp [typeOf, primitiveType] at ht
  case absent t =>
    have impossible := present_not_absent context value (WellTyped.present value typed valid)
    have raw : erase (.present value) = .absent := he
    rw [raw] at impossible
    contradiction
  case present v =>
    cases otherTyped with
    | present _ child _ =>
      exact congrArg Value.present (ih v child (Ty.option.inj ht) he)
  all_goals simp [typeOf] at ht

private theorem entity_unique (context : Context) (name : String) (fields : Fields)
    (schema : List (String × Ty)) (declared : context name = some schema)
    (_unique : (schema.map Prod.fst).Nodup) (_typed : FieldsTyped context fields schema)
    (ih : FieldsUnique context fields schema) : ValueUnique context (.entity name fields) := by
  intro other otherTyped ht he
  cases other
  case primitive q => cases q <;> simp [typeOf, primitiveType] at ht
  case entity otherName otherFields =>
    have hn : name = otherName := Ty.entity.inj ht
    cases hn
    cases otherTyped with
    | entity _ _ otherSchema otherDeclared _ otherFieldsTyped =>
      have hs : schema = otherSchema := Option.some.inj (declared.symm.trans otherDeclared)
      cases hs
      exact congrArg (Value.entity name) (ih otherFields otherFieldsTyped (RawValue.entity.inj he))
  all_goals simp [typeOf] at ht

private theorem exact_unique (context : Context) (unit : QuantityUnit) (value : Rat)
    (_valid : Core038.ExactValid value) : ValueUnique context (.exact unit value) := by
  intro other _typed ht he
  cases other
  case primitive q => cases q <;> simp [typeOf, primitiveType] at ht
  case exact u q =>
    have hu : unit = u := Ty.exact.inj ht
    have hq : value = q := RawValue.exact.inj he
    cases hu; cases hq; rfl
  all_goals simp [typeOf] at ht

private theorem fields_nil_unique (context : Context) : FieldsUnique context .nil [] := by
  intro other typed _raw
  cases typed
  rfl

private theorem fields_cons_unique (context : Context)
    {name : String} {value : Value} {rest : Fields} {ty : Ty} {schema : List (String × Ty)}
    (_typed : WellTyped context value) (kind : typeOf value = ty)
    (_tail : FieldsTyped context rest schema) (valueIH : ValueUnique context value)
    (tailIH : FieldsUnique context rest schema) :
    FieldsUnique context (.cons name value rest) ((name, ty) :: schema) := by
  intro other otherTyped he
  cases other with
  | nil => cases otherTyped
  | cons otherName otherValue otherRest =>
    cases otherTyped with
    | cons headTyped headKind tailTyped =>
      have parts := RawFields.cons.inj he
      have hv : value = otherValue := valueIH otherValue headTyped (kind.trans headKind.symm) parts.2.1
      have hr : rest = otherRest := tailIH otherRest tailTyped parts.2.2
      cases hv; cases hr; rfl

private theorem value_unique_induction (context : Context) {value : Value}
    (typed : WellTyped context value) : ValueUnique context value :=
  WellTyped.rec
    (motive_1 := fun value _ => ValueUnique context value)
    (motive_2 := fun fields schema _ => FieldsUnique context fields schema)
    (primitive_unique context) (enumeration_unique context) (nominal_unique context)
    (identifier_unique context) (absent_unique context) (present_unique context)
    (entity_unique context) (exact_unique context) (fields_nil_unique context)
    (fields_cons_unique context) typed

private theorem fields_unique_induction (context : Context) {fields : Fields}
    {schema : List (String × Ty)} (typed : FieldsTyped context fields schema) :
    FieldsUnique context fields schema :=
  FieldsTyped.rec
    (motive_1 := fun value _ => ValueUnique context value)
    (motive_2 := fun fields schema _ => FieldsUnique context fields schema)
    (primitive_unique context) (enumeration_unique context) (nominal_unique context)
    (identifier_unique context) (absent_unique context) (present_unique context)
    (entity_unique context) (exact_unique context) (fields_nil_unique context)
    (fields_cons_unique context) typed

theorem erasure_unique (context : Context) (a b : Value)
    (ha : WellTyped context a) (hb : WellTyped context b)
    (types : typeOf a = typeOf b) (raw : erase a = erase b) : a = b :=
  value_unique_induction context ha b hb types raw

theorem fields_erasure_unique (context : Context) (a b : Fields) (schema : List (String × Ty))
    (ha : FieldsTyped context a schema) (hb : FieldsTyped context b schema)
    (raw : eraseFields a = eraseFields b) : a = b :=
  fields_unique_induction context ha b hb raw

def Represents (context : Context) (ty : Ty) (raw : RawValue) (value : Value) : Prop :=
  WellTyped context value ∧ typeOf value = ty ∧ erase value = raw

axiom injectedRepresentation : ∀ (context : Context) (ty : Ty) (raw : RawValue) (a b : Value),
  Represents context ty raw a → Represents context ty raw b → a = b
theorem representation_functional (context : Context) (ty : Ty) (raw : RawValue) (a b : Value)
    (ha : Represents context ty raw a) (hb : Represents context ty raw b) : a = b :=
  injectedRepresentation context ty raw a b ha hb

end Core038.Values
