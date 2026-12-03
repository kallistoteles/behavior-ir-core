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

theorem fold_annotation (program : Program) (scope : Scope) (flags : Flags) (info : Info)
    (op : FoldOp) (query : Query) (param : String) (body : Expr)
    (typed : Typed program scope flags (.node info (.fold op query param body))) :
    foldType op body.info.ty = some info.ty := by
  cases typed with
  | node _ _ _ kind => cases kind <;> simp_all [shape]

theorem strict_unwrap_annotation (program : Program) (scope : Scope) (flags : Flags) (info : Info) (arg : Expr)
    (typed : Typed program scope flags (.node info (.strictUnwrap arg))) : arg.info.ty = .option info.ty := by
  cases typed with
  | node _ _ _ kind => cases kind <;> simp_all [shape]

-- Runtime numeric categories are derived from pre-conversion inference.
-- Nominal declaration shape is a separate, independently checked premise.
def ArithmeticOutput : Ty → Prop
  | .integer | .exact _ => True
  | .nominal n => n.underlying = .integer ∨ (n.underlying = .decimal ∧ n.scale.isSome = true)
  | _ => False

def ExactArithmeticOutput : Ty → Prop
  | .exact _ => True
  | .nominal n => n.scale.isSome = true
  | _ => False

def FallbackArithmeticOutput : Ty → Prop
  | .integer | .exact _ => True
  | .nominal n => Core038.EvaluationTyping.anyPermission n = true ∧ n.underlying ≠ .decimal
  | _ => False

def arithmeticSignal (ty : Ty) : Bool :=
  ty == .decimal || match Core038.OperationTyping.kind ty with | .ratio | .unit _ _ => true | _ => false

attribute [local simp] ExactArithmeticOutput FallbackArithmeticOutput Core038.OperationTyping.quantity
  Core038.OperationTyping.ratio Core038.EvaluationTyping.anyPermission

theorem exact_arithmetic_output (op : Core038.OperationTyping.Arithmetic) (a b result : Ty)
    (cs : List Conversion)
    (inferred : Core038.OperationTyping.exactArithmetic op a b = .ok (result, cs)) :
    ExactArithmeticOutput result := by
  cases op <;> unfold Core038.OperationTyping.exactArithmetic at inferred
  all_goals repeat' first
    | solve | simp_all
    | solve
      | simp only [Except.ok.injEq, Prod.mk.injEq] at inferred
        obtain ⟨rfl, rfl⟩ := inferred
        simp_all
    | split at inferred
    | (dsimp only at inferred; split at inferred)

theorem exact_inner_arithmetic_output (op : Core038.OperationTyping.Arithmetic) (original : List Ty)
    (result : Ty) (cs : List Conversion)
    (inner : Core038.OperationTyping.exactInner (.arithmetic op) original = some (.ok (result, cs))) :
    ExactArithmeticOutput result := by
  simp only [Core038.OperationTyping.exactInner] at inner
  repeat' first
    | solve | simp_all
    | solve | exact exact_arithmetic_output _ _ _ result cs (Option.some.inj inner)
    | split at inner

theorem dispatch_none_inner (op : Core038.OperationTyping.Op) (original : List Ty)
    (empty : Core038.OperationTyping.exactDispatch op original = none) :
    Core038.OperationTyping.exactInner op original = none := by
  cases inner : Core038.OperationTyping.exactInner op original <;>
    simp_all [Core038.OperationTyping.exactDispatch]

theorem arithmetic_none_signals (op : Core038.OperationTyping.Arithmetic) (a b : Ty)
    (empty : Core038.OperationTyping.exactDispatch (.arithmetic op) [a, b] = none) :
    arithmeticSignal a = false ∧ arithmeticSignal b = false := by
  have inner := dispatch_none_inner (.arithmetic op) [a, b] empty
  change (if !(arithmeticSignal a || (arithmeticSignal b || false)) then none
    else some (Core038.OperationTyping.exactArithmetic op a b)) = none at inner
  cases left : arithmeticSignal a <;> cases right : arithmeticSignal b <;> simp_all

theorem numeric_no_signal_integer (ty : Ty) (quiet : arithmeticSignal ty = false)
    (numeric : Core038.OperationTyping.numeric ty = true) : ty = .integer := by
  cases ty <;> simp_all [Core038.OperationTyping.numeric, arithmeticSignal, Core038.OperationTyping.kind]

theorem nominal_no_signal_not_decimal (n : NominalDecl) (quiet : arithmeticSignal (.nominal n) = false) :
    n.underlying ≠ .decimal := by
  intro decimal
  simp [arithmeticSignal, Core038.OperationTyping.kind, decimal] at quiet

theorem same_unit_operands (a b : Ty) (n : NominalDecl)
    (same : Core038.OperationTyping.sameUnit a b = some n) : a = .nominal n ∧ b = .nominal n := by
  unfold Core038.OperationTyping.sameUnit at same
  repeat' first
    | solve | simp_all
    | split at same

theorem ordinary_arithmetic_output (op : Core038.OperationTyping.Arithmetic) (a b result : Ty)
    (cs : List Conversion) (leftQuiet : arithmeticSignal a = false) (rightQuiet : arithmeticSignal b = false)
    (inferred : Core038.OperationTyping.ordinaryArithmetic op a b = .ok (result, cs)) :
    FallbackArithmeticOutput result := by
  have leftInteger := numeric_no_signal_integer a leftQuiet
  have rightInteger := numeric_no_signal_integer b rightQuiet
  have leftNominal : ∀ n, a = .nominal n → n.underlying ≠ .decimal := by
    intro n same; subst a; exact nominal_no_signal_not_decimal n leftQuiet
  have rightNominal : ∀ n, b = .nominal n → n.underlying ≠ .decimal := by
    intro n same; subst b; exact nominal_no_signal_not_decimal n rightQuiet
  have units := same_unit_operands a b
  cases op <;> unfold Core038.OperationTyping.ordinaryArithmetic at inferred
  all_goals repeat' first
    | solve | simp_all [FallbackArithmeticOutput, Core038.OperationTyping.ratio, Core038.EvaluationTyping.anyPermission]
    | solve | grind [FallbackArithmeticOutput, Core038.OperationTyping.ratio, Core038.EvaluationTyping.anyPermission]
    | split at inferred

