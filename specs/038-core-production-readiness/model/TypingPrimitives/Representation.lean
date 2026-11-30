import Core038.TypingIdentity
import Core038.TypingCheck
import Core038.TypingRules

set_option warningAsError true
set_option autoImplicit false
set_option linter.unusedSimpArgs false
set_option maxHeartbeats 2000000

open Aeneas Aeneas.Std
namespace Core038.TypingRepresentation

def primitive : behavior_core.semantic.types.Prim → Core038.Values.Primitive
  | .PrimBool => .boolean
  | .Int => .integer
  | .Decimal => .decimal
  | .String => .text

theorem primitive_injective : Function.Injective primitive := by
  intro a b h
  cases a <;> cases b <;> simp_all [primitive]

def permissionMask (p : Core038.Values.Permissions) : Nat :=
  (if p.order then 1 else 0) + (if p.add then 2 else 0) +
  (if p.scale then 4 else 0) + (if p.ratio then 8 else 0)

theorem permissionMask_injective : Function.Injective permissionMask := by
  intro a b h
  rcases a with ⟨ao, aa, ascale, ar⟩
  rcases b with ⟨bo, ba, bs, br⟩
  cases ao <;> cases aa <;> cases ascale <;> cases ar <;>
    cases bo <;> cases ba <;> cases bs <;> cases br <;>
    simp_all [permissionMask]

theorem permissionMask_bound (p : Core038.Values.Permissions) : permissionMask p < 16 := by
  rcases p with ⟨o, a, s, r⟩
  cases o <;> cases a <;> cases s <;> cases r <;> decide

theorem scalar_nat_injective : Function.Injective (fun (a : U8) => a.val) := by
  intro a b h
  exact UScalar.eq_of_val_eq h

theorem byte_nat_injective : Function.Injective UInt8.toNat := by
  intro a b h
  exact UInt8.toNat_inj.mp h

theorem map_injective {α β : Type} (f : α → β) (injective : Function.Injective f) :
    Function.Injective (List.map f) := by
  intro a
  induction a with
  | nil => intro b h; cases b <;> simp_all
  | cons x xs ih =>
    intro b h
    cases b with
    | nil => simp at h
    | cons y ys =>
      simp only [List.map_cons, List.cons.injEq] at h
      have heads := injective h.1
      have tails := ih h.2
      subst heads; subst tails; rfl

theorem option_map_injective {α β : Type} (f : α → β) (injective : Function.Injective f) :
    Function.Injective (Option.map f) := by
  intro a b h
  cases a with
  | none => cases b <;> simp_all
  | some x =>
    cases b with
    | none => simp at h
    | some y =>
      simp only [Option.map_some, Option.some.injEq] at h
      exact congrArg some (injective h)

/- Full field relations, never digest-only or pointer-only identities.
   Permissions have an exact numeric encoding, so upper bits cannot disappear.
   Scales remain complete Nat values here; admission's ≤28 law is separate. -/
structure NominalRep (native : behavior_core.semantic.types.NominalInfo) (model : Core038.Values.NominalDecl) : Prop where
  name_eq : native.name = model.name
  primitive_eq : primitive native.underlying = model.underlying
  operations_eq : native.ops.val = permissionMask model.operations
  scale_eq : native.scale.map (fun a => a.val) = model.scale
  digest_eq : native.hash.val.map (fun a => a.val) = model.digest.map UInt8.toNat

structure EnumRep (native : behavior_core.semantic.types.EnumInfo) (model : Core038.Values.EnumDecl) : Prop where
  name_eq : native.name = model.name
  members_eq : native.values.val = model.members
  digest_eq : native.hash.val.map (fun a => a.val) = model.digest.map UInt8.toNat

theorem nominal_native_unique {a b : behavior_core.semantic.types.NominalInfo} {m : Core038.Values.NominalDecl}
    (ha : NominalRep a m) (hb : NominalRep b m) : a = b := by
  have names := ha.name_eq.trans hb.name_eq.symm
  have kinds := primitive_injective (ha.primitive_eq.trans hb.primitive_eq.symm)
  have operations := scalar_nat_injective (ha.operations_eq.trans hb.operations_eq.symm)
  have scales := option_map_injective (fun (x : U8) => x.val) scalar_nat_injective
    (ha.scale_eq.trans hb.scale_eq.symm)
  have digests := Aeneas.Std.Array.ext a.hash b.hash
    (map_injective (fun (x : U8) => x.val) scalar_nat_injective
      (ha.digest_eq.trans hb.digest_eq.symm))
  cases a; cases b; simp_all

