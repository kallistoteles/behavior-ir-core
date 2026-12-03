"""Independently written069 expected theorem types, frozen before fresh checking."""
import json
from pathlib import Path
import re
import sys
R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
ALIASES = {'V': 'Core038.Values', 'X': 'Core038.Expressions', 'N': 'Core038.NormalizedTyping',
    'O': 'Core038.EvaluationOperators'}
def expand(text):
    return re.sub(r'\b(V|X|N|O)\.', lambda m: ALIASES[m[1]] + '.', text)
SPECS = [
('boolean_annotation', """∀ (program : N.Program) (scope : N.Scope) (flags : N.Flags) (info : X.Info)
 (kind : X.ExprKind), N.Typed program scope flags (.node info kind) → O.BooleanForm kind → info.ty = .boolean"""),
('some_annotation', """∀ (program : N.Program) (scope : N.Scope) (flags : N.Flags) (info : X.Info) (arg : X.Expr),
 N.Typed program scope flags (.node info (.someValue arg)) → info.ty = .option arg.info.ty"""),
('value_or_annotations', """∀ (program : N.Program) (scope : N.Scope) (flags : N.Flags) (info : X.Info) (arg fallback : X.Expr),
 N.Typed program scope flags (.node info (.valueOr arg fallback)) →
 arg.info.ty = .option info.ty ∧ fallback.info.ty = info.ty"""),
('to_decimal_annotation', """∀ (program : N.Program) (scope : N.Scope) (flags : N.Flags) (info : X.Info) (arg : X.Expr),
 N.Typed program scope flags (.node info (.toDecimal arg)) → info.ty = .decimal"""),
('unwrap_annotations', """∀ (program : N.Program) (scope : N.Scope) (flags : N.Flags) (info : X.Info) (arg : X.Expr),
 N.Typed program scope flags (.node info (.unwrap arg)) → ∃ declaration,
 arg.info.ty = .nominal declaration ∧ info.ty = Core038.TypingOperators.primitiveType declaration.underlying"""),
('typed_boolean_represents', """∀ (program : N.Program) (scope : N.Scope) (flags : N.Flags) (context : X.Context)
 (info : X.Info) (kind : X.ExprKind), N.Typed program scope flags (.node info kind) → O.BooleanForm kind →
 O.SuccessRepresents program.entities info.ty (X.evaluate context .normal (.node info kind))"""),
('typed_some_represents', """∀ (program : N.Program) (scope : N.Scope) (flags : N.Flags) (context : X.Context)
 (info : X.Info) (arg : X.Expr), N.Typed program scope flags (.node info (.someValue arg)) →
 O.SuccessRepresents program.entities arg.info.ty (X.evaluate context .normal arg) →
 O.SuccessRepresents program.entities info.ty (X.evaluate context .normal (.node info (.someValue arg)))"""),
('typed_value_or_represents', """∀ (program : N.Program) (scope : N.Scope) (flags : N.Flags) (context : X.Context)
 (info : X.Info) (arg fallback : X.Expr), N.Typed program scope flags (.node info (.valueOr arg fallback)) →
 O.SuccessRepresents program.entities arg.info.ty (X.evaluate context .normal arg) →
 O.SuccessRepresents program.entities fallback.info.ty (X.evaluate context .normal fallback) →
 O.SuccessRepresents program.entities info.ty (X.evaluate context .normal (.node info (.valueOr arg fallback)))"""),
('typed_to_decimal_represents', """∀ (program : N.Program) (scope : N.Scope) (flags : N.Flags) (context : X.Context)
 (info : X.Info) (arg : X.Expr), N.Typed program scope flags (.node info (.toDecimal arg)) →
 O.SuccessRepresents program.entities info.ty (X.evaluate context .normal (.node info (.toDecimal arg)))"""),
('typed_unwrap_represents', """∀ (program : N.Program) (scope : N.Scope) (flags : N.Flags) (context : X.Context)
 (info : X.Info) (arg : X.Expr), N.Typed program scope flags (.node info (.unwrap arg)) →
 O.SuccessRepresents program.entities arg.info.ty (X.evaluate context .normal arg) →
 O.SuccessRepresents program.entities info.ty (X.evaluate context .normal (.node info (.unwrap arg)))"""),
('Checks.integer_conversion_preimage', 'N.NormalizedOperation .toDecimal [.integer] .decimal'),
]
def main():
    roots = [dict(id=f'NC{i:02d}', declaration='Core038.NormalizationConsequences.' + name,
        expected_type=expand(expected)) for i, (name, expected) in enumerate(SPECS, 1)]
    plan = json.loads(read(F / 'inputs/evaluation-operator-plan068.json'))
    plan.update(format='core038.normalization-consequences069.v1',
        model_modules=plan['model_modules'] + ['Core038.NormalizationConsequences', 'Core038.NormalizationConsequencesChecks'],
        scope='Five annotation consequences derived from the actual inference and conversion judgment, five typed normal-evaluation composition laws, one concrete nonvacuity case. Proper-child representation hypotheses remain explicit; complete syntax induction, numeric/fixed/exact and actual Native P1-P8 remain open.',
        resources='Phase43; CPU1, cache8GiB, tmp1GiB, evidence176MiB, address8GiB, Lean4GiB, child2400s unchanged. Fresh source compilation, expected-type/axiom audits, kernel replay and invalid-proof rejection. Complete closed065 raw measurement bytes verified against retained and published archives before reclaiming77028386bytes.')
    for name, value in [('normalization-roots069.json', roots), ('normalization-plan069.json', plan)]:
        p = guarded(F / 'inputs' / name)
        assert not p.exists()
        p.write_text(json.dumps(value, indent=2) + '\n')
    print(json.dumps(dict(expected_roots=len(roots), whole_product_complete=False)))
if __name__ == '__main__':
    main()
