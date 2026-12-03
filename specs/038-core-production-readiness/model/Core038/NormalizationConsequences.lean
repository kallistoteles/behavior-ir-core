import Core038.EvaluationOperators

/- Consequences of the actual independent inference/conversion judgment.
   No desired evaluation result or user-supplied annotation is a premise. -/
namespace Core038.NormalizationConsequences
set_option autoImplicit false
set_option warningAsError true
set_option maxRecDepth 8192
set_option maxHeartbeats 1000000
open Core038.Values Core038.Expressions Core038.NormalizedTyping
open Core038.TypingRules
attribute [local simp] conversionTypes conversionType Option.map Except.map

def SimpleOp : Core038.OperationTyping.Op → Prop
  | .comparison _ | .arithmetic _ | .wrap _ => False
  | _ => True

theorem simple_exact_not_success (op : Core038.OperationTyping.Op) (original : List Ty)
    (result : Ty × List Conversion) (simple : SimpleOp op) :
    Core038.OperationTyping.exactDispatch op original ≠ some (.ok result) := by
  intro impossible
  cases op <;> simp only [SimpleOp] at simple
  all_goals try contradiction
  all_goals simp only [Core038.OperationTyping.exactDispatch, Core038.OperationTyping.exactInner] at impossible
  all_goals repeat' first
    | solve | simp_all
    | solve | grind
    | split at *

theorem simple_infer_ordinary (op : Core038.OperationTyping.Op) (original : List Ty)
    (result : Ty) (conversions : List Conversion) (simple : SimpleOp op)
    (inferred : Core038.OperationTyping.infer op original = .ok (result, conversions)) :
    Core038.OperationTyping.ordinary op original = .ok (result, conversions) := by
  cases selected : Core038.OperationTyping.exactDispatch op original with
  | none => simpa [Core038.OperationTyping.infer, selected] using inferred
  | some value =>
    have same : value = .ok (result, conversions) := by
      simpa [Core038.OperationTyping.infer, selected] using inferred
    exact False.elim (simple_exact_not_success op original (result, conversions) simple
      (selected.trans (congrArg some same)))

theorem typed_operation (program : Program) (scope : Scope) (flags : Flags) (info : Info)
    (kind : ExprKind) (op : Core038.OperationTyping.Op) (args : List Expr)
    (typed : Typed program scope flags (.node info kind))
    (shaped : shape info.ty kind = some (op, args)) :
    NormalizedOperation op (args.map (fun child => child.info.ty)) info.ty ∧
      ∀ child ∈ args, Typed program scope flags child := by
  cases typed with
  | node _ _ _ typed => cases typed <;> simp_all [shape]

def BooleanOp : Core038.OperationTyping.Op → Prop
  | .comparison _ | .allOf | .anyOf | .negate | .memberOf _ | .isNone | .isSome => True
  | _ => False

attribute [local simp] BooleanOp Core038.EvaluationOperators.BooleanForm shape

theorem ordinary_comparison_result (op : Core038.OperationTyping.Comparison) (a b result : Ty)
    (cs : List Conversion)
    (inferred : Core038.OperationTyping.ordinaryComparison op a b = .ok (result, cs)) :
    result = .boolean := by
  unfold Core038.OperationTyping.ordinaryComparison at inferred
  repeat' first
    | solve | simp_all
    | split at inferred

theorem exact_comparison_result (op : Core038.OperationTyping.Comparison) (a b result : Ty)
    (cs : List Conversion)
    (inferred : Core038.OperationTyping.exactComparison op a b = .ok (result, cs)) :
    result = .boolean := by
  unfold Core038.OperationTyping.exactComparison at inferred
  repeat' first
    | solve | simp_all
    | split at inferred

theorem dispatch_success (op : Core038.OperationTyping.Op) (original : List Ty)
    (result : Ty) (cs : List Conversion)
    (inferred : Core038.OperationTyping.exactDispatch op original = some (.ok (result, cs))) :
    ∃ before, Core038.OperationTyping.exactInner op original = some (.ok (result, before)) := by
  unfold Core038.OperationTyping.exactDispatch at inferred
  cases inner : Core038.OperationTyping.exactInner op original with
  | none => simp [inner] at inferred
  | some value =>
    cases value with
    | error err => simp [inner] at inferred
    | ok pair =>
      rcases pair with ⟨ty, conversions⟩
      simp only [inner, Option.map, Except.map] at inferred
      have typeSame : ty = result := by
        repeat' first
          | solve | simp_all
          | split at inferred
      exact ⟨conversions, by simp only [typeSame]⟩

