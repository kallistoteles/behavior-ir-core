"""Executor-written expectations; never obtain expected types from proof output."""
import json
from pathlib import Path
import re
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
sys.path.insert(0, str(R / 'experiments/kernel037'))
from runner import read, guarded

ALIASES = {'V': 'Core038.Values', 'X': 'Core038.Expressions',
    'N': 'Core038.NormalizedTyping', 'I': 'Core038.EvaluationInputs',
    'O': 'Core038.EvaluationOperators', 'Q': 'Core038.Relational',
    'S': 'Core038.Sequencing', 'T': 'Core038.TypingOperators'}

def expand(text):
    return re.sub(r'\b(V|X|N|I|O|Q|S|T)\.', lambda match: ALIASES[match[1]] + '.', text)

SPECS = [
('boolean_operator_represents', '''∀ (schema : V.Context) (context : X.Context)
 (info : X.Info) (kind : X.ExprKind) (raw : V.RawValue), O.BooleanForm kind → info.ty = .boolean →
 (X.evaluate context .normal (.node info kind)).outcome = .ok raw → I.RawRepresents schema info.ty raw'''),
('integer_arithmetic_represents', '''∀ (schema : V.Context) (op : X.ArithmeticOp) (a b raw : V.RawValue),
 X.integerArithmetic op a b = .ok raw → I.RawRepresents schema .integer raw'''),
('some_value_represents', '''∀ (schema : V.Context) (context : X.Context) (info : X.Info) (arg : X.Expr),
 info.ty = .option arg.info.ty → V.wellFormed info.ty = true →
 O.SuccessRepresents schema arg.info.ty (X.evaluate context .normal arg) →
 O.SuccessRepresents schema info.ty (X.evaluate context .normal (.node info (.someValue arg)))'''),
('value_or_represents', '''∀ (schema : V.Context) (context : X.Context) (info : X.Info) (arg fallback : X.Expr),
 arg.info.ty = .option info.ty → O.SuccessRepresents schema arg.info.ty (X.evaluate context .normal arg) →
 O.SuccessRepresents schema info.ty (X.evaluate context .normal fallback) →
 O.SuccessRepresents schema info.ty (X.evaluate context .normal (.node info (.valueOr arg fallback)))'''),
('strict_unwrap_represents', '''∀ (schema : V.Context) (context : X.Context) (info : X.Info) (arg : X.Expr),
 arg.info.ty = .option info.ty → O.SuccessRepresents schema arg.info.ty (X.evaluate context .normal arg) →
 O.SuccessRepresents schema info.ty (X.evaluate context .normal (.node info (.strictUnwrap arg)))'''),
('derived_represents', '''∀ (program : N.Program) (scope : N.Scope) (context : X.Context) (info : X.Info)
 (names : String × String) (target : List UInt8) (actuals : List String) (formals : N.Scope) (order : Nat) (body : X.Expr),
 N.EnvironmentModels program.entities scope context.env → N.argumentsMatch scope formals actuals = true →
 info.ty = body.info.ty → (∀ inner, N.EnvironmentModels program.entities formals inner →
 O.SuccessRepresents program.entities body.info.ty (X.evaluate {context with env := inner} .normal body)) →
 O.SuccessRepresents program.entities info.ty (X.evaluate context .normal
 (.node info (.derived names target actuals formals order body)))'''),
('integer_sum_from_valid', '''∀ {α : Type} (onNumeric : Core038.NumericError → X.Error) (body : α → X.E Int)
 (rows : List α) (acc result : Int), Core038.IntValid acc →
 (Q.sumIntFrom onNumeric body acc rows).outcome = .ok result → Core038.IntValid result'''),
('exact_sum_from_valid', '''∀ {α : Type} (onNumeric : Core038.NumericError → X.Error) (body : α → X.E Rat)
 (rows : List α) (acc result : Rat), Core038.ExactValid acc →
 (Q.sumRatFrom .exact onNumeric body acc rows).outcome = .ok result → Core038.ExactValid result'''),
('integer_arithmetic_evaluation_represents', '''∀ (schema : V.Context) (context : X.Context) (info : X.Info)
 (op : X.ArithmeticOp) (a b : X.Expr), info.ty = .integer →
 O.SuccessRepresents schema info.ty (X.evaluate context .normal (.node info (.arithmetic op a b)))'''),
('integer_sum_evaluation_represents', '''∀ (schema : V.Context) (context : X.Context) (info : X.Info)
 (query : X.Query) (param : String) (body : X.Expr), info.ty = .integer →
 O.SuccessRepresents schema info.ty (X.evaluate context .normal (.node info (.fold .sum query param body)))'''),
('exact_sum_evaluation_represents', '''∀ (schema : V.Context) (context : X.Context) (info : X.Info)
 (query : X.Query) (param : String) (body : X.Expr) (unit : V.QuantityUnit), info.ty = .exact unit →
 O.SuccessRepresents schema info.ty (X.evaluate context .normal (.node info (.fold .sum query param body)))'''),
('rescale_evaluation_represents', '''∀ (schema : V.Context) (context : X.Context) (info : X.Info)
 (arg : X.Expr) (rounding : Core038.Rounding) (declaration : V.NominalDecl) (scale : Nat),
 info.ty = .nominal declaration → declaration.underlying = .decimal → declaration.scale = some scale →
 O.SuccessRepresents schema info.ty (X.evaluate context .normal (.node info (.rescale arg rounding)))'''),
('nominal_wrap_represents', '''∀ (schema : V.Context) (declaration : V.NominalDecl) (raw : V.RawValue),
 I.RawRepresents schema (T.primitiveType declaration.underlying) raw →
 I.RawRepresents schema (.nominal declaration) raw'''),
('nominal_unwrap_represents', '''∀ (schema : V.Context) (declaration : V.NominalDecl) (raw : V.RawValue),
 I.RawRepresents schema (.nominal declaration) raw →
 I.RawRepresents schema (T.primitiveType declaration.underlying) raw'''),
('unwrap_evaluation_represents', '''∀ (schema : V.Context) (context : X.Context) (info : X.Info)
 (arg : X.Expr) (declaration : V.NominalDecl), arg.info.ty = .nominal declaration →
 info.ty = T.primitiveType declaration.underlying →
 O.SuccessRepresents schema arg.info.ty (X.evaluate context .normal arg) →
 O.SuccessRepresents schema info.ty (X.evaluate context .normal (.node info (.unwrap arg)))'''),
('wrap_evaluation_represents', '''∀ (schema : V.Context) (context : X.Context) (info : X.Info)
 (arg : X.Expr) (declaration : V.NominalDecl), info.ty = .nominal declaration →
 arg.info.ty = T.primitiveType declaration.underlying →
 O.SuccessRepresents schema arg.info.ty (X.evaluate context .normal arg) →
 O.SuccessRepresents schema info.ty (X.evaluate context .normal (.node info (.wrap arg)))'''),
('to_decimal_evaluation_represents', '''∀ (schema : V.Context) (context : X.Context) (info : X.Info) (arg : X.Expr),
 info.ty = .decimal → O.SuccessRepresents schema info.ty
 (X.evaluate context .normal (.node info (.toDecimal arg)))'''),
('enum_map_evaluation_represents', '''∀ (schema : V.Context) (context : X.Context) (info : X.Info)
 (arg : X.Expr) (mapping : List (String × String)) (strict optional : Bool) (source target : V.EnumDecl),
 info.ty = O.EnumType optional target → arg.info.ty = O.EnumType optional source →
 (∀ pair ∈ mapping, pair.2 ∈ target.members) →
 O.SuccessRepresents schema arg.info.ty (X.evaluate context .normal arg) →
 O.SuccessRepresents schema info.ty (X.evaluate context .normal (.node info (.enumMap arg mapping strict)))'''),
('exact_arithmetic_evaluation_represents', '''∀ (schema : V.Context) (context : X.Context) (info : X.Info)
 (op : X.ArithmeticOp) (a b : X.Expr) (unit : V.QuantityUnit), info.ty = .exact unit →
 O.SuccessRepresents schema info.ty (X.evaluate context .normal (.node info (.arithmetic op a b)))'''),
('extreme_evaluation_represents', '''∀ (schema : V.Context) (context : X.Context) (info : X.Info)
 (op : X.FoldOp) (query : X.Query) (param : String) (body : X.Expr),
 (op = .minimum ∨ op = .maximum) → info.ty = .option body.info.ty → V.wellFormed info.ty = true →
 (∀ row ∈ X.candidates context query,
 O.SuccessRepresents schema body.info.ty (X.evaluate (X.candidateContext context row) .normal body)) →
 O.SuccessRepresents schema info.ty (X.evaluate context .normal (.node info (.fold op query param body)))'''),
('Checks.negate_exact', '''X.evaluate O.Checks.context .normal
 (.node O.Checks.boolInfo (.negate (.node O.Checks.boolInfo (.literal (.boolean false))))) =
 ⟨.ok (.boolean true), [.computed O.Checks.boolInfo .before .normal (.boolean false),
 .computed O.Checks.boolInfo .before .normal (.boolean true)]⟩'''),
('Checks.present_skips_failing_fallback', '''X.evaluate O.Checks.context .normal
 (.node O.Checks.intInfo (.valueOr O.Checks.presentOne O.Checks.missingInteger)) =
 ⟨.ok (.integer 1), [.computed O.Checks.intInfo .before .normal (.integer 1),
 .computed O.Checks.optionInfo .before .normal (.integer 1), .computed O.Checks.intInfo .before .normal (.integer 1)]⟩'''),
('Checks.absent_performs_fallback', '''(X.evaluate O.Checks.context .normal (.node O.Checks.intInfo
 (.valueOr (.node O.Checks.optionInfo (.literal .absent)) O.Checks.missingInteger))).outcome =
 .error ⟨.missingParameter "missing", O.Checks.intInfo, .before⟩'''),
('Checks.strict_absence_error', '''(X.evaluate O.Checks.context .normal (.node O.Checks.intInfo
 (.strictUnwrap (.node O.Checks.optionInfo (.literal .absent))))).outcome =
 .error ⟨.absentStrict "optional", O.Checks.intInfo, .before⟩'''),
('Checks.derived_exact_binding_and_events', '''X.evaluate {O.Checks.context with env := [("actual", .integer 7)]} .normal
 (.node O.Checks.intInfo (.derived ("alias", "definition") [9] ["actual"] [("formal", .integer)] 3
 (.node O.Checks.intInfo (.parameter "formal")))) = ⟨.ok (.integer 7),
 [.parameterRead O.Checks.intInfo .before "formal" (.integer 7),
 .computed O.Checks.intInfo .before .normal (.integer 7),
 .derived O.Checks.intInfo .before ("alias", "definition") [9] [("formal", .integer 7)] 3 (.integer 7),
 .computed O.Checks.intInfo .before .normal (.integer 7)]⟩'''),
('Checks.enum_mapping_uses_target_member', '''X.enumMap (.text "old") "member" [("old", "new")] = .ok (.text "new")'''),
('Checks.enum_mapping_missing_is_error', '''X.enumMap (.text "missing") "member" [("old", "new")] =
 .error (.unmappedEnum "member" "missing")'''),
('Checks.integer_sum_keeps_intermediate_overflow', '''(Q.sumInt (fun e => (⟨.numeric e, O.Checks.intInfo, .before⟩ : X.Error))
 (fun n : Int => (S.pure n : X.E Int)) [Core038.intMax, 1, -1]).outcome =
 .error ⟨.numeric .overflow, O.Checks.intInfo, .before⟩'''),
('Checks.minimum_tie_keeps_original_payload', '''Q.extreme true
 (fun item : String × Rat => (S.pure item : X.E (String × Rat)))
 [("first", 2), ("second", 2)] = S.pure (some ("first", 2))'''),
('Checks.empty_integer_sum_is_zero', '''(Q.sumInt (fun e => (⟨.numeric e, O.Checks.intInfo, .before⟩ : X.Error))
 (fun n : Int => (S.pure n : X.E Int)) []).outcome = .ok 0'''),
]

