import Core038.EvaluationOperators

/- Independent expected universal statements precede the operator module.
   Development elaboration is not fresh kernel/native acceptance. -/
namespace Core038.EvaluationOperators.Checks
set_option warningAsError true
set_option autoImplicit false
set_option exponentiation.threshold 1024
open Core038.Values Core038.Expressions Core038.EvaluationInputs

example (schema : Values.Context) (context : Expressions.Context) (info : Info)
    (kind : ExprKind) (raw : RawValue) (form : BooleanForm kind)
    (annotation : info.ty = .boolean)
    (evaluated : (evaluate context .normal (.node info kind)).outcome = .ok raw) :
    RawRepresents schema info.ty raw :=
  boolean_operator_represents schema context info kind raw form annotation evaluated

example (schema : Values.Context) (op : ArithmeticOp) (a b raw : RawValue)
    (evaluated : integerArithmetic op a b = .ok raw) :
    RawRepresents schema .integer raw :=
  integer_arithmetic_represents schema op a b raw evaluated

example (a b : Expr) :
    ¬ BooleanForm (.arithmetic .add a b) := by
  simp [BooleanForm]

example : integerArithmetic .add (.integer Core038.intMax) (.integer 1) =
    .error (.numeric Core038.NumericError.overflow) := by decide

def context : Expressions.Context := {}
def intInfo : Info := {ty := .integer, display := "n"}
def boolInfo : Info := {ty := .boolean, display := "flag"}
def optionInfo : Info := {ty := .option .integer, display := "optional"}
def integerOne : Expr := .node intInfo (.literal (.integer 1))
def missingInteger : Expr := .node intInfo (.parameter "missing")
def presentOne : Expr := .node optionInfo (.someValue integerOne)

theorem negate_exact :
    evaluate context .normal (.node boolInfo (.negate (.node boolInfo (.literal (.boolean false))))) =
      ⟨.ok (.boolean true), [.computed boolInfo .before .normal (.boolean false),
        .computed boolInfo .before .normal (.boolean true)]⟩ := by
  simp [evaluate, finish, capture, Core038.Sequencing.bind, Core038.Sequencing.pure,
    causeChecked, boolean, context, resultValue]

theorem present_skips_failing_fallback :
    evaluate context .normal (.node intInfo (.valueOr presentOne missingInteger)) =
      ⟨.ok (.integer 1), [.computed intInfo .before .normal (.integer 1),
        .computed optionInfo .before .normal (.integer 1),
        .computed intInfo .before .normal (.integer 1)]⟩ := by
  simp [evaluate, finish, capture, Core038.Sequencing.bind, Core038.Sequencing.pure,
    presentOne, integerOne, context, resultValue]

theorem absent_performs_fallback :
    (evaluate context .normal (.node intInfo
      (.valueOr (.node optionInfo (.literal .absent)) missingInteger))).outcome =
      .error ⟨.missingParameter "missing", intInfo, .before⟩ := by
  simp [evaluate, finish, capture, Core038.Sequencing.bind, Core038.Sequencing.pure,
    missingInteger, causeChecked, lookupEnv, Expressions.failure, context]

theorem strict_absence_error :
    (evaluate context .normal (.node intInfo
      (.strictUnwrap (.node optionInfo (.literal .absent))))).outcome =
      .error ⟨.absentStrict "optional", intInfo, .before⟩ := by
  simp [evaluate, finish, capture, Core038.Sequencing.bind, Core038.Sequencing.pure,
    Expressions.failure, context, Expr.info, optionInfo]

theorem derived_exact_binding_and_events :
    evaluate {context with env := [("actual", .integer 7)]} .normal
      (.node intInfo (.derived ("alias", "definition") [9] ["actual"] [("formal", .integer)] 3
        (.node intInfo (.parameter "formal")))) =
      ⟨.ok (.integer 7), [.parameterRead intInfo .before "formal" (.integer 7),
        .computed intInfo .before .normal (.integer 7),
        .derived intInfo .before ("alias", "definition") [9] [("formal", .integer 7)] 3 (.integer 7),
        .computed intInfo .before .normal (.integer 7)]⟩ := by
  simp [evaluate, finish, capture, Core038.Sequencing.bind, Core038.Sequencing.pure,
    argumentEnv, lookupEnv, causeChecked, context, resultValue, Bind.bind, Except.bind]

theorem enum_mapping_uses_target_member :
    enumMap (.text "old") "member" [("old", "new")] = .ok (.text "new") := by rfl

theorem enum_mapping_missing_is_error :
    enumMap (.text "missing") "member" [("old", "new")] =
      .error (.unmappedEnum "member" "missing") := by rfl

theorem integer_sum_keeps_intermediate_overflow :
    (Core038.Relational.sumInt (fun e => (⟨.numeric e, intInfo, .before⟩ : Error))
      (fun n : Int => (Core038.Sequencing.pure n : E Int))
      [Core038.intMax, 1, -1]).outcome =
      .error ⟨.numeric .overflow, intInfo, .before⟩ := by decide

theorem minimum_tie_keeps_original_payload :
    Core038.Relational.extreme true
      (fun item : String × Rat => (Core038.Sequencing.pure item : E (String × Rat)))
      [("first", 2), ("second", 2)] = Core038.Sequencing.pure (some ("first", 2)) := by rfl

theorem empty_integer_sum_is_zero :
    (Core038.Relational.sumInt (fun e => (⟨.numeric e, intInfo, .before⟩ : Error))
      (fun n : Int => (Core038.Sequencing.pure n : E Int)) []).outcome = .ok 0 := by rfl

example {α : Type} (onNumeric : NumericError → Error) (body : α → E Rat)
    (rows : List α) (acc result : Rat)
    (evaluated : (Core038.Relational.sumRatFrom .decimal onNumeric body acc rows).outcome = .ok result) :
    DecimalValid result := decimal_sum_from_valid onNumeric body rows acc result evaluated

example {α : Type} (onNumeric : NumericError → Error) (body : α → E Rat)
    (rows : List α) (scale : Nat) (acc result : Rat)
    (evaluated : (Core038.Relational.sumRatFrom (.fixed scale) onNumeric body acc rows).outcome = .ok result) :
    FixedValid scale result := fixed_sum_from_valid onNumeric body rows scale acc result evaluated

example (schema : Values.Context) (context : Expressions.Context) (info : Info)
    (op : ArithmeticOp) (a b : Expr) (declaration : NominalDecl)
    (annotation : info.ty = .nominal declaration) (underlying : declaration.underlying = .integer) :
    SuccessRepresents schema info.ty (evaluate context .normal (.node info (.arithmetic op a b))) :=
    nominal_integer_arithmetic_evaluation_represents schema context info op a b declaration annotation underlying

end Core038.EvaluationOperators.Checks
