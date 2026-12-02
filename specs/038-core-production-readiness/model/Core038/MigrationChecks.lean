import Core038.Migrations

namespace Core038.Migrations.Checks
set_option warningAsError true
set_option autoImplicit false
set_option maxRecDepth 8192
set_option pp.maxSteps 1000
set_option linter.unusedSimpArgs false
open Core038.Values Core038.Expressions Core038.Transitions

@[simp] def i (ty : Ty) : Info := ⟨ty,[],{},""⟩
@[simp] def lit (n : Int) : Expr := .node (i .integer) (.literal (.integer n))
@[simp] def truth (b : Bool) : Expr := .node (i .boolean) (.literal (.boolean b))
@[simp] def get (name : String) : Expr := .node (i .integer) (.field "old" name)
@[simp] def row (id : String) (x y : Int) : References.Row :=
  ⟨⟨"E",id⟩,.cons "id" (.identifier "E" id) (.cons "x" (.primitive (.integer x)) (.cons "y" (.primitive (.integer y)) .nil))⟩
@[simp] def declaration : Entity := ⟨"E",[("id",.identifier "E"),("x",.integer),("y",.integer)],[],[],[]⟩
@[simp] def program : Program := ⟨[declaration],[]⟩
@[simp] def source : Versioned := ⟨[1],[3],program⟩
@[simp] def target : Versioned := ⟨[2],[4],program⟩
@[simp] def world : References.State := ⟨[row "a" 1 2],[⟨"E","a"⟩,⟨"E","retired-id"⟩]⟩
@[simp] def migration : Migration := ⟨[1],[2],[3],[4],[],[],[],[],[],[]⟩
@[simp] def run (m : Migration) : Outcome := execute m source target world
@[simp] def status (out : Outcome) : Option Code :=
  match out.result with | .error error => some error.code | _ => none
@[simp] def count (out : Outcome) : Nat :=
  match out.result with | .error error => error.count | _ => 0
@[simp] def firstRule (out : Outcome) : Option String :=
  match out.result with | .error error => error.rule | _ => none
@[simp] def fieldResult (out : Outcome) (name : String) : Option RawValue :=
  out.world.rows.head?.bind (fun row => lookupRawField (eraseFields row.fields) name)
@[simp] def rule (name : String) (body : Expr) : Rule := ⟨name,"it",body,i .boolean,none⟩
@[simp] def positive : Expr := .node (i .boolean) (.comparison .gt (.node (i .integer) (.field "it" "x")) (lit 0))
@[simp] def copyId : String × FieldSource := ("id",.copy "id")
@[simp] def change (fields : List (String × FieldSource)) : Migration := {migration with transforms := [("E",⟨copyId :: fields,[],none⟩)]}
@[simp] def swap : Migration := change [("x",.expr (get "y")),("y",.expr (get "x"))]

