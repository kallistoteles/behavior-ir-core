import Core038.Migrations

/- Independent single-counterexample migration semantics. Entry is a supplied
   normalized program pair and complete typed row, not native JSON admission.
   This API differs deliberately from complete-universe applyMigration.
   Native encoding, exact messages, facts/library and source correspondence
   remain separate obligations; this definition grants no storage authority. -/
namespace Core038.MigrationSingle
set_option warningAsError true
set_option autoImplicit false
set_option maxRecDepth 8192
open Core038.Values Core038.Expressions Core038.Transitions Core038.Migrations

def requirementsOne (ctx : Expressions.Context) (key : References.Identity) :
    List Rule → Except Refusal Unit
  | [] => .ok ()
  | rule :: rest =>
    match (evaluate ctx .normal rule.body).outcome with
    | .ok (.boolean true) => requirementsOne ctx key rest
    | .ok _ => .error (bounded .requirementFailed (some rule.name) [key] none (some rule.info))
    | .error error => .error (bounded .requirementFailed (some rule.name) [key] (some error) (some rule.info))

def firstLocalFailure (target : Program) (row : References.Row) : Option Failure :=
  let d := (entity target row.key.entity).getD ⟨row.key.entity,[],[],[],[]⟩
  let world : References.State := ⟨[row],[row.key]⟩
  let ctx := context .current target world world [] .before
  let failures := ruleFailures ctx (some row.key) (.entity (eraseFields row.fields))
    (d.constraints.mergeSort ruleLe ++ d.invariants.mergeSort ruleLe)
  let references := d.constraints.filterMap (fun rule => rule.reference.map (fun _ => rule.name))
  failures.find? (fun failure => !references.contains failure.name)

def transformOne (m : Migration) (source target : Versioned) (row : References.Row) :
    Except Refusal References.Row :=
  if source.behavior ≠ m.sourceBehavior ∨ target.behavior ≠ m.targetBehavior then
    .error (refuse .behaviorMismatch)
  else if !validRow source.program row then .error (refuse .sourceInvalid)
  else do
    let world : References.State := ⟨[row],[row.key]⟩
    let _ ← requirementsOne (context .current source.program world world m.constants .before)
      row.key (m.requirements.mergeSort ruleLe)
    let transformed ← transformRow m source target row
    if !validRow target.program transformed.row then .error (refuse .transformError)
    else match firstLocalFailure target.program transformed.row with
      | some failure => .error (bounded .invalidResult (some failure.name) [row.key]
          failure.cause (some failure.info))
      | none => .ok transformed.row

theorem behavior_mismatch (m : Migration) (source target : Versioned) (row : References.Row)
    (h : source.behavior ≠ m.sourceBehavior ∨ target.behavior ≠ m.targetBehavior) :
    transformOne m source target row = .error (refuse .behaviorMismatch) := by
  simp [transformOne,h]
theorem malformed_source (m : Migration) (source target : Versioned) (row : References.Row)
    (pair : source.behavior = m.sourceBehavior ∧ target.behavior = m.targetBehavior)
    (shape : validRow source.program row = false) :
    transformOne m source target row = .error (refuse .sourceInvalid) := by
  simp [transformOne,pair.1,pair.2,shape]
theorem requirements_empty (ctx : Expressions.Context) (key : References.Identity) :
    requirementsOne ctx key [] = .ok () := rfl
theorem requirement_error (ctx : Expressions.Context) (key : References.Identity)
    (rule : Rule) (rest : List Rule) (error : Expressions.Error)
    (h : (evaluate ctx .normal rule.body).outcome = .error error) :
    requirementsOne ctx key (rule :: rest) =
      .error (bounded .requirementFailed (some rule.name) [key] (some error) (some rule.info)) := by
  simp [requirementsOne,h]
theorem schema_irrelevant (m : Migration) (source target : Versioned) (row : References.Row)
    (sourceSchema targetSchema : List UInt8) :
    transformOne {m with sourceSchema := sourceSchema,targetSchema := targetSchema} source target row =
      transformOne m source target row := rfl

set_option linter.unusedSimpArgs false in
macro "single_case" : tactic => `(tactic|
  (simp +decide [transformOne,requirementsOne,firstLocalFailure]
   migration_case))

end Core038.MigrationSingle