theorem ordinary_boolean_result (op : Core038.OperationTyping.Op) (original : List Ty)
    (result : Ty) (cs : List Conversion) (form : BooleanOp op)
    (inferred : Core038.OperationTyping.ordinary op original = .ok (result, cs)) :
    result = .boolean := by
  cases op <;> simp only [BooleanOp] at form
  all_goals try contradiction
  case comparison cmp =>
    cases original with
    | nil => simp [Core038.OperationTyping.ordinary] at inferred
    | cons a rest =>
      cases rest with
      | nil => simp [Core038.OperationTyping.ordinary] at inferred
      | cons b tail =>
        cases tail with
        | nil => exact ordinary_comparison_result cmp a b result cs inferred
        | cons => simp [Core038.OperationTyping.ordinary] at inferred
  all_goals unfold Core038.OperationTyping.ordinary at inferred
  all_goals repeat' first
    | solve | simp_all
    | split at inferred

theorem boolean_infer_result (op : Core038.OperationTyping.Op) (original : List Ty)
    (result : Ty) (conversions : List Conversion) (form : BooleanOp op)
    (inferred : Core038.OperationTyping.infer op original = .ok (result, conversions)) :
    result = .boolean := by
  cases selected : Core038.OperationTyping.exactDispatch op original with
  | none =>
    exact ordinary_boolean_result op original result conversions form
      (by simpa [Core038.OperationTyping.infer, selected] using inferred)
  | some value =>
    have same : value = .ok (result, conversions) := by
      simpa [Core038.OperationTyping.infer, selected] using inferred
    obtain ⟨before, inner⟩ := dispatch_success op original result conversions
      (selected.trans (congrArg some same))
    cases op <;> simp only [BooleanOp] at form
    all_goals try contradiction
    case comparison cmp =>
      simp only [Core038.OperationTyping.exactInner] at inner
      repeat' first
        | solve | simp_all
        | solve | exact exact_comparison_result _ _ _ result before (Option.some.inj inner)
        | split at inner
    all_goals exact False.elim (simple_exact_not_success _ original (result, conversions)
      (by trivial) (selected.trans (congrArg some same)))

theorem normalized_boolean (op : Core038.OperationTyping.Op) (children : List Ty) (result : Ty)
    (form : BooleanOp op) (normalized : NormalizedOperation op children result) : result = .boolean := by
  obtain ⟨original, conversions, inferred, _⟩ := normalized
  exact boolean_infer_result op original result conversions form inferred

theorem ordinary_some_shape (original : List Ty) (result : Ty) (cs : List Conversion)
    (inferred : Core038.OperationTyping.ordinary .someValue original = .ok (result, cs)) :
    ∃ a, original = [a] ∧ result = .option a ∧ cs = [.keep] := by
  cases original with
  | nil => simp [Core038.OperationTyping.ordinary] at inferred
  | cons a rest =>
    cases rest with
    | cons => simp [Core038.OperationTyping.ordinary] at inferred
    | nil =>
      cases a <;> simp [Core038.OperationTyping.ordinary] at inferred
      all_goals obtain ⟨rfl, rfl⟩ := inferred
      all_goals exact ⟨_, rfl, rfl, rfl⟩

theorem normalized_some (child result : Ty) (normalized : NormalizedOperation .someValue [child] result) :
    result = .option child := by
  obtain ⟨original, cs, inferred, converted⟩ := normalized
  obtain ⟨a, rfl, rfl, rfl⟩ := ordinary_some_shape original result cs
    (simple_infer_ordinary .someValue original result cs (by trivial) inferred)
  simpa using congrArg Ty.option (by simpa using converted : a = child)

theorem coerce_keep_source (expected actual : Ty) (coerced : coerce expected actual = some .keep) :
    expected = actual := by
  unfold coerce at coerced
  split at coerced
  · assumption
  · repeat' first
      | solve | simp_all
      | split at coerced

theorem coerce_decimal_source (expected actual : Ty) (coerced : coerce expected actual = some .toDecimal) :
    expected = .decimal ∧ actual = .integer := by
  unfold coerce at coerced
  split at coerced
  · simp at coerced
  · repeat' first
      | solve | simp_all
      | split at coerced