theorem inferred_arithmetic_output (op : Core038.OperationTyping.Arithmetic) (original : List Ty)
    (result : Ty) (cs : List Conversion)
    (admitted : ∀ n, result = .nominal n → Core038.EvaluationTyping.NominalShape n)
    (inferred : Core038.OperationTyping.infer (.arithmetic op) original = .ok (result, cs)) :
    ArithmeticOutput result := by
  cases selected : Core038.OperationTyping.exactDispatch (.arithmetic op) original with
  | some value =>
    have same : value = .ok (result, cs) := by simpa [Core038.OperationTyping.infer, selected] using inferred
    obtain ⟨before, inner⟩ := dispatch_success (.arithmetic op) original result cs (selected.trans (congrArg some same))
    have shape := exact_inner_arithmetic_output op original result before inner
    cases result <;> simp only [ExactArithmeticOutput, ArithmeticOutput] at shape ⊢
    all_goals try contradiction
    all_goals try trivial
    rename_i n
    have declared := admitted n rfl
    cases scaled : n.scale with
    | none => simp [scaled] at shape
    | some scale => exact Or.inr ⟨(declared.2 scale scaled).1, rfl⟩
  | none =>
    have ordinary : Core038.OperationTyping.ordinary (.arithmetic op) original = .ok (result, cs) := by
      simpa [Core038.OperationTyping.infer, selected] using inferred
    cases original with
    | nil => simp [Core038.OperationTyping.ordinary] at ordinary
    | cons a rest =>
      cases rest with
      | nil => simp [Core038.OperationTyping.ordinary] at ordinary
      | cons b tail =>
        cases tail with
        | cons => simp [Core038.OperationTyping.ordinary] at ordinary
        | nil =>
          obtain ⟨leftQuiet, rightQuiet⟩ := arithmetic_none_signals op a b selected
          have shape := ordinary_arithmetic_output op a b result cs leftQuiet rightQuiet ordinary
          cases result <;> simp only [FallbackArithmeticOutput, ArithmeticOutput] at shape ⊢
          all_goals try contradiction
          all_goals try trivial
          rename_i n
          have numeric := (admitted n rfl).1 shape.1
          exact Or.inl (numeric.resolve_right shape.2)

theorem boolean_fold_annotation (program : Program) (scope : Scope) (flags : Flags) (info : Info)
    (op : FoldOp) (query : Query) (param : String) (body : Expr)
    (typed : Typed program scope flags (.node info (.fold op query param body)))
    (form : op = .any ∨ op = .all ∨ op = .unique) : info.ty = .boolean := by
  have annotation := fold_annotation program scope flags info op query param body typed
  rcases form with rfl | rfl | rfl
  all_goals simp only [foldType] at annotation
  all_goals repeat' first
    | solve | simp_all
    | split at annotation

theorem typed_count_represents (program : Program) (scope : Scope) (flags : Flags)
    (context : Core038.Expressions.Context) (info : Info) (query : Query)
    (typed : Typed program scope flags (.node info (.count query))) :
    Core038.EvaluationOperators.SuccessRepresents program.entities info.ty
      (evaluate context .normal (.node info (.count query))) :=
  Core038.EvaluationOperators.count_evaluation_represents program.entities context info query
    (count_annotation program scope flags info query typed).1

theorem typed_boolean_fold_represents (program : Program) (scope : Scope) (flags : Flags)
    (context : Core038.Expressions.Context) (info : Info) (op : FoldOp) (query : Query) (param : String) (body : Expr)
    (typed : Typed program scope flags (.node info (.fold op query param body)))
    (form : op = .any ∨ op = .all ∨ op = .unique) :
    Core038.EvaluationOperators.SuccessRepresents program.entities info.ty
      (evaluate context .normal (.node info (.fold op query param body))) :=
  Core038.EvaluationOperators.boolean_fold_evaluation_represents program.entities context info op query param body form
    (boolean_fold_annotation program scope flags info op query param body typed form)

theorem typed_strict_unwrap_represents (program : Program) (scope : Scope) (flags : Flags)
    (context : Core038.Expressions.Context) (info : Info) (arg : Expr)
    (typed : Typed program scope flags (.node info (.strictUnwrap arg)))
    (child : Core038.EvaluationOperators.SuccessRepresents program.entities arg.info.ty (evaluate context .normal arg)) :
    Core038.EvaluationOperators.SuccessRepresents program.entities info.ty
      (evaluate context .normal (.node info (.strictUnwrap arg))) :=
  Core038.EvaluationOperators.strict_unwrap_represents program.entities context info arg
    (strict_unwrap_annotation program scope flags info arg typed) child

theorem declared_nominal_shape (registry : Core038.TypeResolution.Registry) (ty : Ty)
    (declared : Core038.TypeResolution.DeclaredType registry ty) (n : NominalDecl) (same : ty = .nominal n) :
    Core038.EvaluationTyping.NominalShape n := by
  have facts : registry.nominals n.name = some n ∧ Core038.TypeResolution.NominalDeclared n := by
    simpa only [same, Core038.TypeResolution.DeclaredType] using declared
  exact facts.2.2

