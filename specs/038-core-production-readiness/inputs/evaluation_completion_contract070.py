"""Freeze independently stated complete normal-result obligations before checking."""
import hashlib,json,re,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness'
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
BASE='8928d80d7e87e7d9b86ed82e12fa2deff09294b4'
ALIASES={'N':'Core038.NormalizedTyping','X':'Core038.Expressions','V':'Core038.Values','T':'Core038.TypeResolution','D':'Core038.DeclaredExpressions','I':'Core038.EvaluationInputs','O':'Core038.EvaluationOperators','C':'Core038.NormalizationConsequences','K':'Core038.NormalizationConsequences.Checks'}
def expand(text):return re.sub(r'\b(N|X|V|T|D|I|O|C|K)\.',lambda m:ALIASES[m[1]]+'.',text)
PREMISES='''∀ (registry : T.Registry), T.RegistrySound registry → ∀ (program : N.Program)
 (scope : N.Scope) (flags : N.Flags) (context : X.Context)'''
NEW=[
('C.normal_evaluation_represents',PREMISES+''' (expression : X.Expr), N.Typed program scope flags expression →
 D.checkExpression registry expression = true → N.EnvironmentModels program.entities scope context.env →
 I.StateModels program.entities (X.state context) → ∀ (raw : V.RawValue),
 (X.evaluate context .normal expression).outcome = .ok raw → ∃ value, V.Represents program.entities expression.info.ty raw value'''),
('C.query_bodies_represent',PREMISES+''' (query : X.Query), N.QueryTyped program scope flags query →
 D.checkQuery registry query = true → N.EnvironmentModels program.entities scope context.env →
 I.StateModels program.entities (X.state context) → C.QueryBodiesRepresent program.entities context query'''),
('C.typed_where_boolean_conversion',PREMISES+''' (info : X.QueryInfo) (base : X.Query) (param : String) (body : X.Expr),
 N.QueryTyped program scope flags (.node info (.where base param body)) →
 D.checkQuery registry (.node info (.where base param body)) = true →
 N.EnvironmentModels program.entities scope context.env → I.StateModels program.entities (X.state context) →
 ∀ (row : Core038.References.Row), row ∈ X.candidates context (.node info (.where base param body)) →
 ∀ (raw : V.RawValue), (X.evaluate (X.candidateContext context row) .normal body).outcome = .ok raw →
 ∃ (value : Bool), raw = .boolean value ∧ X.boolean raw = .ok value'''),
('O.decimal_sum_from_valid','''∀ {α : Type} (onNumeric : Core038.NumericError → X.Error) (body : α → X.E Rat)
 (rows : List α) (acc result : Rat), (Core038.Relational.sumRatFrom .decimal onNumeric body acc rows).outcome = .ok result → Core038.DecimalValid result'''),
('O.fixed_sum_from_valid','''∀ {α : Type} (onNumeric : Core038.NumericError → X.Error) (body : α → X.E Rat)
 (rows : List α) (scale : Nat) (acc result : Rat), (Core038.Relational.sumRatFrom (.fixed scale) onNumeric body acc rows).outcome = .ok result → Core038.FixedValid scale result'''),
('O.fixed_arithmetic_valid','''∀ (declaration : V.NominalDecl) (scale : Nat) (op : X.ArithmeticOp) (a b result : Rat),
 declaration.underlying = .decimal → declaration.scale = some scale → X.exactArithmetic (.nominal declaration) op a b = .ok result → Core038.FixedValid scale result'''),
('K.empty_registry_sound','T.RegistrySound K.emptyRegistry'),
('K.integer_literal_typed','∀ (n : Int), Core038.IntValid n → N.Typed K.emptyProgram [] {} (K.integerLiteral n)'),
('K.add_expression_typed','∀ (a b : Int), Core038.IntValid a → Core038.IntValid b → N.Typed K.emptyProgram [] {} (K.addExpression a b)'),
('K.lazy_expression_typed','N.Typed K.emptyProgram [] {} K.lazyExpression'),
('K.lazy_expression_checked','D.checkExpression K.emptyRegistry K.lazyExpression = true'),
('K.lazy_whole_expression_represents','''∀ (raw : V.RawValue), (X.evaluate K.emptyContext .normal K.lazyExpression).outcome = .ok raw →
 ∃ value, V.Represents K.emptyProgram.entities .integer raw value'''),
('K.integer_add_exact','(X.evaluate K.emptyContext .normal (K.addExpression 2 3)).outcome = .ok (.integer 5)'),
('K.typed_fallback_overflows_when_performed','(X.evaluate K.emptyContext .normal K.overflowingFallback).outcome = .error ⟨.numeric .overflow, K.integerInfo, .before⟩'),
('K.typed_present_skips_overflow_and_events','''X.evaluate K.emptyContext .normal K.lazyExpression =
 ⟨.ok (.integer 1), [.computed K.integerInfo .before .normal (.integer 1), .computed K.optionalInfo .before .normal (.integer 1), .computed K.integerInfo .before .normal (.integer 1)]⟩'''),
('K.fixed_sum_preserves_intermediate_overflow','''(Core038.Relational.sumRat (.fixed 0) id
 (fun q : Rat => (Core038.Sequencing.pure q : Core038.Sequencing.Evaluation Core038.NumericError Unit Rat))
 [mkRat (10^28 - 1) 1, 1, -1]).outcome = .error .overflow''')]
