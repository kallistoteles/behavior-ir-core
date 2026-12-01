import Core038.ExpressionLaws

namespace Core038.Expressions.Checks
set_option warningAsError true
set_option maxRecDepth 8192
set_option exponentiation.threshold 1024
set_option maxHeartbeats 4000000
open Core038.Values

-- Expose the proved well-founded equations and ordinary combinators before
-- reduction. This is a shared test normalizer; fixtures use different subsets.
macro "expression_case" : tactic => `(tactic| (
  set_option linter.unusedSimpArgs false in
    simp [evaluate, compileQuery, capture, finish, numericResult, resultValue,
      causeChecked, numericChecked, failure, integerArithmetic, exactArithmetic,
      exactValue, integerType, fixedScale, exactType, idEntity, boolean, integer,
      number, field, lookupEnv, lookupRawField, argumentEnv, enumMap,
      compareValues, compareNumbers, state, candidates, candidateContext,
      Expr.info, Query.info, List.attach, Core038.Relational.anyAll,
      Core038.Relational.members, Core038.Relational.accepts,
      Core038.Relational.unique, Core038.Relational.uniqueFrom,
      Core038.Relational.extreme, Core038.Relational.extremeFrom,
      Core038.Relational.sumInt, Core038.Relational.sumIntFrom,
      Core038.Relational.sumRat, Core038.Relational.sumRatFrom,
      Core038.Relational.checked, Core038.Relational.finishRat,
      Core038.Relational.stepRat, Core038.Relational.losslessFixed,
      Core038.rescale, Core038.exactAdd, Core038.exactSub, Core038.exactMul,
      Core038.exactDiv, Rat.add_def', Rat.sub_def', Rat.mul_def', Rat.div_def,
      Rat.inv_def, Sequencing.bind, Sequencing.pure] <;> decide))

@[simp] def nodeInfo (ty : Ty) (display : String := "") : Info := {ty := ty, display := display}
@[simp] def int (n : Int) : Expr := .node (nodeInfo .integer) (.literal (.integer n))
@[simp] def bool (b : Bool) : Expr := .node (nodeInfo .boolean) (.literal (.boolean b))
@[simp] def absent : Expr := .node (nodeInfo (.option .integer)) (.literal .absent)
@[simp] def param (ty : Ty) (name : String) : Expr := .node (nodeInfo ty name) (.parameter name)
@[simp] def add (a b : Expr) : Expr := .node (nodeInfo .integer) (.arithmetic .add a b)
@[simp] def compare (op : CompareOp) (a b : Expr) : Expr := .node (nodeInfo .boolean) (.comparison op a b)
@[simp] def integerResult (context : Context) (expression : Expr) : Except Cause (Option Int) :=
  ((evaluate context .normal expression).outcome.mapError (fun e => e.cause)).map
    (fun value => match value with | .integer n => some n | _ => none)
@[simp] def booleanResult (context : Context) (expression : Expr) : Except Cause (Option Bool) :=
  ((evaluate context .normal expression).outcome.mapError (fun e => e.cause)).map
    (fun value => match value with | .boolean b => some b | _ => none)
@[simp] def numberResult (context : Context) (expression : Expr) : Except Cause (Option Rat) :=
  ((evaluate context .normal expression).outcome.mapError (fun e => e.cause)).map
    (fun value => match value with
      | .integer n => some (n : Rat)
      | .decimal q | .exact q => some q
      | _ => none)
@[simp] def textResult (context : Context) (expression : Expr) : Except Cause (Option String) :=
  ((evaluate context .normal expression).outcome.mapError (fun e => e.cause)).map
    (fun value => match value with | .text s => some s | _ => none)

@[simp] def empty : Context := {}
theorem EC001 : integerResult empty (int 7) = .ok (some 7) := by expression_case
theorem EC002 : integerResult {empty with env := [("x", .integer 9)]}
    (param .integer "x") = .ok (some 9) := by expression_case
theorem EC003 : integerResult empty (param .integer "x") = .error (.missingParameter "x") := by expression_case
theorem EC004 : integerResult {empty with env := [("x", .entity (.cons "n" (.integer 3) .nil))]}
    (.node (nodeInfo .integer) (.field "x" "n")) = .ok (some 3) := by expression_case
theorem EC005 : integerResult empty (.node (nodeInfo .integer)
    (.derived ("d", "d") [] ["x"] [("a", .integer)] 0 (param .integer "a"))) =
      .error (.missingParameter "x") := by expression_case
theorem EC006 : integerResult {empty with env := [("x", .integer 11), ("hidden", .integer 99)]}
    (.node (nodeInfo .integer) (.derived ("d", "d") [] ["x"] [("a", .integer)] 0
      (add (param .integer "a") (int 1)))) = .ok (some 12) := by expression_case
theorem EC007 : integerResult {empty with env := [("x", .integer 11), ("hidden", .integer 99)]}
    (.node (nodeInfo .integer) (.derived ("d", "d") [] ["x"] [("a", .integer)] 0
      (param .integer "hidden"))) = .error (.missingParameter "hidden") := by expression_case
theorem EC008 : booleanResult empty (compare .lt (int 1) (int 2)) = .ok (some true) := by expression_case
theorem EC009 : integerResult empty (add (int intMax) (int 1)) = .error (.numeric .overflow) := by expression_case
theorem EC010 : booleanResult empty (.node (nodeInfo .boolean)
    (.allOf [bool false, param .boolean "skipped"])) = .ok (some false) := by expression_case
theorem EC011 : booleanResult empty (.node (nodeInfo .boolean)
    (.anyOf [bool true, param .boolean "skipped"])) = .ok (some true) := by expression_case
theorem EC012 : booleanResult empty (.node (nodeInfo .boolean) (.negate (bool false))) = .ok (some true) := by expression_case
theorem EC013 : booleanResult empty (.node (nodeInfo .boolean) (.memberOf (int 2) [.integer 1, .integer 2])) =
    .ok (some true) := by expression_case
theorem EC014 : booleanResult empty (.node (nodeInfo .boolean) (.isNone absent)) = .ok (some true) := by expression_case
theorem EC015 : booleanResult empty (.node (nodeInfo .boolean) (.isSome (int 1))) = .ok (some true) := by expression_case
theorem EC016 : integerResult empty (.node (nodeInfo .integer) (.valueOr (int 1) (param .integer "skipped"))) =
    .ok (some 1) := by expression_case
theorem EC017 : integerResult empty (.node (nodeInfo .integer) (.valueOr absent (int 2))) = .ok (some 2) := by expression_case
theorem EC018 : integerResult empty (.node (nodeInfo (.option .integer)) (.someValue (int 3))) = .ok (some 3) := by expression_case
theorem EC019 : numberResult empty (.node (nodeInfo .decimal) (.toDecimal (int 7))) = .ok (some 7) := by expression_case

@[simp] def amount : NominalDecl := ⟨"Amount", .decimal, ⟨true, true, true, true⟩, some 2, []⟩
@[simp] def integerNominal : NominalDecl := ⟨"Number", .integer, ⟨true, true, true, true⟩, none, []⟩
theorem EC020 : integerResult empty (.node (nodeInfo (.nominal integerNominal)) (.wrap (int 3))) =
    .ok (some 3) := by expression_case
theorem EC021 : integerResult empty (.node (nodeInfo .integer)
    (.unwrap (.node (nodeInfo (.nominal integerNominal)) (.literal (.integer 3))))) = .ok (some 3) := by expression_case

@[simp] def parent : References.Identity := ⟨"Parent", "p0"⟩
@[simp] def child : References.Identity := ⟨"Child", "c0"⟩
@[simp] def parentRow : References.Row := ⟨parent, .cons "id" (.identifier "Parent" "p0") .nil⟩
@[simp] def childRow : References.Row := ⟨child,
  .cons "id" (.identifier "Child" "c0") (.cons "owner" (.identifier "Parent" "p0")
    (.cons "score" (.primitive (.integer 3)) .nil))⟩
@[simp] def schema : References.Schema := fun name =>
  if name = "Child" then some [⟨"owner", "Parent", false⟩]
  else if name = "Parent" then some [] else none
@[simp] def world : Context := {
  before := ⟨[childRow, parentRow], [child, parent]⟩
  after := ⟨[childRow], [child, parent]⟩
  schema := schema}
@[simp] def parentId : Expr := .node (nodeInfo (.identifier "Parent")) (.literal (.text "p0"))
@[simp] def parentExists : Expr := .node (nodeInfo .boolean) (.existsValue parentId)
theorem EC022 : booleanResult world parentExists = .ok (some true) := by expression_case
theorem EC023 : booleanResult {world with phase := .after} parentExists = .ok (some false) := by expression_case
theorem EC024 : booleanResult {world with phase := .after}
    (.node (nodeInfo .boolean) (.referenced parentId)) = .ok (some true) := by expression_case
theorem EC025 : booleanResult world (.node (nodeInfo .boolean) (.existsValue
    (.node (nodeInfo (.option (.identifier "Parent"))) (.literal .absent)))) = .ok (some false) := by expression_case
@[simp] def selectChild : Query := .node {entity := "Child"} .select
@[simp] def count (query : Query) : Expr := .node (nodeInfo .integer) (.count query)
theorem EC026 : integerResult world (count selectChild) = .ok (some 1) := by expression_case
@[simp] def whereExists : Query := .node {entity := "Child"} (.where selectChild "c" parentExists)
theorem EC027 : integerResult {world with phase := .after} (count whereExists) = .ok (some 0) := by expression_case
theorem EC028 : integerResult {world with phase := .after, current := false} (count whereExists) =
    .ok (some 1) := by expression_case
@[simp] def broken : Query := .node {entity := "Child"}
  (.where selectChild "c" (param .boolean "right"))
theorem EC029 : integerResult world (count (.node {entity := "Child"} (.set .union selectChild broken))) =
    .error (.missingParameter "right") := by expression_case
@[simp] def score : Expr := .node (nodeInfo .integer) (.field "$c" "score")
@[simp] def folded (op : FoldOp) (ty : Ty) (body : Expr) : Expr :=
  .node (nodeInfo ty) (.fold op selectChild "candidate" body)
theorem EC030 : booleanResult world (folded .any .boolean (bool true)) = .ok (some true) := by expression_case
theorem EC031 : booleanResult world (folded .all .boolean (bool false)) = .ok (some false) := by expression_case
theorem EC032 : integerResult world (folded .sum .integer score) = .ok (some 3) := by expression_case
theorem EC033 : integerResult world (folded .minimum (.option .integer) score) = .ok (some 3) := by expression_case
theorem EC034 : integerResult world (folded .maximum (.option .integer) score) = .ok (some 3) := by expression_case
theorem EC035 : booleanResult world (folded .unique .boolean score) = .ok (some true) := by expression_case
theorem EC036 : integerResult empty (.node (nodeInfo .integer) (.strictUnwrap absent)) =
    .error (.absentStrict "") := by expression_case
@[simp] def sourceEnum : Expr := .node (nodeInfo .text "status") (.literal (.text "old"))
theorem EC037 : textResult empty (.node (nodeInfo .text) (.enumMap sourceEnum [("old", "new")] false)) =
    .ok (some "new") := by expression_case
theorem EC038 : textResult empty (.node (nodeInfo .text) (.enumMap sourceEnum [] true)) =
    .error (.unmappedEnum "status" "old") := by expression_case
theorem EC039 : integerResult empty (.node (nodeInfo (.option .integer)) (.enumMap absent [] true)) =
    .ok none := by expression_case

-- Numeric contexts retain non-integer arithmetic exactly until an explicit
-- narrowing, while integer nodes retain their own intermediate i64 checks.
@[simp] def ratio : Expr := .node (nodeInfo (.exact .dimensionless))
  (.arithmetic .div (int 1) (int 8))
@[simp] def rounded : Expr := .node (nodeInfo (.nominal amount)) (.rescale ratio .halfEven)
theorem EC040 : ((evaluate empty .exact ratio).outcome.mapError (fun e => e.cause)) =
    .ok (mkRat 1 8) := by expression_case
theorem EC041 : numberResult empty rounded = .ok (some (mkRat 3 25)) := by expression_case

end Core038.Expressions.Checks