def arithmeticOperator : ArithmeticOp → Core038.OperationTyping.Arithmetic
  | .add => .add | .sub => .sub | .mul => .mul | .div => .div

theorem arithmetic_category_represents (schema : Values.Context) (context : Core038.Expressions.Context)
    (info : Info) (op : ArithmeticOp) (a b : Expr) (category : ArithmeticOutput info.ty) :
    Core038.EvaluationOperators.SuccessRepresents schema info.ty
      (evaluate context .normal (.node info (.arithmetic op a b))) := by
  cases ty : info.ty with
  | integer => simpa only [ty] using Core038.EvaluationOperators.integer_arithmetic_evaluation_represents schema context info op a b ty
  | exact unit => simpa only [ty] using Core038.EvaluationOperators.exact_arithmetic_evaluation_represents schema context info op a b unit ty
  | nominal n =>
    have cases : n.underlying = .integer ∨ (n.underlying = .decimal ∧ n.scale.isSome = true) := by
      simpa only [ArithmeticOutput, ty] using category
    rcases cases with integral | ⟨decimal, fixed⟩
    · simpa only [ty] using Core038.EvaluationOperators.nominal_integer_arithmetic_evaluation_represents schema context info op a b n ty integral
    · obtain ⟨scale, scaled⟩ := Option.isSome_iff_exists.mp fixed
      simpa only [ty] using Core038.EvaluationOperators.fixed_arithmetic_evaluation_represents schema context info op a b n scale ty decimal scaled
  | _ => simp [ArithmeticOutput, ty] at category

theorem typed_arithmetic_represents (registry : Core038.TypeResolution.Registry)
    (program : Program) (scope : Scope) (flags : Flags) (context : Core038.Expressions.Context)
    (info : Info) (op : ArithmeticOp) (a b : Expr)
    (typed : Typed program scope flags (.node info (.arithmetic op a b)))
    (declared : Core038.TypeResolution.DeclaredType registry info.ty) :
    Core038.EvaluationOperators.SuccessRepresents program.entities info.ty
      (evaluate context .normal (.node info (.arithmetic op a b))) := by
  have operation := (typed_operation program scope flags info (.arithmetic op a b)
    (.arithmetic (arithmeticOperator op)) [a,b] typed (by cases op <;> rfl)).1
  obtain ⟨original, cs, inferred, _⟩ := operation
  exact arithmetic_category_represents program.entities context info op a b
    (inferred_arithmetic_output (arithmeticOperator op) original info.ty cs
      (declared_nominal_shape registry info.ty declared) inferred)

theorem sum_category_represents (schema : Values.Context) (context : Core038.Expressions.Context)
    (info : Info) (query : Query) (param : String) (body : Expr) (category : ArithmeticOutput info.ty) :
    Core038.EvaluationOperators.SuccessRepresents schema info.ty
      (evaluate context .normal (.node info (.fold .sum query param body))) := by
  cases ty : info.ty with
  | integer => simpa only [ty] using Core038.EvaluationOperators.integer_sum_evaluation_represents schema context info query param body ty
  | exact unit => simpa only [ty] using Core038.EvaluationOperators.exact_sum_evaluation_represents schema context info query param body unit ty
  | nominal n =>
    have cases : n.underlying = .integer ∨ (n.underlying = .decimal ∧ n.scale.isSome = true) := by
      simpa only [ArithmeticOutput, ty] using category
    rcases cases with integral | ⟨decimal, fixed⟩
    · simpa only [ty] using Core038.EvaluationOperators.nominal_integer_sum_evaluation_represents schema context info query param body n ty integral
    · obtain ⟨scale, scaled⟩ := Option.isSome_iff_exists.mp fixed
      simpa only [ty] using Core038.EvaluationOperators.fixed_sum_evaluation_represents schema context info query param body n scale ty decimal scaled
  | _ => simp [ArithmeticOutput, ty] at category

theorem typed_sum_represents (registry : Core038.TypeResolution.Registry)
    (program : Program) (scope : Scope) (flags : Flags) (context : Core038.Expressions.Context)
    (info : Info) (query : Query) (param : String) (body : Expr)
    (typed : Typed program scope flags (.node info (.fold .sum query param body)))
    (declared : Core038.TypeResolution.DeclaredType registry info.ty) :
    Core038.EvaluationOperators.SuccessRepresents program.entities info.ty
      (evaluate context .normal (.node info (.fold .sum query param body))) := by
  have annotation := fold_annotation program scope flags info .sum query param body typed
  simp only [foldType] at annotation
  split at annotation
  · cases inferred : Core038.OperationTyping.infer (.arithmetic .add) [body.info.ty,body.info.ty] with
    | error err => simp [inferred, Except.toOption] at annotation
    | ok pair =>
      rcases pair with ⟨result, cs⟩
      have same : result = info.ty := by simpa [inferred, Except.toOption] using annotation
      have calculation : Core038.OperationTyping.infer (.arithmetic .add) [body.info.ty,body.info.ty] = .ok (info.ty,cs) := by
        simpa only [same] using inferred
      exact sum_category_represents program.entities context info query param body
        (inferred_arithmetic_output .add [body.info.ty,body.info.ty] info.ty cs
          (declared_nominal_shape registry info.ty declared) calculation)
  · cases annotation

theorem rescale_annotations (program : Program) (scope : Scope) (flags : Flags) (info : Info)
    (arg : Expr) (rounding : Core038.Rounding)
    (typed : Typed program scope flags (.node info (.rescale arg rounding))) :
    ∃ n scale, info.ty = .nominal n ∧ n.underlying = .decimal ∧ n.scale = some scale := by
  have data : ∃ n, info.ty = .nominal n ∧ n.underlying = .decimal ∧ n.scale.isSome = true := by
    cases typed with
    | node _ _ _ kind =>
      cases kind
      case rescale => exact ⟨_, by assumption, by assumption⟩
      case operation => simp_all [shape]
  obtain ⟨n, annotation, decimal, fixed⟩ := data
  obtain ⟨scale, scaled⟩ := Option.isSome_iff_exists.mp fixed
  exact ⟨n, scale, annotation, decimal, scaled⟩

