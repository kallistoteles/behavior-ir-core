import Core038.MigrationChecks
import Core038.MigrationSingle

namespace Core038.MigrationSingle.Checks
set_option warningAsError true
set_option autoImplicit false
set_option maxRecDepth 8192
set_option linter.unusedSimpArgs false
open Core038.Values Core038.Expressions Core038.Transitions Core038.Migrations Core038.Migrations.Checks

@[simp] def one : References.Row := row "a" 1 2
@[simp] def oneRun (m : Migration) : Except Refusal References.Row := transformOne m source target one
@[simp] def oneStatus (answer : Except Refusal References.Row) : Option Code :=
  match answer with | .error error => some error.code | _ => none
@[simp] def oneRule (answer : Except Refusal References.Row) : Option String :=
  match answer with | .error error => error.rule | _ => none
@[simp] def oneCount (answer : Except Refusal References.Row) : Nat :=
  match answer with | .error error => error.count | _ => 0
@[simp] def oneField (answer : Except Refusal References.Row) (name : String) : Option RawValue :=
  answer.toOption.bind (fun row => lookupRawField (eraseFields row.fields) name)
@[simp] def referenceRule : Rule := {rule "reference" (truth false) with reference := some "Other"}

macro "single_closed_case" : tactic => `(tactic|
  (simp only [one,oneRun,oneStatus,oneRule,oneCount,oneField,referenceRule,
    Core038.Migrations.Checks.i,Core038.Migrations.Checks.lit,Core038.Migrations.Checks.truth,Core038.Migrations.Checks.get,Core038.Migrations.Checks.row,Core038.Migrations.Checks.declaration,Core038.Migrations.Checks.program,Core038.Migrations.Checks.source,Core038.Migrations.Checks.target,Core038.Migrations.Checks.world,Core038.Migrations.Checks.migration,Core038.Migrations.Checks.rule,Core038.Migrations.Checks.positive,Core038.Migrations.Checks.copyId,Core038.Migrations.Checks.change,Core038.Migrations.Checks.swap]
   single_case))

theorem SC001 : (oneRun migration).isOk = true := by single_closed_case
theorem SC002 : oneStatus (oneRun {migration with sourceBehavior := [9]}) = some .behaviorMismatch := by single_closed_case
theorem SC003 : (oneRun {migration with sourceSchema := [9],targetSchema := [8]}).isOk = true := by single_closed_case
theorem SC004 : oneStatus (transformOne migration source target {one with fields := .nil}) = some .sourceInvalid := by single_closed_case
theorem SC005 : (transformOne migration {source with program := ⟨[{declaration with invariants := [rule "source-false" (truth false)]}],[]⟩} target one).isOk = true := by single_closed_case
theorem SC006 : (transformOne migration {source with program := ⟨program.entities,[⟨rule "source-global" (truth false),[]⟩]⟩} target one).isOk = true := by single_closed_case
theorem SC007 : (oneRun {migration with retired := ["E"]}).isOk = true := by single_closed_case
theorem SC008 : oneStatus (oneRun {migration with requirements := [rule "r" (truth false)]}) = some .requirementFailed := by single_closed_case
theorem SC009 : oneCount (oneRun {migration with requirements := [rule "r" (truth false)]}) = 1 := by single_closed_case
theorem SC010 : oneRule (oneRun {migration with requirements := [rule "z" (truth false),rule "a" (truth false)]}) = some "a" := by single_closed_case
theorem SC011 : oneCount (oneRun {migration with requirements := [rule "err" (.node (i .boolean) (.parameter "missing"))]}) = 1 := by single_closed_case
theorem SC012 : oneField (oneRun swap) "x" = some (.integer 2) := by single_closed_case
theorem SC013 : oneField (oneRun swap) "y" = some (.integer 1) := by single_closed_case
theorem SC014 : oneField (oneRun (change [("x",.expr (lit 99)),("y",.expr (get "x"))])) "y" = some (.integer 1) := by single_closed_case
theorem SC015 : oneStatus (oneRun (change [("x",.copy "missing"),("y",.copy "y")])) = some .transformError := by single_closed_case
theorem SC016 : oneStatus (oneRun (change [("x",.expr (.node (i .integer) (.arithmetic .add (lit Core038.intMax) (lit 1)))),("y",.copy "y")])) = some .transformError := by single_closed_case
theorem SC017 : oneStatus (transformOne migration source {target with program := ⟨[],[]⟩} one) = some .transformError := by single_closed_case
theorem SC018 : oneRule (transformOne migration source {target with program := ⟨[{declaration with constraints := [rule "z-constraint" (truth false)],invariants := [rule "a-invariant" (truth false)]}],[]⟩} one) = some "z-constraint" := by single_closed_case
theorem SC019 : (transformOne migration source {target with program := ⟨[{declaration with constraints := [referenceRule]}],[]⟩} one).isOk = true := by single_closed_case
theorem SC020 : oneRule (transformOne migration source {target with program := ⟨[{declaration with constraints := [referenceRule,rule "z-constraint" (truth false)]}],[]⟩} one) = some "z-constraint" := by single_closed_case
theorem SC021 : (transformOne migration source {target with program := ⟨program.entities,[⟨rule "target-global" (truth false),[]⟩]⟩} one).isOk = true := by single_closed_case
theorem SC022 : oneStatus (transformOne migration source {target with program := ⟨[{declaration with invariants := [rule "bad" (truth false)]}],[]⟩} one) = some .invalidResult := by single_closed_case
theorem SC023 : oneCount (transformOne migration source {target with program := ⟨[{declaration with invariants := [rule "bad" (truth false)]}],[]⟩} one) = 1 := by single_closed_case
theorem SC024 : (oneRun migration).toOption.map (·.key) = some one.key := by single_closed_case

end Core038.MigrationSingle.Checks