theorem nominal_model_unique {n : behavior_core.semantic.types.NominalInfo} {a b : Core038.Values.NominalDecl}
    (ha : NominalRep n a) (hb : NominalRep n b) : a = b := by
  have names := ha.name_eq.symm.trans hb.name_eq
  have kinds := ha.primitive_eq.symm.trans hb.primitive_eq
  have operations := permissionMask_injective (ha.operations_eq.symm.trans hb.operations_eq)
  have scales := ha.scale_eq.symm.trans hb.scale_eq
  have digests := map_injective UInt8.toNat byte_nat_injective (ha.digest_eq.symm.trans hb.digest_eq)
  cases a; cases b; simp_all

theorem enum_native_unique {a b : behavior_core.semantic.types.EnumInfo} {m : Core038.Values.EnumDecl}
    (ha : EnumRep a m) (hb : EnumRep b m) : a = b := by
  have names := ha.name_eq.trans hb.name_eq.symm
  have members := alloc.vec.Vec.ext a.values b.values (ha.members_eq.trans hb.members_eq.symm)
  have digests := Aeneas.Std.Array.ext a.hash b.hash
    (map_injective (fun (x : U8) => x.val) scalar_nat_injective
      (ha.digest_eq.trans hb.digest_eq.symm))
  cases a; cases b; simp_all

theorem enum_model_unique {n : behavior_core.semantic.types.EnumInfo} {a b : Core038.Values.EnumDecl}
    (ha : EnumRep n a) (hb : EnumRep n b) : a = b := by
  have names := ha.name_eq.symm.trans hb.name_eq
  have members := ha.members_eq.symm.trans hb.members_eq
  have digests := map_injective UInt8.toNat byte_nat_injective (ha.digest_eq.symm.trans hb.digest_eq)
  cases a; cases b; simp_all

inductive UnitRep : behavior_core.semantic.types.QuantityUnit → Core038.Values.QuantityUnit → Prop where
  | dimensionless : UnitRep .Dimensionless .dimensionless
  | nominal {n : alloc.sync.Arc behavior_core.semantic.types.NominalInfo} {m : Core038.Values.NominalDecl}
      (metadata : NominalRep n.value m) : UnitRep (.Nominal n) (.nominal m)

inductive Represents : behavior_core.semantic.types.Type → Core038.Values.Ty → Prop where
  | boolean : Represents .BoolType .boolean
  | integer : Represents .Int .integer
  | decimal : Represents .Decimal .decimal
  | text : Represents .String .text
  | option {n m} (inner : Represents n m) : Represents (.Option n) (.option m)
  | enumeration {n : alloc.sync.Arc behavior_core.semantic.types.EnumInfo} {m : Core038.Values.EnumDecl}
      (metadata : EnumRep n.value m) : Represents (.Enum n) (.enumeration m)
  | nominal {n : alloc.sync.Arc behavior_core.semantic.types.NominalInfo} {m : Core038.Values.NominalDecl}
      (metadata : NominalRep n.value m) : Represents (.Nominal n) (.nominal m)
  | exact {n m} (unit : UnitRep n m) : Represents (.Exact n) (.exact m)
  | identifier (label : String) : Represents (.Id label) (.identifier label)
  | entity (label : String) : Represents (.Entity label) (.entity label)

theorem unit_native_unique {a b : behavior_core.semantic.types.QuantityUnit} {m : Core038.Values.QuantityUnit}
    (ha : UnitRep a m) (hb : UnitRep b m) : a = b := by
  cases ha with
  | dimensionless => cases hb; rfl
  | nominal h₁ =>
    cases hb with
    | nominal h₂ =>
      simp only [behavior_core.semantic.types.QuantityUnit.Nominal.injEq, Core038.TypingIdentity.arc_eq_iff]
      exact nominal_native_unique h₁ h₂

theorem unit_model_unique {n : behavior_core.semantic.types.QuantityUnit} {a b : Core038.Values.QuantityUnit}
    (ha : UnitRep n a) (hb : UnitRep n b) : a = b := by
  cases ha with
  | dimensionless => cases hb; rfl
  | nominal h₁ =>
    cases hb with
    | nominal h₂ =>
      exact congrArg Core038.Values.QuantityUnit.nominal (nominal_model_unique h₁ h₂)