theorem typed_rescale_represents (program : Program) (scope : Scope) (flags : Flags)
    (context : Core038.Expressions.Context) (info : Info) (arg : Expr) (rounding : Core038.Rounding)
    (typed : Typed program scope flags (.node info (.rescale arg rounding))) :
    Core038.EvaluationOperators.SuccessRepresents program.entities info.ty
      (evaluate context .normal (.node info (.rescale arg rounding))) := by
  obtain ⟨n, scale, annotation, decimal, scaled⟩ := rescale_annotations program scope flags info arg rounding typed
  exact Core038.EvaluationOperators.rescale_evaluation_represents program.entities context info arg rounding n scale annotation decimal scaled

theorem enum_optional_types (a b : Ty) (source target : EnumDecl)
    (types : enumTypes a b = some (source,target)) :
    ∃ optional, a = Core038.EvaluationOperators.EnumType optional source ∧
      b = Core038.EvaluationOperators.EnumType optional target := by
  unfold enumTypes at types
  split at types
  all_goals try contradiction
  all_goals simp only [Option.some.injEq, Prod.mk.injEq] at types
  all_goals obtain ⟨rfl, rfl⟩ := types
  all_goals first | exact ⟨false, rfl, rfl⟩ | exact ⟨true, rfl, rfl⟩

theorem enum_mapping_targets (source target : EnumDecl) (mapping : List (String × String)) (strict : Bool)
    (valid : enumMapping source target mapping strict = true) : ∀ pair ∈ mapping, pair.2 ∈ target.members := by
  have allRows : mapping.all (fun pair => source.members.contains pair.1 && target.members.contains pair.2) = true := by
    simp only [enumMapping, Bool.and_eq_true] at valid
    first | exact valid.1.1.2 | exact valid.2.1 | exact valid.1.2
  intro pair member
  have checked := List.all_eq_true.mp allRows pair member
  have parts : source.members.contains pair.1 = true ∧ target.members.contains pair.2 = true := by
    simpa only [Bool.and_eq_true] using checked
  simpa using parts.2

theorem typed_enum_map_represents (program : Program) (scope : Scope) (flags : Flags)
    (context : Core038.Expressions.Context) (info : Info) (arg : Expr) (mapping : List (String × String)) (strict : Bool)
    (typed : Typed program scope flags (.node info (.enumMap arg mapping strict)))
    (child : Core038.EvaluationOperators.SuccessRepresents program.entities arg.info.ty (evaluate context .normal arg)) :
    Core038.EvaluationOperators.SuccessRepresents program.entities info.ty
      (evaluate context .normal (.node info (.enumMap arg mapping strict))) := by
  have data : ∃ source target, enumTypes arg.info.ty info.ty = some (source,target) ∧ enumMapping source target mapping strict = true := by
    cases typed with
    | node _ _ _ kind =>
      cases kind
      case enumMap => exact ⟨_, _, by assumption, by assumption⟩
      case operation => simp_all [shape]
  obtain ⟨source, target, types, valid⟩ := data
  obtain ⟨optional, argument, annotation⟩ := enum_optional_types arg.info.ty info.ty source target types
  exact Core038.EvaluationOperators.enum_map_evaluation_represents program.entities context info arg mapping strict optional source target
    annotation argument (enum_mapping_targets source target mapping strict valid) child

theorem wrap_dispatch (n : NominalDecl) (original : List Ty) :
    Core038.OperationTyping.exactDispatch (.wrap n) original = Core038.OperationTyping.exactInner (.wrap n) original := by
  cases inner : Core038.OperationTyping.exactInner (.wrap n) original with
  | none => simp [Core038.OperationTyping.exactDispatch, inner]
  | some value =>
    cases value with
    | error err => simp [Core038.OperationTyping.exactDispatch, inner]
    | ok pair => rcases pair with ⟨ty, cs⟩; simp [Core038.OperationTyping.exactDispatch, inner]

theorem ordinary_wrap_result (n : NominalDecl) (original : List Ty) (result : Ty) (cs : List Conversion)
    (inferred : Core038.OperationTyping.ordinary (.wrap n) original = .ok (result, cs)) : result = .nominal n := by
  unfold Core038.OperationTyping.ordinary at inferred
  repeat' first
    | solve | simp_all
    | split at inferred

theorem unfixed_wrap_not_nominal (n : NominalDecl) (original : List Ty) (cs : List Conversion)
    (scaled : n.scale = none) :
    Core038.OperationTyping.exactDispatch (.wrap n) original ≠ some (.ok (.nominal n, cs)) := by
  intro impossible
  rw [wrap_dispatch] at impossible
  simp only [Core038.OperationTyping.exactInner] at impossible
  repeat' first
    | solve | simp_all
    | split at impossible