theorem normalized_value_or (child fallback result : Ty)
    (normalized : NormalizedOperation .valueOr [child, fallback] result) :
    child = .option result ∧ fallback = result := by
  obtain ⟨original, cs, inferred, converted⟩ := normalized
  have ordinary := simple_infer_ordinary .valueOr original result cs (by trivial) inferred
  cases original with
  | nil => simp [Core038.OperationTyping.ordinary] at ordinary
  | cons a rest =>
    cases rest with
    | nil => cases a <;> simp [Core038.OperationTyping.ordinary] at ordinary
    | cons b tail =>
      cases tail with
      | cons => simp [Core038.OperationTyping.ordinary] at ordinary
      | nil =>
        cases a <;> simp only [Core038.OperationTyping.ordinary] at ordinary
        all_goals try contradiction
        rename_i inner
        cases coercion : coerce inner b with
        | none => simp [coercion] at ordinary
        | some conversion =>
          cases conversion with
          | present => simp [coercion] at ordinary
          | keep =>
            have same := coerce_keep_source inner b coercion
            simp only [coercion, Except.ok.injEq, Prod.mk.injEq] at ordinary
            obtain ⟨rfl, rfl⟩ := ordinary
            simpa [same] using converted.symm
          | toDecimal =>
            obtain ⟨rfl, rfl⟩ := coerce_decimal_source inner b coercion
            simp only [coercion, Except.ok.injEq, Prod.mk.injEq] at ordinary
            obtain ⟨rfl, rfl⟩ := ordinary
            simpa using converted.symm

theorem normalized_to_decimal (child result : Ty)
    (normalized : NormalizedOperation .toDecimal [child] result) : result = .decimal := by
  obtain ⟨original, cs, inferred, converted⟩ := normalized
  have ordinary := simple_infer_ordinary .toDecimal original result cs (by trivial) inferred
  cases original with
  | nil => simp [Core038.OperationTyping.ordinary] at ordinary
  | cons a rest =>
    cases rest with
    | cons => simp [Core038.OperationTyping.ordinary] at ordinary
    | nil => cases a <;> simp_all [Core038.OperationTyping.ordinary]

theorem normalized_unwrap (child result : Ty)
    (normalized : NormalizedOperation .unwrap [child] result) :
    ∃ declaration, child = .nominal declaration ∧
      result = Core038.TypingOperators.primitiveType declaration.underlying := by
  obtain ⟨original, cs, inferred, converted⟩ := normalized
  have ordinary := simple_infer_ordinary .unwrap original result cs (by trivial) inferred
  cases original with
  | nil => simp [Core038.OperationTyping.ordinary] at ordinary
  | cons a rest =>
    cases rest with
    | cons => simp [Core038.OperationTyping.ordinary] at ordinary
    | nil =>
      cases a <;> simp only [Core038.OperationTyping.ordinary] at ordinary
      all_goals try contradiction
      rename_i declaration
      simp only [Except.ok.injEq, Prod.mk.injEq] at ordinary
      obtain ⟨rfl, rfl⟩ := ordinary
      exact ⟨declaration, by simpa using converted.symm, rfl⟩

theorem some_annotation (program : Program) (scope : Scope) (flags : Flags) (info : Info) (arg : Expr)
    (typed : Typed program scope flags (.node info (.someValue arg))) : info.ty = .option arg.info.ty := by
  have normalized := (typed_operation program scope flags info (.someValue arg) .someValue [arg] typed rfl).1
  exact normalized_some arg.info.ty info.ty normalized

theorem value_or_annotations (program : Program) (scope : Scope) (flags : Flags) (info : Info) (arg fallback : Expr)
    (typed : Typed program scope flags (.node info (.valueOr arg fallback))) :
    arg.info.ty = .option info.ty ∧ fallback.info.ty = info.ty := by
  have normalized := (typed_operation program scope flags info (.valueOr arg fallback) .valueOr [arg, fallback] typed rfl).1
  exact normalized_value_or arg.info.ty fallback.info.ty info.ty normalized

theorem to_decimal_annotation (program : Program) (scope : Scope) (flags : Flags) (info : Info) (arg : Expr)
    (typed : Typed program scope flags (.node info (.toDecimal arg))) : info.ty = .decimal := by
  have normalized := (typed_operation program scope flags info (.toDecimal arg) .toDecimal [arg] typed rfl).1
  exact normalized_to_decimal arg.info.ty info.ty normalized

theorem unwrap_annotations (program : Program) (scope : Scope) (flags : Flags) (info : Info) (arg : Expr)
    (typed : Typed program scope flags (.node info (.unwrap arg))) :
    ∃ declaration, arg.info.ty = .nominal declaration ∧
      info.ty = Core038.TypingOperators.primitiveType declaration.underlying := by
  have normalized := (typed_operation program scope flags info (.unwrap arg) .unwrap [arg] typed rfl).1
  exact normalized_unwrap arg.info.ty info.ty normalized

