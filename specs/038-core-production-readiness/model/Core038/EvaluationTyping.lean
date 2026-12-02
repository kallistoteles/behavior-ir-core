import Core038.NormalizedTyping

/- The normalized typing judgment intentionally omits declaration admission.
   These diagnostic theorems make that boundary executable before claiming
   evaluation type safety. They are not counterexamples to native admission. -/
namespace Core038.EvaluationTyping
set_option warningAsError true
set_option autoImplicit false
open Core038.Values Core038.Expressions
abbrev NT := Core038.NormalizedTyping.Program

def program : NT := ⟨fun _ => none, fun _ => none⟩
def context : Expressions.Context := {schema := fun _ => none}
def malformed : NominalDecl :=
  ⟨"invalid",.boolean,⟨false,false,false,false⟩,some 0,List.replicate 32 0⟩
def info (ty : Ty) : Info := {ty := ty}
def child : Expr := .node (info .decimal) (.literal (.decimal 0))
def expression : Expr := .node (info (.nominal malformed)) (.wrap child)

def OutputRepresents (schema : Values.Context) (ty : Ty) (raw : RawValue) : Prop :=
  ∃ value, Represents schema ty raw value

-- Necessary shape conditions enforced by native declaration resolution.
-- Name/registry/hash/wire diagnostics and whole admission remain separate.
def anyPermission (n : NominalDecl) : Bool :=
  n.operations.order || n.operations.add || n.operations.scale || n.operations.ratio

def NominalShape (n : NominalDecl) : Prop :=
  (anyPermission n = true → n.underlying = .integer ∨ n.underlying = .decimal) ∧
  (∀ scale, n.scale = some scale → n.underlying = .decimal ∧ scale ≤ 28)

def checkNominalShape (n : NominalDecl) : Bool :=
  (!anyPermission n || n.underlying == .integer || n.underlying == .decimal) &&
  match n.scale with
  | none => true
  | some scale => n.underlying == .decimal && decide (scale ≤ 28)

theorem nominal_shape_exact (n : NominalDecl) : checkNominalShape n = true ↔ NominalShape n := by
  cases n with
  | mk name underlying permissions scale digest =>
    cases underlying <;> cases scale <;>
      simp [checkNominalShape,NominalShape,anyPermission]

theorem malformed_shape_rejected : checkNominalShape malformed = false := by decide

theorem child_typed : Core038.NormalizedTyping.Typed program [] {} child := by
  apply Core038.NormalizedTyping.Typed.node _ _ (by rfl)
  refine Core038.NormalizedTyping.KindTyped.literal _ _ (.primitive (.decimal 0)) ?_ (by rfl) (by trivial)
  refine ⟨WellTyped.primitive (.decimal 0) ?_, rfl, rfl⟩
  exact ⟨0,0,by decide,by decide⟩

theorem malformed_wrap_typed : Core038.NormalizedTyping.Typed program [] {} expression := by
  apply Core038.NormalizedTyping.Typed.node _ _ (by rfl)
  refine Core038.NormalizedTyping.KindTyped.operation _ _ (.wrap malformed) [child] (by rfl) ?_ (by trivial) ?_
  · intro value member
    have same : value = child := by simpa using member
    subst value
    exact child_typed
  · exact ⟨[.integer],[.toDecimal],rfl,rfl⟩

theorem malformed_wrap_evaluates :
    (evaluate context .normal expression).outcome = .ok (.decimal 0) := by
  simp [evaluate, context, expression, child, info, malformed, fixedScale,
    finish, capture, Sequencing.pure, Sequencing.bind]

theorem malformed_wrap_unrepresentable :
    ¬ OutputRepresents program.entities (.nominal malformed) (.decimal 0) := by
  rintro ⟨value,typed,kind,raw⟩
  cases value with
  | primitive p => cases p <;> simp [typeOf,primitiveType] at kind
  | nominal n p =>
    have same : n = malformed := Ty.nominal.inj kind
    subst n
    cases typed with
    | nominal n p underlying valid =>
      cases p <;> simp_all [erase,erasePrimitive,primitiveKind,malformed]
  | enumeration => simp [typeOf] at kind
  | identifier => simp [typeOf] at kind
  | absent => simp [typeOf] at kind
  | present => simp [typeOf] at kind
  | entity => simp [typeOf] at kind
  | exact => simp [typeOf] at kind

theorem typing_alone_not_type_safety :
    ¬ (∀ (value : Expr) (raw : RawValue),
      Core038.NormalizedTyping.Typed program [] {} value →
      (evaluate context .normal value).outcome = .ok raw →
      OutputRepresents program.entities value.info.ty raw) := by
  intro sound
  exact malformed_wrap_unrepresentable
    (sound expression (.decimal 0) malformed_wrap_typed malformed_wrap_evaluates)

end Core038.EvaluationTyping