theorem normalized_unfixed_wrap_child (n : NominalDecl) (child : Ty) (scaled : n.scale = none)
    (normalized : NormalizedOperation (.wrap n) [child] (.nominal n)) :
    child = Core038.TypingOperators.primitiveType n.underlying := by
  obtain ⟨original, cs, inferred, converted⟩ := normalized
  have ordinary : Core038.OperationTyping.ordinary (.wrap n) original = .ok (.nominal n, cs) := by
    cases selected : Core038.OperationTyping.exactDispatch (.wrap n) original with
    | none => simpa [Core038.OperationTyping.infer, selected] using inferred
    | some value =>
      have same : value = .ok (.nominal n, cs) := by simpa [Core038.OperationTyping.infer, selected] using inferred
      exact False.elim (unfixed_wrap_not_nominal n original cs scaled (selected.trans (congrArg some same)))
  cases original with
  | nil => simp [Core038.OperationTyping.ordinary] at ordinary
  | cons a rest =>
    cases rest with
    | cons => simp [Core038.OperationTyping.ordinary] at ordinary
    | nil =>
      simp only [Core038.OperationTyping.ordinary] at ordinary
      cases coercion : coerce (Core038.TypingOperators.primitiveType n.underlying) a with
      | none => simp [coercion] at ordinary
      | some conversion =>
        cases conversion with
        | present => simp [coercion] at ordinary
        | keep =>
          have expected := coerce_keep_source _ _ coercion
          simp [coercion] at ordinary
          subst cs
          have argument : a = child := by simpa using converted
          exact argument.symm.trans expected.symm
        | toDecimal =>
          obtain ⟨expected, rfl⟩ := coerce_decimal_source _ _ coercion
          simp [coercion] at ordinary
          subst cs
          have argument : child = .decimal := by simpa using converted.symm
          exact argument.trans expected.symm

theorem kind_ratio_iff (ty : Ty) : Core038.OperationTyping.kind ty = .ratio ↔ ty = .exact .dimensionless := by
  cases ty with
  | exact unit => cases unit <;> simp [Core038.OperationTyping.kind]
  | nominal n =>
    by_cases underlying : n.underlying = .decimal <;> simp [Core038.OperationTyping.kind, underlying]
  | _ => simp [Core038.OperationTyping.kind]

attribute [local simp] kind_ratio_iff

theorem exact_wrap_preimage (n : NominalDecl) (original : List Ty) (cs : List Conversion)
    (inner : Core038.OperationTyping.exactInner (.wrap n) original = some (.ok (.exact (.nominal n), cs))) :
    original = [.exact .dimensionless] ∧ cs = [.keep] := by
  simp only [Core038.OperationTyping.exactInner] at inner
  repeat' first
    | solve | simp_all
    | split at inner

theorem normalized_exact_wrap_child (n : NominalDecl) (child : Ty)
    (normalized : NormalizedOperation (.wrap n) [child] (.exact (.nominal n))) : child = .exact .dimensionless := by
  obtain ⟨original, cs, inferred, converted⟩ := normalized
  cases selected : Core038.OperationTyping.exactDispatch (.wrap n) original with
  | none =>
    have ordinary : Core038.OperationTyping.ordinary (.wrap n) original = .ok (.exact (.nominal n), cs) := by
      simpa [Core038.OperationTyping.infer, selected] using inferred
    have impossible := ordinary_wrap_result n original (.exact (.nominal n)) cs ordinary
    cases impossible
  | some value =>
    have same : value = .ok (.exact (.nominal n), cs) := by
      simpa [Core038.OperationTyping.infer, selected] using inferred
    have inner := selected.trans (congrArg some same)
    rw [wrap_dispatch] at inner
    obtain ⟨rfl, rfl⟩ := exact_wrap_preimage n original cs inner
    simpa using converted.symm

theorem typed_wrap_represents (registry : Core038.TypeResolution.Registry)
    (program : Program) (scope : Scope) (flags : Flags) (context : Core038.Expressions.Context)
    (info : Info) (arg : Expr) (typed : Typed program scope flags (.node info (.wrap arg)))
    (declared : Core038.TypeResolution.DeclaredType registry info.ty)
    (child : Core038.EvaluationOperators.SuccessRepresents program.entities arg.info.ty (evaluate context .normal arg)) :
    Core038.EvaluationOperators.SuccessRepresents program.entities info.ty
      (evaluate context .normal (.node info (.wrap arg))) := by
  have shaped : ∃ op args, shape info.ty (.wrap arg) = some (op,args) := by
    cases typed with
    | node _ _ _ kind => cases kind; exact ⟨_, _, by assumption⟩
  obtain ⟨op, args, shaped⟩ := shaped
  cases ty : info.ty with
  | nominal n =>
    have operation := (typed_operation program scope flags info (.wrap arg) (.wrap n) [arg] typed
      (by simp only [shape, ty])).1
    cases scaled : n.scale with
    | none =>
      have argument := normalized_unfixed_wrap_child n arg.info.ty scaled (by simpa [ty] using operation)
      simpa only [ty] using Core038.EvaluationOperators.wrap_evaluation_represents program.entities context info arg n ty argument child
    | some scale =>
      have decimal := ((declared_nominal_shape registry info.ty declared n ty).2 scale scaled).1
      simpa only [ty] using Core038.EvaluationOperators.fixed_wrap_evaluation_represents program.entities context info arg n scale ty decimal scaled
  | exact unit =>
    cases unit with
    | dimensionless => simp [shape, ty] at shaped
    | nominal n =>
      have operation := (typed_operation program scope flags info (.wrap arg) (.wrap n) [arg] typed
        (by simp only [shape, ty])).1
      have argument := normalized_exact_wrap_child n arg.info.ty (by simpa [ty] using operation)
      simpa only [ty] using Core038.EvaluationOperators.exact_wrap_evaluation_represents program.entities context info arg n ty argument child
  | _ => simp [shape, ty] at shaped

theorem extreme_fold_annotation (program : Program) (scope : Scope) (flags : Flags) (info : Info)
    (op : FoldOp) (query : Query) (param : String) (body : Expr)
    (typed : Typed program scope flags (.node info (.fold op query param body)))
    (form : op = .minimum ∨ op = .maximum) : info.ty = .option body.info.ty := by
  have annotation := fold_annotation program scope flags info op query param body typed
  rcases form with rfl | rfl
  all_goals simp only [foldType] at annotation
  all_goals repeat' first
    | solve | simp_all
    | split at annotation