def main():
    plan=json.loads(read(F/'inputs/normalization-plan069.json'))
    roots=json.loads(read(F/'inputs/evaluation-operator-roots068.json'))+json.loads(read(F/'inputs/normalization-roots069.json'))
    roots += [dict(id=f'EC{i:02d}',declaration=expand(name),expected_type=expand(expected)) for i,(name,expected) in enumerate(NEW,1)]
    assert len({r['declaration'] for r in roots})==len(roots)
    foundations=[]
    for module in plan['model_modules']:
        path='specs/038-core-production-readiness/model/'+module.replace('.','/')+'.lean'
        raw=subprocess.check_output(['/nix/store/q9wb526c4vn8mz2sh24hpfxha83vqbsf-git-2.54.0/bin/git','show',BASE+':'+path],cwd=R)
        changing=module in ['Core038.EvaluationOperators','Core038.EvaluationOperatorChecks','Core038.NormalizationConsequences','Core038.NormalizationConsequencesChecks']
        prefix=raw[:raw.rindex(b'\nend ')] if changing else raw
        current=read(R/path); assert current.startswith(prefix) if changing else current==raw
        foundations.append(dict(module=module,base=BASE,path=path,mode='append-only' if changing else 'exact',prefix_bytes=len(prefix),prefix_sha256=hashlib.sha256(prefix).hexdigest()))
    plan['model_modules'].append('Core038.EvaluationCompletionChecks')
    bridge=read(F/'model/Core038/EvaluationCompletionChecks.lean')
    assert bridge==b'import Core038.EvaluationOperatorChecks\nimport Core038.NormalizationConsequencesChecks\n'
    plan.update(format='core038.evaluation-completion070.v1',foundations=foundations,aggregation_sha256=hashlib.sha256(bridge).hexdigest(),
        scope='Complete24-form successful normal-output representation under explicit typing/registry/environment/state premises; recursive query predicate preservation and Boolean conversion; checked fixed/decimal bounds; exact valid-input fixtures. Full admission, grid/exact-mode/progress/errors and actual Rust P1-P8/product remain open.',
        resources='Phase44; CPU1, cache8GiB, tmp1GiB, evidence176MiB, address8GiB, Lean4GiB, child2400s unchanged. Full raw exports each <=32MiB. Preserve qualified closed compiler outputs after each job. Reserve >=100MiB temporary and >=180MiB cache before first fresh proof; no resource-cap increase.')
    for name,value in [('evaluation-completion-roots070.json',roots),('evaluation-completion-plan070.json',plan)]:
        p=guarded(F/'inputs'/name);assert not p.exists();p.write_text(json.dumps(value,indent=2)+'\n')
    print(json.dumps(dict(expected_roots=len(roots),whole_product_complete=False)))
if __name__=='__main__':main()
