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

end Core038.NormalizationConsequences.Checks