theorem typed_extreme_represents (program : Program) (scope : Scope) (flags : Flags)
    (context : Core038.Expressions.Context) (info : Info) (op : FoldOp) (query : Query) (param : String) (body : Expr)
    (typed : Typed program scope flags (.node info (.fold op query param body)))
    (form : op = .minimum ∨ op = .maximum)
    (children : ∀ row ∈ candidates context query,
      Core038.EvaluationOperators.SuccessRepresents program.entities body.info.ty
        (evaluate (candidateContext context row) .normal body)) :
    Core038.EvaluationOperators.SuccessRepresents program.entities info.ty
      (evaluate context .normal (.node info (.fold op query param body))) :=
  Core038.EvaluationOperators.extreme_evaluation_represents program.entities context info op query param body form
    (extreme_fold_annotation program scope flags info op query param body typed form)
    (typed_well_formed program scope flags _ typed) children

theorem derived_facts (program : Program) (scope : Scope) (flags : Flags) (info : Info)
    (names : String × String) (target : List UInt8) (actuals : List String) (formals : Scope) (order : Nat) (body : Expr)
    (typed : Typed program scope flags (.node info (.derived names target actuals formals order body))) :
    argumentsMatch scope formals actuals = true ∧ info.ty = body.info.ty ∧ Typed program formals {} body := by
  cases typed with
  | node _ _ _ kind =>
    cases kind
    case derived => exact ⟨by assumption, by assumption, by assumption⟩
    case operation => simp_all [shape]

theorem field_facts (program : Program) (scope : Scope) (flags : Flags) (info : Info) (param name : String)
    (typed : Typed program scope flags (.node info (.field param name))) :
    ∃ entity fields, lookup scope param = some (.entity entity) ∧ program.entities entity = some fields ∧
      lookup fields name = some info.ty := by
  cases typed with
  | node _ _ _ kind =>
    cases kind
    case field => exact ⟨_, _, by assumption, by assumption, by assumption⟩
    case operation => simp_all [shape]

theorem fold_body_typed (program : Program) (scope : Scope) (flags : Flags) (info : Info)
    (op : FoldOp) (query : Query) (param : String) (body : Expr)
    (typed : Typed program scope flags (.node info (.fold op query param body))) :
    Typed program (candidateScope scope param query.info.entity) {flags with queries := false, lambda := true} body := by
  cases typed with
  | node _ _ _ kind => cases kind <;> simp_all [shape]

theorem wrap_child_typed (program : Program) (scope : Scope) (flags : Flags) (info : Info) (arg : Expr)
    (typed : Typed program scope flags (.node info (.wrap arg))) : Typed program scope flags arg := by
  cases typed with
  | node _ _ _ kind =>
    cases kind
    case operation op args children normal members shaped =>
      have sameArgs : args = [arg] := by
        cases ty : info.ty with
        | nominal n =>
          have pair : Core038.OperationTyping.Op.wrap n = op ∧ [arg] = args := by simpa [shape, ty] using shaped
          exact pair.2.symm
        | exact unit =>
          cases unit with
          | dimensionless => simp [shape, ty] at shaped
          | nominal n =>
            have pair : Core038.OperationTyping.Op.wrap n = op ∧ [arg] = args := by simpa [shape, ty] using shaped
            exact pair.2.symm
        | _ => simp [shape, ty] at shaped
      exact children arg (by simp [sameArgs])

theorem strict_unwrap_child_typed (program : Program) (scope : Scope) (flags : Flags) (info : Info) (arg : Expr)
    (typed : Typed program scope flags (.node info (.strictUnwrap arg))) : Typed program scope flags arg := by
  cases typed with
  | node _ _ _ kind => cases kind <;> simp_all [shape]

theorem enum_map_child_typed (program : Program) (scope : Scope) (flags : Flags) (info : Info) (arg : Expr)
    (mapping : List (String × String)) (strict : Bool)
    (typed : Typed program scope flags (.node info (.enumMap arg mapping strict))) : Typed program scope flags arg := by
  cases typed with
  | node _ _ _ kind => cases kind <;> simp_all [shape]

theorem checked_child (registry : Core038.TypeResolution.Registry) (parent child : Expr)
    (edge : Core038.DeclaredExpressions.Child (.expression child) (.expression parent))
    (checked : Core038.DeclaredExpressions.checkExpression registry parent = true) :
    Core038.DeclaredExpressions.checkExpression registry child = true :=
  Core038.DeclaredExpressions.contained_checked registry _ _ (.via edge (.self _)) checked

