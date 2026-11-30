import Core038.HeapEquality
import Init.Data.ByteArray.Lemmas
import Init.Data.String.Lemmas.Basic

set_option warningAsError true
set_option autoImplicit false
open Aeneas Aeneas.Std behavior_core.semantic.types

/- Functional contracts for reached read-only byte/text comparison. These model
   valid complete value views, not arbitrary native pointers or compiler code.
   Native span validity, field projection and intrinsic implementation remain
   explicit source/environment obligations; no allocation/clone claim follows. -/
namespace Core038.ByteEquality

def listEqBy {T : Type} (eqFn : T → T → Bool) : List T → List T → Bool
  | [], [] => true
  | x :: xs, y :: ys => eqFn x y && listEqBy eqFn xs ys
  | _, _ => false

theorem list_eq_exact {T : Type} [DecidableEq T] (eqFn : T → T → Bool)
    (correct : ∀ a b, eqFn a b = decide (a = b)) (a b : List T) :
    listEqBy eqFn a b = decide (a = b) := by
  induction a generalizing b with
  | nil => cases b <;> simp [listEqBy]
  | cons x xs ih =>
    cases b with
    | nil => simp [listEqBy]
    | cons y ys => by_cases h : x = y <;> simp [listEqBy, correct, ih, h]

def byteEq (a b : List UInt8) : Bool := listEqBy (fun x y => decide (x = y)) a b

theorem byte_eq_exact (a b : List UInt8) : byteEq a b = decide (a = b) := by
  exact list_eq_exact _ (fun _ _ => rfl) a b

def sliceEq (a b : List UInt8) : Bool :=
  if a.length = b.length then byteEq a b else false

theorem slice_eq_exact (a b : List UInt8) : sliceEq a b = decide (a = b) := by
  by_cases sameLength : a.length = b.length
  · simp [sliceEq, sameLength, byte_eq_exact]
  · have different : a ≠ b := by intro equal; subst equal; exact sameLength rfl
    simp [sliceEq, sameLength, different]

def textBytes (value : String) : List UInt8 := value.toByteArray.data.toList

theorem text_bytes_eq (a b : String) : textBytes a = textBytes b ↔ a = b := by
  constructor
  · intro same
    apply String.toByteArray_inj.mp
    apply ByteArray.ext
    exact Array.toList_inj.mp same
  · intro same; subst same; rfl

def textEq (a b : String) : Bool := sliceEq (textBytes a) (textBytes b)

theorem text_eq_exact (a b : String) : textEq a b = decide (a = b) := by
  by_cases same : a = b
  · subst same; simp [textEq, slice_eq_exact]
  · have different : textBytes a ≠ textBytes b := fun h => same ((text_bytes_eq a b).mp h)
    simp [textEq, slice_eq_exact, different, same]

def toByte (value : U8) : UInt8 := UInt8.ofNat value.val

theorem toByte_nat (value : U8) : (toByte value).toNat = value.val := by
  have bound : value.val < 256 := by simpa using value.hBounds
  simp [toByte, Nat.mod_eq_of_lt bound]

theorem toByte_injective : Function.Injective toByte := by
  intro a b same
  apply UScalar.eq_of_val_eq
  simpa only [toByte_nat] using congrArg UInt8.toNat same

theorem mapped_injective {A B : Type} (f : A → B) (injective : Function.Injective f) :
    Function.Injective (List.map f) := by
  intro a
  induction a with
  | nil => intro b same; cases b <;> simp_all
  | cons x xs ih =>
    intro b same
    cases b with
    | nil => simp at same
    | cons y ys =>
      simp only [List.map_cons, List.cons.injEq] at same
      have heads := injective same.1
      have tails := ih same.2
      subst heads; subst tails; rfl

theorem option_mapped_injective {A B : Type} (f : A → B) (injective : Function.Injective f) :
    Function.Injective (Option.map f) := by
  intro a b same
  cases a with
  | none => cases b <;> simp_all
  | some x =>
    cases b with
    | none => simp at same
    | some y =>
      simp only [Option.map_some, Option.some.injEq] at same
      exact congrArg some (injective same)

structure NominalView where
  nameBytes : List UInt8
  underlying : Prim
  operations : UInt8
  scale : Option UInt8
  hashBytes : List UInt8
  deriving DecidableEq

structure EnumView where
  nameBytes : List UInt8
  memberBytes : List (List UInt8)
  hashBytes : List UInt8
  deriving DecidableEq

def nominalView (value : NominalInfo) : NominalView :=
  ⟨textBytes value.name, value.underlying, toByte value.ops,
    value.scale.map toByte, value.hash.val.map toByte⟩

def enumView (value : EnumInfo) : EnumView :=
  ⟨textBytes value.name, value.values.val.map textBytes, value.hash.val.map toByte⟩

def nominalEq (a b : NominalView) : Bool :=
  sliceEq a.nameBytes b.nameBytes && decide (a.underlying = b.underlying) &&
    decide (a.operations = b.operations) && decide (a.scale = b.scale) &&
    byteEq a.hashBytes b.hashBytes

def enumEq (a b : EnumView) : Bool :=
  sliceEq a.nameBytes b.nameBytes && listEqBy byteEq a.memberBytes b.memberBytes &&
    byteEq a.hashBytes b.hashBytes

theorem nominal_view_eq_exact (a b : NominalView) : nominalEq a b = decide (a = b) := by
  cases a; cases b
  simp [nominalEq, slice_eq_exact, byte_eq_exact, NominalView.mk.injEq, Bool.and_assoc]

theorem enum_view_eq_exact (a b : EnumView) : enumEq a b = decide (a = b) := by
  cases a; cases b
  simp [enumEq, slice_eq_exact, byte_eq_exact, list_eq_exact byteEq byte_eq_exact,
    EnumView.mk.injEq, Bool.and_assoc]

