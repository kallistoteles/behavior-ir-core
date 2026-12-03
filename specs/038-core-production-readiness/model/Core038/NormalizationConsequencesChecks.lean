import Core038.NormalizationConsequences

namespace Core038.NormalizationConsequences.Checks
set_option autoImplicit false
set_option warningAsError true
open Core038.Values Core038.Expressions Core038.NormalizedTyping

example (program : Program) (scope : Scope) (flags : Flags) (info : Info)
    (kind : ExprKind) (typed : Typed program scope flags (.node info kind))
    (form : Core038.EvaluationOperators.BooleanForm kind) : info.ty = .boolean :=
  boolean_annotation program scope flags info kind typed form

example (program : Program) (scope : Scope) (flags : Flags) (info : Info) (arg : Expr)
    (typed : Typed program scope flags (.node info (.someValue arg))) :
    info.ty = .option arg.info.ty := some_annotation program scope flags info arg typed

example (program : Program) (scope : Scope) (flags : Flags) (info : Info) (arg fallback : Expr)
    (typed : Typed program scope flags (.node info (.valueOr arg fallback))) :
    arg.info.ty = .option info.ty ∧ fallback.info.ty = info.ty :=
  value_or_annotations program scope flags info arg fallback typed

example (program : Program) (scope : Scope) (flags : Flags) (info : Info) (arg : Expr)
    (typed : Typed program scope flags (.node info (.toDecimal arg))) : info.ty = .decimal :=
  to_decimal_annotation program scope flags info arg typed

example (program : Program) (scope : Scope) (flags : Flags) (info : Info) (arg : Expr)
    (typed : Typed program scope flags (.node info (.unwrap arg))) :
    ∃ declaration, arg.info.ty = .nominal declaration ∧
      info.ty = Core038.TypingOperators.primitiveType declaration.underlying :=
  unwrap_annotations program scope flags info arg typed

example (program : Program) (scope : Scope) (flags : Flags) (context : Core038.Expressions.Context)
    (info : Info) (kind : ExprKind) (typed : Typed program scope flags (.node info kind))
    (form : Core038.EvaluationOperators.BooleanForm kind) :
    Core038.EvaluationOperators.SuccessRepresents program.entities info.ty
      (evaluate context .normal (.node info kind)) :=
  typed_boolean_represents program scope flags context info kind typed form

example (program : Program) (scope : Scope) (flags : Flags) (context : Core038.Expressions.Context) (info : Info) (arg : Expr)
    (typed : Typed program scope flags (.node info (.someValue arg)))
    (child : Core038.EvaluationOperators.SuccessRepresents program.entities arg.info.ty
      (evaluate context .normal arg)) :
    Core038.EvaluationOperators.SuccessRepresents program.entities info.ty
      (evaluate context .normal (.node info (.someValue arg))) :=
  typed_some_represents program scope flags context info arg typed child

example (program : Program) (scope : Scope) (flags : Flags) (context : Core038.Expressions.Context) (info : Info) (arg fallback : Expr)
    (typed : Typed program scope flags (.node info (.valueOr arg fallback)))
    (child : Core038.EvaluationOperators.SuccessRepresents program.entities arg.info.ty (evaluate context .normal arg))
    (other : Core038.EvaluationOperators.SuccessRepresents program.entities fallback.info.ty
      (evaluate context .normal fallback)) :
    Core038.EvaluationOperators.SuccessRepresents program.entities info.ty
      (evaluate context .normal (.node info (.valueOr arg fallback))) :=
  typed_value_or_represents program scope flags context info arg fallback typed child other

example (program : Program) (scope : Scope) (flags : Flags) (context : Core038.Expressions.Context) (info : Info) (arg : Expr)
    (typed : Typed program scope flags (.node info (.toDecimal arg))) :
    Core038.EvaluationOperators.SuccessRepresents program.entities info.ty
      (evaluate context .normal (.node info (.toDecimal arg))) :=
  typed_to_decimal_represents program scope flags context info arg typed

example (program : Program) (scope : Scope) (flags : Flags) (context : Core038.Expressions.Context) (info : Info) (arg : Expr)
    (typed : Typed program scope flags (.node info (.unwrap arg)))
    (child : Core038.EvaluationOperators.SuccessRepresents program.entities arg.info.ty (evaluate context .normal arg)) :
    Core038.EvaluationOperators.SuccessRepresents program.entities info.ty
      (evaluate context .normal (.node info (.unwrap arg))) :=
  typed_unwrap_represents program scope flags context info arg typed child