-- Every proper-child representation premise is discharged recursively.
-- These are independent input/declaration judgments, not desired outputs.
-- Grid/exact-mode preservation and actual Rust correspondence remain separate.
theorem normal_evaluation_represents (registry : Core038.TypeResolution.Registry)
    (sound : Core038.TypeResolution.RegistrySound registry) (program : Program)
    (scope : Scope) (flags : Flags) (context : Core038.Expressions.Context) (expression : Expr)
    (typed : Typed program scope flags expression)
    (checked : Core038.DeclaredExpressions.checkExpression registry expression = true)
    (models : EnvironmentModels program.entities scope context.env)
    (rows : Core038.EvaluationInputs.StateModels program.entities (state context)) :
    Core038.EvaluationOperators.SuccessRepresents program.entities expression.info.ty
      (evaluate context .normal expression) := by
  cases expression with
  | node info kind =>
    have declared := Core038.DeclaredExpressions.root_type_declared registry sound (.node info kind) checked
    cases kind with
    | literal value =>
      obtain ⟨represented, outcome, represents⟩ := Core038.EvaluationInputs.literal_evaluation_represents program scope flags context info value typed
      intro raw evaluated
      have same : value = raw := Except.ok.inj (outcome.symm.trans evaluated)
      subst raw
      exact ⟨represented, represents⟩
    | parameter name =>
      obtain ⟨value, represented, outcome, represents⟩ := Core038.EvaluationInputs.parameter_evaluation_represents program scope flags context info name models typed
      intro raw evaluated
      have same : value = raw := Except.ok.inj (outcome.symm.trans evaluated)
      subst raw
      exact ⟨represented, represents⟩
    | field param name =>
      obtain ⟨entity, fields, bound, declaration, found⟩ := field_facts program scope flags info param name typed
      obtain ⟨value, represented, outcome, represents⟩ := Core038.EvaluationInputs.field_evaluation_represents program.entities scope context info param entity name fields models bound declaration found
      intro raw evaluated
      have same : value = raw := Except.ok.inj (outcome.symm.trans evaluated)
      subst raw
      exact ⟨represented, represents⟩
    | derived names target actuals formals order body =>
      obtain ⟨arguments, annotation, bodyTyped⟩ := derived_facts program scope flags info names target actuals formals order body typed
      apply Core038.EvaluationOperators.derived_represents program scope context info names target actuals formals order body models arguments annotation
      intro inner innerModels
      exact normal_evaluation_represents registry sound program formals {} {context with env := inner} body bodyTyped
        (checked_child registry _ body (.derived info names target actuals formals order body) checked) innerModels rows
    | comparison op a b =>
      exact typed_boolean_represents program scope flags context info (.comparison op a b) typed (by trivial)
    | arithmetic op a b =>
      exact typed_arithmetic_represents registry program scope flags context info op a b typed declared
    | allOf operands =>
      exact typed_boolean_represents program scope flags context info (.allOf operands) typed (by trivial)
    | anyOf operands =>
      exact typed_boolean_represents program scope flags context info (.anyOf operands) typed (by trivial)
    | negate arg =>
      exact typed_boolean_represents program scope flags context info (.negate arg) typed (by trivial)
    | memberOf arg values =>
      exact typed_boolean_represents program scope flags context info (.memberOf arg values) typed (by trivial)
    | isNone arg =>
      exact typed_boolean_represents program scope flags context info (.isNone arg) typed (by trivial)
    | isSome arg =>
      exact typed_boolean_represents program scope flags context info (.isSome arg) typed (by trivial)
    | valueOr arg fallback =>
      have children := (typed_operation program scope flags info (.valueOr arg fallback) .valueOr [arg,fallback] typed rfl).2
      exact typed_value_or_represents program scope flags context info arg fallback typed
        (normal_evaluation_represents registry sound program scope flags context arg (children arg (by simp))
          (checked_child registry _ arg (.valueOrLeft info arg fallback) checked) models rows)
        (normal_evaluation_represents registry sound program scope flags context fallback (children fallback (by simp))
          (checked_child registry _ fallback (.valueOrRight info arg fallback) checked) models rows)
    | someValue arg =>
      have childTyped := (typed_operation program scope flags info (.someValue arg) .someValue [arg] typed rfl).2 arg (by simp)
      exact typed_some_represents program scope flags context info arg typed
        (normal_evaluation_represents registry sound program scope flags context arg childTyped
          (checked_child registry _ arg (.someValue info arg) checked) models rows)
    | toDecimal arg =>
      exact typed_to_decimal_represents program scope flags context info arg typed
    | wrap arg =>
      exact typed_wrap_represents registry program scope flags context info arg typed declared
        (normal_evaluation_represents registry sound program scope flags context arg (wrap_child_typed program scope flags info arg typed)
          (checked_child registry _ arg (.wrap info arg) checked) models rows)
    | unwrap arg =>
      have childTyped := (typed_operation program scope flags info (.unwrap arg) .unwrap [arg] typed rfl).2 arg (by simp)
      exact typed_unwrap_represents program scope flags context info arg typed
        (normal_evaluation_represents registry sound program scope flags context arg childTyped
          (checked_child registry _ arg (.unwrap info arg) checked) models rows)
    | rescale arg rounding =>
      exact typed_rescale_represents program scope flags context info arg rounding typed
    | existsValue arg =>
      exact typed_boolean_represents program scope flags context info (.existsValue arg) typed (by trivial)
    | referenced arg =>
      exact typed_boolean_represents program scope flags context info (.referenced arg) typed (by trivial)
    | count query => exact typed_count_represents program scope flags context info query typed
    | fold op query param body =>
      have bodyTyped := fold_body_typed program scope flags info op query param body typed
      have perRow : ∀ row ∈ candidates context query,
          Core038.EvaluationOperators.SuccessRepresents program.entities body.info.ty
            (evaluate (candidateContext context row) .normal body) := by
        intro row member
        exact normal_evaluation_represents registry sound program (candidateScope scope param query.info.entity)
          {flags with queries := false, lambda := true} (candidateContext context row) body bodyTyped
          (checked_child registry _ body (.foldBody info op query param body) checked)
          (Core038.EvaluationInputs.query_candidate_environment_models program.entities scope context param query row models rows member) rows
      cases op with
      | any => exact typed_boolean_fold_represents program scope flags context info .any query param body typed (by simp)
      | all => exact typed_boolean_fold_represents program scope flags context info .all query param body typed (by simp)
      | unique => exact typed_boolean_fold_represents program scope flags context info .unique query param body typed (by simp)
      | sum => exact typed_sum_represents registry program scope flags context info query param body typed declared
      | minimum => exact typed_extreme_represents program scope flags context info .minimum query param body typed (by simp) perRow
      | maximum => exact typed_extreme_represents program scope flags context info .maximum query param body typed (by simp) perRow
    | strictUnwrap arg =>
      exact typed_strict_unwrap_represents program scope flags context info arg typed
        (normal_evaluation_represents registry sound program scope flags context arg (strict_unwrap_child_typed program scope flags info arg typed)
          (checked_child registry _ arg (.strictUnwrap info arg) checked) models rows)
    | enumMap arg mapping strict =>
      exact typed_enum_map_represents program scope flags context info arg mapping strict typed
        (normal_evaluation_represents registry sound program scope flags context arg (enum_map_child_typed program scope flags info arg mapping strict typed)
          (checked_child registry _ arg (.enumMap info arg mapping strict) checked) models rows)