theorem native_unique {a b : behavior_core.semantic.types.Type} {m : Core038.Values.Ty}
    (ha : Represents a m) (hb : Represents b m) : a = b := by
  induction ha generalizing b with
  | option _ ih => cases hb with | option h => exact congrArg behavior_core.semantic.types.Type.Option (ih h)
  | enumeration h₁ =>
    cases hb with
    | enumeration h₂ =>
      simp only [behavior_core.semantic.types.Type.Enum.injEq, Core038.TypingIdentity.arc_eq_iff]
      exact enum_native_unique h₁ h₂
  | nominal h₁ =>
    cases hb with
    | nominal h₂ =>
      simp only [behavior_core.semantic.types.Type.Nominal.injEq, Core038.TypingIdentity.arc_eq_iff]
      exact nominal_native_unique h₁ h₂
  | exact h₁ => cases hb with | exact h₂ => exact congrArg behavior_core.semantic.types.Type.Exact (unit_native_unique h₁ h₂)
  | _ => cases hb; rfl

theorem model_unique {n : behavior_core.semantic.types.Type} {a b : Core038.Values.Ty}
    (ha : Represents n a) (hb : Represents n b) : a = b := by
  induction ha generalizing b with
  | option _ ih => cases hb with | option h => exact congrArg Core038.Values.Ty.option (ih h)
  | enumeration h₁ => cases hb with | enumeration h₂ => exact congrArg Core038.Values.Ty.enumeration (enum_model_unique h₁ h₂)
  | nominal h₁ => cases hb with | nominal h₂ => exact congrArg Core038.Values.Ty.nominal (nominal_model_unique h₁ h₂)
  | exact h₁ => cases hb with | exact h₂ => exact congrArg Core038.Values.Ty.exact (unit_model_unique h₁ h₂)
  | _ => cases hb; rfl

theorem equality_reflected {a b : behavior_core.semantic.types.Type} {ma mb : Core038.Values.Ty}
    (ha : Represents a ma) (hb : Represents b mb) : a = b ↔ ma = mb := by
  constructor
  · intro h; subst h; exact model_unique ha hb
  · intro h; subst h; exact native_unique ha hb

theorem extracted_equality_exact {a b : behavior_core.semantic.types.Type} {ma mb : Core038.Values.Ty}
    (ha : Represents a ma) (hb : Represents b mb) :
    behavior_core.semantic.types.Type.Insts.CoreCmpPartialEqType.eq a b = Result.ok (decide (ma = mb)) := by
  rw [Core038.TypingIdentity.type_eq_exact]
  simp only [equality_reflected ha hb]

theorem represents_shape {n : behavior_core.semantic.types.Type} {m : Core038.Values.Ty} (h : Represents n m) :
    Core038.TypingCheck.SameOptionShape n m := by
  induction h with
  | option _ ih => exact .option ih
  | enumeration _ => exact .enumeration _ _
  | nominal _ => exact .nominal _ _
  | exact _ => exact .exact _ _
  | _ => constructor

theorem extracted_check_type_exact {n : behavior_core.semantic.types.Type} {m : Core038.Values.Ty} (h : Represents n m) :
    behavior_core.semantic.types.check_type n = Result.ok
      (if Core038.Values.wellFormed m then core.result.Result.Ok ()
       else core.result.Result.Err behavior_core.semantic.types.TypeCode.NestedOption) := by
  exact Core038.TypingCheck.check_type_matches_shape n m (represents_shape h)


/- Existence is explicit: the model's four permissions represent exactly the
   numeric masks0..15. No native upper bit is silently erased. This is a data
   representation condition; full program-admission validity is separate. -/
theorem permissions_exist (value : Nat) (bound : value < 16) :
    ∃ permissions : Core038.Values.Permissions, permissionMask permissions = value := by
  have choices : value = 0 ∨ value = 1 ∨ value = 2 ∨ value = 3 ∨ value = 4 ∨ value = 5 ∨ value = 6 ∨ value = 7 ∨ value = 8 ∨ value = 9 ∨ value = 10 ∨ value = 11 ∨ value = 12 ∨ value = 13 ∨ value = 14 ∨ value = 15 := by omega
  rcases choices with h | h | h | h | h | h | h | h | h | h | h | h | h | h | h | h
  · refine ⟨⟨false, false, false, false⟩, ?_⟩
    simp [permissionMask, h]
  · refine ⟨⟨true, false, false, false⟩, ?_⟩
    simp [permissionMask, h]
  · refine ⟨⟨false, true, false, false⟩, ?_⟩
    simp [permissionMask, h]
  · refine ⟨⟨true, true, false, false⟩, ?_⟩
    simp [permissionMask, h]
  · refine ⟨⟨false, false, true, false⟩, ?_⟩
    simp [permissionMask, h]
  · refine ⟨⟨true, false, true, false⟩, ?_⟩
    simp [permissionMask, h]
  · refine ⟨⟨false, true, true, false⟩, ?_⟩
    simp [permissionMask, h]
  · refine ⟨⟨true, true, true, false⟩, ?_⟩
    simp [permissionMask, h]
  · refine ⟨⟨false, false, false, true⟩, ?_⟩
    simp [permissionMask, h]
  · refine ⟨⟨true, false, false, true⟩, ?_⟩
    simp [permissionMask, h]
  · refine ⟨⟨false, true, false, true⟩, ?_⟩
    simp [permissionMask, h]
  · refine ⟨⟨true, true, false, true⟩, ?_⟩
    simp [permissionMask, h]
  · refine ⟨⟨false, false, true, true⟩, ?_⟩
    simp [permissionMask, h]
  · refine ⟨⟨true, false, true, true⟩, ?_⟩
    simp [permissionMask, h]
  · refine ⟨⟨false, true, true, true⟩, ?_⟩
    simp [permissionMask, h]
  · refine ⟨⟨true, true, true, true⟩, ?_⟩
    simp [permissionMask, h]