def main():
    roots = [dict(id=f'OE{i:02d}', declaration='Core038.EvaluationOperators.' + name,
        expected_type=expand(expected)) for i, (name, expected) in enumerate(SPECS, 1)]
    plan = json.loads(read(F / 'inputs/query-evaluation-plan-001.json'))
    plan.update(format='core038.evaluation-operators-plan068.v1',
        model_modules=plan['model_modules'] + ['Core038.EvaluationOperators', 'Core038.EvaluationOperatorChecks'],
        scope='Independent successful operator/derived/numeric-fold result preservation under explicit annotation/input/child obligations; independent exact examples. Whole typed-expression induction and actual Rust P1-P8 remain open.',
        resources='Phase42. Fresh compiled modules in owned cache; complete export/kernel logs in owned temporary root. Cache8GiB, tmp1GiB, evidence176MiB, CPU1, address8GiB, Lean4GiB, per-child2400s unchanged. Exact closed development outputs may be losslessly preserved before reclamation. No Native quality rerun for model-only work.')
    for path, value in [('evaluation-operator-roots068.json', roots), ('evaluation-operator-plan068.json', plan)]:
        target = guarded(F / 'inputs' / path)
        assert not target.exists()
        target.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(expected_roots=len(roots), universal_roots=20, concrete_exact_roots=10)))

if __name__ == '__main__':
    main()