termination_by sizeOf expression
decreasing_by all_goals first | decreasing_trivial | (simp_all; omega)

def QueryBodiesRepresent (schema : Values.Context) (context : Core038.Expressions.Context) (query : Query) : Prop :=
  match query with
  | .node _ .select => True
  | .node _ (.set _ a b) => QueryBodiesRepresent schema context a ∧ QueryBodiesRepresent schema context b
  | .node info (.where base param body) =>
    QueryBodiesRepresent schema context base ∧ ∀ row ∈ candidates context (.node info (.where base param body)),
      Core038.EvaluationOperators.SuccessRepresents schema .boolean
        (evaluate (candidateContext context row) .normal body)
termination_by sizeOf query
decreasing_by all_goals decreasing_trivial

theorem query_bodies_represent (registry : Core038.TypeResolution.Registry)
    (sound : Core038.TypeResolution.RegistrySound registry) (program : Program)
    (scope : Scope) (flags : Flags) (context : Core038.Expressions.Context) (query : Query)
    (typed : QueryTyped program scope flags query)
    (checked : Core038.DeclaredExpressions.checkQuery registry query = true)
    (models : EnvironmentModels program.entities scope context.env)
    (rows : Core038.EvaluationInputs.StateModels program.entities (state context)) :
    QueryBodiesRepresent program.entities context query := by
  cases query with
  | node info kind =>
    cases kind with
    | select => simp [QueryBodiesRepresent]
    | set op a b =>
      have leftTyped : QueryTyped program scope flags a := by cases typed; assumption
      have rightTyped : QueryTyped program scope flags b := by cases typed; assumption
      simp only [QueryBodiesRepresent]
      constructor
      · exact query_bodies_represent registry sound program scope flags context a leftTyped
          (Core038.DeclaredExpressions.contained_checked registry _ _ (.via (.setLeft info op a b) (.self _)) checked) models rows
      · exact query_bodies_represent registry sound program scope flags context b rightTyped
          (Core038.DeclaredExpressions.contained_checked registry _ _ (.via (.setRight info op a b) (.self _)) checked) models rows
    | «where» base param body =>
      have baseTyped : QueryTyped program scope flags base := by cases typed; assumption
      have bodyTyped : Typed program (candidateScope scope param info.entity) {flags with queries := false, lambda := true} body := by
        cases typed; assumption
      have annotation : body.info.ty = .boolean := by cases typed; assumption
      simp only [QueryBodiesRepresent]
      constructor
      · exact query_bodies_represent registry sound program scope flags context base baseTyped
          (Core038.DeclaredExpressions.contained_checked registry _ _ (.via (.whereBase info base param body) (.self _)) checked) models rows
      · intro row member
        have represented := normal_evaluation_represents registry sound program (candidateScope scope param info.entity)
          {flags with queries := false, lambda := true} (candidateContext context row) body bodyTyped
          (Core038.DeclaredExpressions.contained_checked registry _ _ (.via (.whereBody info base param body) (.self _)) checked)
          (Core038.EvaluationInputs.query_candidate_environment_models program.entities scope context param
            (.node info (.where base param body)) row models rows member) rows
        simpa only [annotation] using represented
termination_by sizeOf query
decreasing_by all_goals first | decreasing_trivial | (simp_all; omega)

theorem represented_boolean_value (schema : Values.Context) (raw : RawValue)
    (represented : Core038.EvaluationInputs.RawRepresents schema .boolean raw) : ∃ value, raw = .boolean value := by
  obtain ⟨value, _, kind, erased⟩ := represented
  cases value with
  | primitive p =>
    cases p with
    | boolean value => exact ⟨value, erased.symm⟩
    | _ => simp [typeOf, primitiveType] at kind
  | _ => simp [typeOf] at kind

theorem typed_where_boolean_conversion (registry : Core038.TypeResolution.Registry)
    (sound : Core038.TypeResolution.RegistrySound registry) (program : Program)
    (scope : Scope) (flags : Flags) (context : Core038.Expressions.Context)
    (info : QueryInfo) (base : Query) (param : String) (body : Expr)
    (typed : QueryTyped program scope flags (.node info (.where base param body)))
    (checked : Core038.DeclaredExpressions.checkQuery registry (.node info (.where base param body)) = true)
    (models : EnvironmentModels program.entities scope context.env)
    (rows : Core038.EvaluationInputs.StateModels program.entities (state context))
    (row : Core038.References.Row) (member : row ∈ candidates context (.node info (.where base param body)))
    (raw : RawValue) (evaluated : (evaluate (candidateContext context row) .normal body).outcome = .ok raw) :
    ∃ value, raw = .boolean value ∧ boolean raw = .ok value := by
  have represented := query_bodies_represent registry sound program scope flags context
    (.node info (.where base param body)) typed checked models rows
  simp only [QueryBodiesRepresent] at represented
  obtain ⟨value, same⟩ := represented_boolean_value program.entities raw (represented.2 row member raw evaluated)
  exact ⟨value, same, by simp only [same, boolean]⟩

end Core038.NormalizationConsequences