def asByte (value : U8) : UInt8 := UInt8.ofNat value.val

theorem asByte_nat (value : U8) : (asByte value).toNat = value.val := by
  have bound : value.val < 256 := by simpa using value.hBounds
  simp [asByte, Nat.mod_eq_of_lt bound]

theorem nominal_exists (native : behavior_core.semantic.types.NominalInfo)
    (bound : native.ops.val < 16) : ∃ model, NominalRep native model := by
  obtain ⟨permissions, operations⟩ := permissions_exist native.ops.val bound
  refine ⟨⟨native.name, primitive native.underlying, permissions,
    native.scale.map (fun value => value.val), native.hash.val.map asByte⟩, ?_⟩
  exact ⟨rfl, rfl, operations.symm, rfl, by simp [List.map_map, asByte_nat]⟩

theorem enum_exists (native : behavior_core.semantic.types.EnumInfo) :
    ∃ model, EnumRep native model := by
  refine ⟨⟨native.name, native.values.val, native.hash.val.map asByte⟩, ?_⟩
  exact ⟨rfl, rfl, by simp [List.map_map, asByte_nat]⟩

def MetadataRepresentable : behavior_core.semantic.types.Type → Prop
  | .Option inner => MetadataRepresentable inner
  | .Nominal info => info.value.ops.val < 16
  | .Exact (.Nominal info) => info.value.ops.val < 16
  | _ => True

theorem represented_metadata {native : behavior_core.semantic.types.Type}
    {model : Core038.Values.Ty} (relation : Represents native model) :
    MetadataRepresentable native := by
  induction relation with
  | option _ ih => exact ih
  | nominal metadata =>
    simpa only [MetadataRepresentable, metadata.operations_eq] using
      permissionMask_bound _
  | exact unit =>
    cases unit with
    | dimensionless => trivial
    | nominal metadata =>
      simpa only [MetadataRepresentable, metadata.operations_eq] using
        permissionMask_bound _
  | _ => trivial

theorem representation_exists (native : behavior_core.semantic.types.Type)
    (supported : MetadataRepresentable native) : ∃ model, Represents native model := by
  induction native with
  | BoolType => exact ⟨.boolean, .boolean⟩
  | Int => exact ⟨.integer, .integer⟩
  | Decimal => exact ⟨.decimal, .decimal⟩
  | String => exact ⟨.text, .text⟩
  | Option inner ih =>
    obtain ⟨model, relation⟩ := ih supported
    exact ⟨.option model, .option relation⟩
  | Enum info =>
    obtain ⟨model, metadata⟩ := enum_exists info.value
    exact ⟨.enumeration model, .enumeration metadata⟩
  | Nominal info =>
    obtain ⟨model, metadata⟩ := nominal_exists info.value supported
    exact ⟨.nominal model, .nominal metadata⟩
  | Exact unit =>
    cases unit with
    | Dimensionless => exact ⟨.exact .dimensionless, .exact .dimensionless⟩
    | Nominal info =>
      obtain ⟨model, metadata⟩ := nominal_exists info.value supported
      exact ⟨.exact (.nominal model), .exact (.nominal metadata)⟩
  | Id label => exact ⟨.identifier label, .identifier label⟩
  | Entity label => exact ⟨.entity label, .entity label⟩

theorem representation_domain_exact (native : behavior_core.semantic.types.Type) :
    MetadataRepresentable native ↔ ∃ model, Represents native model := by
  constructor
  · exact representation_exists native
  · rintro ⟨model, relation⟩; exact represented_metadata relation