theorem boolean_shape (info : Info) (kind : ExprKind) (op : Core038.OperationTyping.Op) (args : List Expr)
    (form : Core038.EvaluationOperators.BooleanForm kind) (shaped : shape info.ty kind = some (op, args)) :
    BooleanOp op := by
  cases kind <;> simp_all
  all_goals obtain ⟨rfl, rfl⟩ := shaped
  all_goals trivial

theorem boolean_annotation (program : Program) (scope : Scope) (flags : Flags) (info : Info)
    (kind : ExprKind) (typed : Typed program scope flags (.node info kind))
    (form : Core038.EvaluationOperators.BooleanForm kind) : info.ty = .boolean := by
  cases typed with
  | node _ _ _ kindTyped =>
    cases kindTyped
    case operation op args children normal members shaped =>
      exact normalized_boolean op _ info.ty (boolean_shape info kind op args form shaped) normal
    all_goals simp_all [Core038.EvaluationOperators.BooleanForm]

-- Proper-child hypotheses remain explicit until the full syntax induction.
-- Parent and fallback annotations are now consequences of Typed, not premises.
theorem typed_boolean_represents (program : Program) (scope : Scope) (flags : Flags) (context : Core038.Expressions.Context)
    (info : Info) (kind : ExprKind) (typed : Typed program scope flags (.node info kind))
    (form : Core038.EvaluationOperators.BooleanForm kind) :
    Core038.EvaluationOperators.SuccessRepresents program.entities info.ty
      (evaluate context .normal (.node info kind)) := by
  intro raw evaluated
  exact Core038.EvaluationOperators.boolean_operator_represents program.entities context info kind raw form
    (boolean_annotation program scope flags info kind typed form) evaluated

theorem typed_some_represents (program : Program) (scope : Scope) (flags : Flags) (context : Core038.Expressions.Context)
    (info : Info) (arg : Expr) (typed : Typed program scope flags (.node info (.someValue arg)))
    (child : Core038.EvaluationOperators.SuccessRepresents program.entities arg.info.ty
      (evaluate context .normal arg)) :
    Core038.EvaluationOperators.SuccessRepresents program.entities info.ty
      (evaluate context .normal (.node info (.someValue arg))) := by
  exact Core038.EvaluationOperators.some_value_represents program.entities context info arg
    (some_annotation program scope flags info arg typed)
    (typed_well_formed program scope flags _ typed) child

theorem typed_value_or_represents (program : Program) (scope : Scope) (flags : Flags) (context : Core038.Expressions.Context)
    (info : Info) (arg fallback : Expr) (typed : Typed program scope flags (.node info (.valueOr arg fallback)))
    (child : Core038.EvaluationOperators.SuccessRepresents program.entities arg.info.ty (evaluate context .normal arg))
    (other : Core038.EvaluationOperators.SuccessRepresents program.entities fallback.info.ty
      (evaluate context .normal fallback)) :
    Core038.EvaluationOperators.SuccessRepresents program.entities info.ty
      (evaluate context .normal (.node info (.valueOr arg fallback))) := by
  obtain ⟨argument, fallbackType⟩ := value_or_annotations program scope flags info arg fallback typed
  exact Core038.EvaluationOperators.value_or_represents program.entities context info arg fallback argument child
    (by simpa only [fallbackType] using other)

theorem typed_to_decimal_represents (program : Program) (scope : Scope) (flags : Flags) (context : Core038.Expressions.Context)
    (info : Info) (arg : Expr) (typed : Typed program scope flags (.node info (.toDecimal arg))) :
    Core038.EvaluationOperators.SuccessRepresents program.entities info.ty
      (evaluate context .normal (.node info (.toDecimal arg))) := by
  exact Core038.EvaluationOperators.to_decimal_evaluation_represents program.entities context info arg
    (to_decimal_annotation program scope flags info arg typed)

theorem typed_unwrap_represents (program : Program) (scope : Scope) (flags : Flags) (context : Core038.Expressions.Context)
    (info : Info) (arg : Expr) (typed : Typed program scope flags (.node info (.unwrap arg)))
    (child : Core038.EvaluationOperators.SuccessRepresents program.entities arg.info.ty (evaluate context .normal arg)) :
    Core038.EvaluationOperators.SuccessRepresents program.entities info.ty
      (evaluate context .normal (.node info (.unwrap arg))) := by
  obtain ⟨declaration, argument, result⟩ := unwrap_annotations program scope flags info arg typed
  exact Core038.EvaluationOperators.unwrap_evaluation_represents program.entities context info arg
    declaration argument result child

end Core038.NormalizationConsequences