theorem integer_conversion_preimage :
    NormalizedOperation .toDecimal [.integer] .decimal := by
  exact ⟨[.integer], [.keep], rfl, rfl⟩

example (registry : Core038.TypeResolution.Registry) (sound : Core038.TypeResolution.RegistrySound registry)
    (program : Program) (scope : Scope) (flags : Flags) (context : Core038.Expressions.Context) (expression : Expr)
    (typed : Typed program scope flags expression)
    (checked : Core038.DeclaredExpressions.checkExpression registry expression = true)
    (models : EnvironmentModels program.entities scope context.env)
    (rows : Core038.EvaluationInputs.StateModels program.entities (state context)) :
    Core038.EvaluationOperators.SuccessRepresents program.entities expression.info.ty (evaluate context .normal expression) :=
  normal_evaluation_represents registry sound program scope flags context expression typed checked models rows

example (registry : Core038.TypeResolution.Registry) (sound : Core038.TypeResolution.RegistrySound registry)
    (program : Program) (scope : Scope) (flags : Flags) (context : Core038.Expressions.Context) (query : Query)
    (typed : QueryTyped program scope flags query)
    (checked : Core038.DeclaredExpressions.checkQuery registry query = true)
    (models : EnvironmentModels program.entities scope context.env)
    (rows : Core038.EvaluationInputs.StateModels program.entities (state context)) :
    QueryBodiesRepresent program.entities context query :=
  query_bodies_represent registry sound program scope flags context query typed checked models rows

-- Concrete valid inputs make the whole-expression result nonvacuous.
def emptyRegistry : Core038.TypeResolution.Registry := ⟨fun _ => none, fun _ => none, fun _ => none⟩
def emptyProgram : Program := ⟨fun _ => none, fun _ => none⟩
def emptyContext : Core038.Expressions.Context := {schema := fun _ => none}
def integerInfo : Info := {ty := .integer, display := "Int"}
def optionalInfo : Info := {ty := .option .integer, display := "Option<Int>"}
def integerLiteral (n : Int) : Expr := .node integerInfo (.literal (.integer n))
def addExpression (a b : Int) : Expr := .node integerInfo (.arithmetic .add (integerLiteral a) (integerLiteral b))
def overflowingFallback : Expr := addExpression Core038.intMax 1
def presentOne : Expr := .node optionalInfo (.someValue (integerLiteral 1))
def lazyExpression : Expr := .node integerInfo (.valueOr presentOne overflowingFallback)

theorem empty_registry_sound : Core038.TypeResolution.RegistrySound emptyRegistry := by
  constructor
  · intro name n found; cases found
  · intro name e found; cases found

theorem integer_literal_typed (n : Int) (bounded : Core038.IntValid n) :
    Typed emptyProgram [] {} (integerLiteral n) := by
  apply Typed.node _ _ (by rfl)
  exact KindTyped.literal _ _ (.primitive (.integer n)) ⟨Core038.Values.WellTyped.primitive _ bounded, rfl, rfl⟩ rfl trivial

theorem add_expression_typed (a b : Int) (left : Core038.IntValid a) (right : Core038.IntValid b) :
    Typed emptyProgram [] {} (addExpression a b) := by
  apply Typed.node _ _ (by rfl)
  refine KindTyped.operation _ _ (.arithmetic .add) [integerLiteral a,integerLiteral b] rfl ?_ (by trivial) ?_
  · intro child member
    simp at member
    rcases member with rfl | rfl
    · exact integer_literal_typed a left
    · exact integer_literal_typed b right
  · exact ⟨[.integer,.integer],[.keep,.keep],rfl,by simp [conversionTypes,conversionType,integerLiteral,integerInfo,Expr.info]⟩

theorem present_one_typed : Typed emptyProgram [] {} presentOne := by
  apply Typed.node _ _ (by rfl)
  refine KindTyped.operation _ _ .someValue [integerLiteral 1] rfl ?_ (by trivial) ?_
  · intro child member
    have same : child = integerLiteral 1 := by simpa using member
    subst child
    exact integer_literal_typed 1 (by decide)
  · exact ⟨[.integer],[.keep],rfl,by simp [conversionTypes,conversionType,integerLiteral,integerInfo,Expr.info]⟩