theorem represented_nominal_digest_valid {native : behavior_core.semantic.types.NominalInfo}
    {model : Core038.Values.NominalDecl} (relation : NominalRep native model) :
    Core038.Values.DigestValid model.digest := by
  have lengths := congrArg List.length relation.digest_eq
  simpa [Core038.Values.DigestValid] using lengths.symm

theorem represented_enum_digest_valid {native : behavior_core.semantic.types.EnumInfo}
    {model : Core038.Values.EnumDecl} (relation : EnumRep native model) :
    Core038.Values.DigestValid model.digest := by
  have lengths := congrArg List.length relation.digest_eq
  simpa [Core038.Values.DigestValid] using lengths.symm


def decodeConversion : behavior_core.semantic.types.Conv → Core038.TypingRules.Conversion
  | .Keep => .keep
  | .ToDecimal => .toDecimal
  | .Some => .present


theorem decodeConversion_injective : Function.Injective decodeConversion := by
  intro a b same
  cases a <;> cases b <;> simp_all [decodeConversion]

def observeCoercion (expected actual : behavior_core.semantic.types.Type) :
    Result (Option Core038.TypingRules.Conversion) := do
  let result ← behavior_core.semantic.types.coerce expected actual
  Result.ok (result.map decodeConversion)

theorem mapped_present_choice (p q : Prop) [Decidable p] [Decidable q] (same : p ↔ q) :
    ((if p then some behavior_core.semantic.types.Conv.Some else none).map decodeConversion) =
      (if q then some Core038.TypingRules.Conversion.present else none) := by
  by_cases hp : p
  · have hq := same.mp hp; simp [hp, hq, decodeConversion]
  · have hq : ¬ q := fun value => hp (same.mpr value)
    simp [hp, hq]

theorem extracted_coerce_exact {a b : behavior_core.semantic.types.Type}
    {ma mb : Core038.Values.Ty} (ha : Represents a ma) (hb : Represents b mb) :
    observeCoercion a b = Result.ok (Core038.TypingRules.coerce ma mb) := by
  rw [observeCoercion, Core038.TypingIdentity.coerce_exact]
  simp only [bind_ok]
  congr 1
  by_cases same : a = b
  · have modelSame := (equality_reflected ha hb).mp same
    simp [Core038.TypingIdentity.conversion, Core038.TypingRules.coerce, same, modelSame, decodeConversion]
  · have modelDifferent : ma ≠ mb := fun modelSame => same ((equality_reflected ha hb).mpr modelSame)
    simp only [Core038.TypingIdentity.conversion, Core038.TypingRules.coerce, same, modelDifferent, ↓reduceIte]
    cases ha with
    | option inner =>
      exact mapped_present_choice _ _ (equality_reflected inner hb)
    | decimal => cases hb <;> rfl
    | _ => cases hb <;> rfl


theorem has_as_nat (native : behavior_core.semantic.types.NominalInfo) (flag : U8) :
    behavior_core.semantic.types.NominalInfo.has native flag =
      Result.ok (decide ((native.ops.val &&& flag.val) ≠ 0)) := by
  simp [behavior_core.semantic.types.NominalInfo.has, lift, UScalar.eq_equiv]
  apply Bool.eq_iff_iff.mpr
  simp [UScalar.eq_equiv]

theorem extracted_permission_flags {native : behavior_core.semantic.types.NominalInfo}
    {model : Core038.Values.NominalDecl} (relation : NominalRep native model) :
    behavior_core.semantic.types.NominalInfo.has native behavior_core.semantic.types.ops.ORDER = Result.ok model.operations.order ∧
    behavior_core.semantic.types.NominalInfo.has native behavior_core.semantic.types.ops.ADD = Result.ok model.operations.add ∧
    behavior_core.semantic.types.NominalInfo.has native behavior_core.semantic.types.ops.SCALE = Result.ok model.operations.scale ∧
    behavior_core.semantic.types.NominalInfo.has native behavior_core.semantic.types.ops.RATIO = Result.ok model.operations.ratio := by
  have operations := relation.operations_eq
  simp only [has_as_nat]
  generalize permissionsEq : model.operations = permissions at *
  rcases permissions with ⟨o, a, s, r⟩
  cases o <;> cases a <;> cases s <;> cases r <;>
    simp_all [permissionMask, behavior_core.semantic.types.ops.ORDER,
      behavior_core.semantic.types.ops.ADD, behavior_core.semantic.types.ops.SCALE,
      behavior_core.semantic.types.ops.RATIO]

end Core038.TypingRepresentation
