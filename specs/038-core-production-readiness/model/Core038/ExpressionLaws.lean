import Core038.Expressions

namespace Core038.Expressions.Laws
set_option warningAsError true
set_option autoImplicit false
set_option maxHeartbeats 2000000
open Core038.Expressions
open Core038.Values

theorem normal_literal (context : Context) (info : Info) (value : RawValue) :
    evaluate context .normal (.node info (.literal value)) =
      ⟨Except.ok value, [Event.computed info context.phase .normal value]⟩ := by
  simp [evaluate, capture, finish, resultValue, Sequencing.pure]

theorem all_false_skips_suffix (context : Context) (info first : Info) (rest : List Expr) :
    (evaluate context .normal
      (.node info (.allOf (.node first (.literal (.boolean false)) :: rest)))).outcome =
      Except.ok (.boolean false) := by
  simp [evaluate, capture, finish, resultValue, boolean, causeChecked,
    Sequencing.bind, Sequencing.pure, Core038.Relational.anyAll, List.attach]

theorem any_true_skips_suffix (context : Context) (info first : Info) (rest : List Expr) :
    (evaluate context .normal
      (.node info (.anyOf (.node first (.literal (.boolean true)) :: rest)))).outcome =
      Except.ok (.boolean true) := by
  simp [evaluate, capture, finish, resultValue, boolean, causeChecked,
    Sequencing.bind, Sequencing.pure, Core038.Relational.anyAll, List.attach]

theorem valueOr_nonempty_skips_fallback (context : Context) (info first : Info)
    (value : RawValue) (fallback : Expr) (present : value ≠ .absent) :
    (evaluate context .normal
      (.node info (.valueOr (.node first (.literal value)) fallback))).outcome = Except.ok value := by
  cases value <;> simp_all [evaluate, capture, finish, resultValue,
    Sequencing.bind, Sequencing.pure]

theorem derived_missing_bound_parameter (context : Context) (info bodyInfo : Info)
    (names : String × String) (target : List UInt8) (actuals : List String)
    (formals : List (String × Ty)) (order : Nat) (inner : Env) (missing : String)
    (bound : argumentEnv context.env formals actuals = Except.ok inner)
    (absent : lookupEnv inner missing = Except.error (.missingParameter missing)) :
    (evaluate context .normal (.node info (.derived names target actuals formals order
      (.node bodyInfo (.parameter missing))))).outcome =
      Except.error ⟨Cause.missingParameter missing, bodyInfo, context.phase⟩ := by
  simp [evaluate, capture, finish, causeChecked, failure, bound, absent,
    Sequencing.bind, Sequencing.pure]

theorem exact_integer_overflow (context : Context) (info left right : Info) (x y : Int)
    (overflow : ¬ Core038.IntValid (x + y)) :
    (evaluate context .exact (.node {info with ty := .integer}
      (.arithmetic .add (.node left (.literal (.integer x)))
        (.node right (.literal (.integer y)))))).outcome =
      Except.error ⟨Cause.numeric NumericError.overflow, {info with ty := .integer}, context.phase⟩ := by
  simp [evaluate, capture, finish, resultValue, integerArithmetic, integer, integerType,
    causeChecked, failure, intAdd, checkedInt, overflow, Sequencing.bind, Sequencing.pure,
    Bind.bind, Except.bind, Except.mapError]

end Core038.Expressions.Laws