theorem lazy_expression_typed : Typed emptyProgram [] {} lazyExpression := by
  apply Typed.node _ _ (by rfl)
  refine KindTyped.operation _ _ .valueOr [presentOne,overflowingFallback] rfl ?_ (by trivial) ?_
  · intro child member
    simp at member
    rcases member with rfl | rfl
    · exact present_one_typed
    · exact add_expression_typed Core038.intMax 1 (by decide) (by decide)
  · exact ⟨[.option .integer,.integer],[.keep,.keep],rfl,
      by simp [conversionTypes,conversionType,presentOne,optionalInfo,overflowingFallback,addExpression,integerInfo,Expr.info]⟩

attribute [local simp] emptyContext integerInfo optionalInfo integerLiteral addExpression overflowingFallback presentOne lazyExpression
  Core038.intAdd Core038.intSub Core038.intMul Core038.checkedInt Core038.IntValid Core038.intMin Core038.intMax
  evaluate finish capture integerType integerArithmetic integer causeChecked resultValue Expressions.failure
  Core038.Sequencing.bind Core038.Sequencing.pure Bind.bind Except.bind Expr.info Except.mapError

theorem lazy_expression_checked : Core038.DeclaredExpressions.checkExpression emptyRegistry lazyExpression = true := by
  simp [Core038.DeclaredExpressions.checkExpression, Core038.DeclaredExpressions.requirements,
    Core038.DeclaredExpressions.checkRequirement, Core038.DeclaredExpressions.checkType, Core038.Values.isOption]

theorem empty_environment_models : EnvironmentModels emptyProgram.entities [] emptyContext.env := by
  intro name ty found
  simp [lookup] at found

theorem empty_rows_model : Core038.EvaluationInputs.StateModels emptyProgram.entities (state emptyContext) := by
  intro row member
  simp [emptyContext,state] at member

theorem lazy_whole_expression_represents :
    Core038.EvaluationOperators.SuccessRepresents emptyProgram.entities .integer (evaluate emptyContext .normal lazyExpression) :=
  normal_evaluation_represents emptyRegistry empty_registry_sound emptyProgram [] {} emptyContext lazyExpression
    lazy_expression_typed lazy_expression_checked empty_environment_models empty_rows_model

theorem integer_add_exact : (evaluate emptyContext .normal (addExpression 2 3)).outcome = .ok (.integer 5) := by simp

theorem typed_fallback_overflows_when_performed :
    (evaluate emptyContext .normal overflowingFallback).outcome =
      .error ⟨.numeric .overflow, integerInfo, .before⟩ := by simp

theorem typed_present_skips_overflow_and_events : evaluate emptyContext .normal lazyExpression =
    ⟨.ok (.integer 1), [.computed integerInfo .before .normal (.integer 1),
      .computed optionalInfo .before .normal (.integer 1), .computed integerInfo .before .normal (.integer 1)]⟩ := by simp

-- Every input and final mathematical sum is fixed-scale valid. The second
-- prefix exceeds the coefficient bound and must fail before cancellation.
set_option maxRecDepth 8192 in
set_option exponentiation.threshold 1024 in
theorem fixed_sum_preserves_intermediate_overflow :
    (Core038.Relational.sumRat (.fixed 0) id
      (fun q : Rat => (Core038.Sequencing.pure q : Core038.Sequencing.Evaluation Core038.NumericError Unit Rat))
      [mkRat (10^28 - 1) 1, 1, -1]).outcome = .error .overflow := by
  simp only [Core038.Relational.sumRat, Core038.Relational.sumRatFrom, Core038.Relational.stepRat,
    Core038.Relational.losslessFixed, Core038.Relational.checked, Core038.Relational.finishRat,
    Core038.exactAdd, Core038.checkedExact, Core038.rescale, Core038.roundInteger,
    Core038.Sequencing.bind, Core038.Sequencing.pure, Bind.bind, Except.bind, Rat.add_def', Rat.mul_def']
  decide

end Core038.NormalizationConsequences.Checks