macro "migration_closed_case" : tactic => `(tactic|
  (simp only [i,lit,truth,get,row,declaration,program,source,target,world,migration,run,
    status,count,firstRule,fieldResult,rule,positive,copyId,change,swap]
   migration_case))

theorem MC001 : (run migration).result.isOk = true := by migration_closed_case
theorem MC002 : status (run {migration with sourceSchema := [9]}) = some .schemaMismatch := by migration_closed_case
theorem MC003 : status (run {migration with sourceBehavior := [9]}) = some .behaviorMismatch := by migration_closed_case
theorem MC004 : status (run {migration with sourceSchema := [9],sourceBehavior := [9]}) = some .schemaMismatch := by migration_closed_case
theorem MC005 : status (execute migration source target {world with rows := [row "a" 1 2,row "a" 3 4]}) = some .sourceInvalid := by migration_closed_case
theorem MC006 : status (execute {migration with retired := ["E"]} source {target with program := ⟨[],[]⟩} world) = some .retiredNotEmpty := by migration_closed_case
theorem MC007 : status (execute migration {source with program := ⟨[{declaration with constraints := [rule "positive" positive]}],[]⟩} target {world with rows := [row "a" (-1) 2]}) = some .sourceInvalid := by migration_closed_case
theorem MC008 : status (run {migration with requirements := [rule "r" (truth false)]}) = some .requirementFailed := by migration_closed_case
theorem MC009 : firstRule (run {migration with requirements := [rule "z" (truth false),rule "a" (truth false)]}) = some "a" := by migration_closed_case
theorem MC010 : firstRule (run {migration with requirements := [rule "a" (truth false),rule "b" (.node (i .boolean) (.parameter "missing"))]}) = some "a" := by migration_closed_case
theorem MC011 : fieldResult (run swap) "x" = some (.integer 2) := by migration_closed_case
theorem MC012 : fieldResult (run swap) "y" = some (.integer 1) := by migration_closed_case
theorem MC013 : fieldResult (run (change [("x",.expr (lit 99)),("y",.expr (get "x"))])) "y" = some (.integer 1) := by migration_closed_case
theorem MC014 : status (run (change [("x",.copy "missing"),("y",.copy "y")])) = some .transformError := by migration_closed_case
theorem MC015 : status (run (change [("x",.expr (.node (i .integer) (.parameter "missing"))),("y",.copy "y")])) = some .transformError := by migration_closed_case
theorem MC016 : status (execute migration source {target with program := ⟨[{declaration with invariants := [rule "bad" (truth false)]}],[]⟩} world) = some .invalidResult := by migration_closed_case
theorem MC017 : fieldResult (execute swap source {target with program := ⟨[{declaration with invariants := [rule "bad" (truth false)]}],[]⟩} world) "x" = some (.integer 1) := by migration_closed_case
theorem MC018 : (run swap).world.used = world.used := by migration_closed_case
theorem MC019 : firstRule (execute migration source {target with program := ⟨[{declaration with invariants := [rule "z" (truth false),rule "a" (truth false)]}],[]⟩} world) = some "a" := by migration_closed_case
theorem MC020 : count (execute migration source {target with program := ⟨[{declaration with invariants := [rule "bad" (truth false)]}],[]⟩} {world with rows := [row "a" 1 2,row "b" 3 4]}) = 2 := by migration_closed_case
theorem MC021 : (execute migration source target {world with rows := []}).result.isOk = true := by migration_closed_case
theorem MC022 : (run migration).world.rows.length = 1 := by migration_closed_case
theorem MC023 : (run migration).world.used = world.used := by migration_closed_case
theorem MC024 : status (run (change [("x",.expr (.node (i .integer) (.arithmetic .add (lit Core038.intMax) (lit 1)))),("y",.copy "y")])) = some .transformError := by migration_closed_case
theorem MC025 : status (execute {migration with requirements := [rule "no" (truth false)]} {source with program := ⟨program.entities,[⟨rule "global" (truth false),[]⟩]⟩} target world) = some .sourceInvalid := by migration_closed_case
theorem MC026 : status (execute migration source {target with program := ⟨program.entities,[⟨rule "global" (truth false),[]⟩]⟩} world) = some .invalidResult := by migration_closed_case
theorem MC027 : status (execute migration source {target with program := ⟨[{declaration with fields := [("id",.identifier "E"),("x",.text),("y",.integer)]}],[]⟩} world) = some .invalidResult := by migration_closed_case
theorem MC028 : (run (change [("x",.copy "x"),("y",.copy "y")])).result.isOk = true := by migration_closed_case
theorem MC029 : (run swap).result.toOption.map (fun product => product.entities.map (·.migrated)) = some [true] := by migration_closed_case
theorem MC030 : (run migration).result.toOption.map (fun product => product.entities.map (·.migrated)) = some [false] := by migration_closed_case

@[simp] def allPositive : Expr := .node (i .boolean) (.fold .all (.node ⟨"E",[],{}⟩ .select) "$unused" (.node (i .boolean) (.comparison .gt (.node (i .integer) (.field "$c" "x")) (lit 0))))
@[simp] def twelve : References.State := ⟨["a","b","c","d","e","f","g","h","i","j","k","l"].map (fun id => row id 0 1),[]⟩
@[simp] def exampleCount (out : Outcome) : Nat := match out.result with | .error error => error.entities.length | _ => 0

theorem MC031 : count (execute {migration with requirements := [rule "allPositive" allPositive]} source target ⟨[row "a" 0 1,row "b" 0 2],[]⟩) = 2 := by migration_closed_case
theorem MC032 : count (execute {migration with requirements := [rule "allPositive" allPositive]} source target twelve) = 12 := by migration_closed_case
theorem MC033 : exampleCount (execute {migration with requirements := [rule "allPositive" allPositive]} source target twelve) = 10 := by migration_closed_case

end Core038.Migrations.Checks