theorem nominalView_injective : Function.Injective nominalView := by
  intro a b same
  have names := (text_bytes_eq a.name b.name).mp (congrArg NominalView.nameBytes same)
  have primitive := congrArg NominalView.underlying same
  have operations := toByte_injective (congrArg NominalView.operations same)
  have scales := option_mapped_injective toByte toByte_injective (congrArg NominalView.scale same)
  have hashes := Aeneas.Std.Array.ext a.hash b.hash
    (mapped_injective toByte toByte_injective (congrArg NominalView.hashBytes same))
  cases a; cases b; simp_all [nominalView]

theorem enumView_injective : Function.Injective enumView := by
  intro a b same
  have names := (text_bytes_eq a.name b.name).mp (congrArg EnumView.nameBytes same)
  have stringsInjective : Function.Injective textBytes := fun _ _ h => (text_bytes_eq _ _).mp h
  have members := alloc.vec.Vec.ext a.values b.values
    (mapped_injective textBytes stringsInjective (congrArg EnumView.memberBytes same))
  have hashes := Aeneas.Std.Array.ext a.hash b.hash
    (mapped_injective toByte toByte_injective (congrArg EnumView.hashBytes same))
  cases a; cases b; simp_all [enumView]

theorem nominal_payload_exact (a b : NominalInfo) :
    nominalEq (nominalView a) (nominalView b) = decide (a = b) := by
  rw [nominal_view_eq_exact]
  by_cases same : a = b
  · subst same; simp
  · have different : nominalView a ≠ nominalView b := fun h => same (nominalView_injective h)
    simp [same, different]

theorem enum_payload_exact (a b : EnumInfo) :
    enumEq (enumView a) (enumView b) = decide (a = b) := by
  rw [enum_view_eq_exact]
  by_cases same : a = b
  · subst same; simp
  · have different : enumView a ≠ enumView b := fun h => same (enumView_injective h)
    simp [same, different]

theorem nominal_extracted_bridge (a b : NominalInfo) :
    NominalInfo.Insts.CoreCmpPartialEqNominalInfo.eq a b =
      Result.ok (nominalEq (nominalView a) (nominalView b)) := by
  simp [Core038.TypingIdentity.nominal_eq_exact, nominal_payload_exact]

theorem enum_extracted_bridge (a b : EnumInfo) :
    EnumInfo.Insts.CoreCmpPartialEqEnumInfo.eq a b =
      Result.ok (enumEq (enumView a) (enumView b)) := by
  simp [Core038.TypingIdentity.enum_eq_exact, enum_payload_exact]

theorem nominal_hash_width (value : NominalInfo) : (nominalView value).hashBytes.length = 32 := by
  simp [nominalView]

theorem enum_hash_width (value : EnumInfo) : (enumView value).hashBytes.length = 32 := by
  simp [enumView]

def arcEq {T : Type} (heap : Core038.HeapEquality.Heap T) (eqFn : T → T → Bool)
    (p q : Nat) : Option Bool :=
  if p = q then some true
  else do
    let a ← heap p
    let b ← heap q
    some (eqFn a b)

theorem arc_eq_contract {T : Type} [DecidableEq T]
    (heap : Core038.HeapEquality.Heap T) (eqFn : T → T → Bool)
    (correct : ∀ a b, eqFn a b = decide (a = b)) (p q : Nat) :
    arcEq heap eqFn p q = Core038.HeapEquality.sourceEq heap p q := by
  by_cases same : p = q <;> simp [arcEq, Core038.HeapEquality.sourceEq, same, correct]

theorem nominal_arc_bridge (heap : Core038.HeapEquality.Heap NominalView) (p q : Nat)
    (a b : alloc.sync.Arc NominalInfo)
    (ha : heap p = some (nominalView a.value)) (hb : heap q = some (nominalView b.value)) :
    arcEq heap nominalEq p q = some (decide (a.value = b.value)) ∧
      alloc.sync.Arc.Insts.CoreCmpPartialEqArc.eq alloc.alloc.Global
        NominalInfo.Insts.CoreCmpPartialEqNominalInfo a b = Result.ok (decide (a.value = b.value)) := by
  constructor
  · rw [arc_eq_contract heap nominalEq nominal_view_eq_exact p q,
      Core038.HeapEquality.view_eq_exact heap p q (nominalView a.value) (nominalView b.value) ha hb]
    have projection := nominal_payload_exact a.value b.value
    rw [nominal_view_eq_exact] at projection
    rw [projection]
  · simp [alloc.sync.Arc.Insts.CoreCmpPartialEqArc.eq, Core038.TypingIdentity.nominal_eq_exact]

theorem enum_arc_bridge (heap : Core038.HeapEquality.Heap EnumView) (p q : Nat)
    (a b : alloc.sync.Arc EnumInfo)
    (ha : heap p = some (enumView a.value)) (hb : heap q = some (enumView b.value)) :
    arcEq heap enumEq p q = some (decide (a.value = b.value)) ∧
      alloc.sync.Arc.Insts.CoreCmpPartialEqArc.eq alloc.alloc.Global
        EnumInfo.Insts.CoreCmpPartialEqEnumInfo a b = Result.ok (decide (a.value = b.value)) := by
  constructor
  · rw [arc_eq_contract heap enumEq enum_view_eq_exact p q,
      Core038.HeapEquality.view_eq_exact heap p q (enumView a.value) (enumView b.value) ha hb]
    have projection := enum_payload_exact a.value b.value
    rw [enum_view_eq_exact] at projection
    rw [projection]
  · simp [alloc.sync.Arc.Insts.CoreCmpPartialEqArc.eq, Core038.TypingIdentity.enum_eq_exact]

end Core038.ByteEquality
