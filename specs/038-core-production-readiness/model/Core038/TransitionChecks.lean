import Core038.Transitions

namespace Core038.Transitions.Checks
set_option warningAsError true
set_option pp.maxSteps 2000
set_option maxRecDepth 8192
set_option autoImplicit false
set_option linter.unusedSimpArgs false
open Core038.Values Core038.Expressions

@[simp] def i (ty : Ty) : Info := ⟨ty,[],{},""⟩
@[simp] def lit (n : Int) : Expr := .node (i .integer) (.literal (.integer n))
@[simp] def truth (b : Bool) : Expr := .node (i .boolean) (.literal (.boolean b))
@[simp] def get (p f : String) : Expr := .node (i .integer) (.field p f)
@[simp] def equal (a b : Expr) : Expr := .node (i .boolean) (.comparison .eq a b)
@[simp] def row (id : String) (x y : Int) : References.Row :=
  ⟨⟨"E",id⟩, .cons "id" (.identifier "E" id) (.cons "x" (.primitive (.integer x)) (.cons "y" (.primitive (.integer y)) .nil))⟩
@[simp] def decl : Entity := ⟨"E",[("id",.identifier "E"),("x",.integer),("y",.integer)],[],[],[]⟩
@[simp] def program : Program := ⟨[decl],[]⟩
@[simp] def before : References.State := ⟨[row "a" 1 2],[⟨"E","a"⟩]⟩
@[simp] def params : List Parameter := [⟨"p",.state,.entity "E"⟩]
@[simp] def env : Env := [("p",.entity (eraseFields (row "a" 1 2).fields))]
@[simp] def blank : Action := ⟨params,[],[],[],[],[],[]⟩
@[simp] def swap : Action := {blank with effects := [⟨"p","x",get "p" "y",i .integer⟩,⟨"p","y",get "p" "x",i .integer⟩]}
@[simp] def run (action : Action) : Outcome := execute .current program before action env
@[simp] def fieldResult (out : Outcome) (name : String) : Option RawValue :=
  (out.state.rows.head?).bind (fun r => lookupRawField (eraseFields r.fields) name)

theorem TC001 : (run swap).status = .allow := by transition_case
theorem TC002 : fieldResult (run swap) "x" = some (.integer 2) := by transition_case
theorem TC003 : fieldResult (run swap) "y" = some (.integer 1) := by transition_case
theorem TC004 : (run {swap with postconditions := [truth false]}).status = .deny := by transition_case
theorem TC005 : fieldResult (run {swap with postconditions := [truth false]}) "x" = some (.integer 1) := by transition_case
theorem TC006 : (run {blank with preconditions := [truth false]}).status = .deny := by transition_case
theorem TC007 : (run {blank with preconditions := [truth false, .node (i .boolean) (.parameter "missing")]}).status = .deny := by transition_case
theorem TC008 : (run {blank with creates := [⟨"E",.node (i (.identifier "E")) (.literal (.text "a")),[("x",lit 0),("y",lit 0)],i (.entity "E")⟩]}).status = .alreadyUsed := by transition_case
theorem TC009 : (run {blank with removes := [⟨"p",i (.entity "E")⟩]}).state.rows.length = 0 := by transition_case
theorem TC010 : References.wasUsed (run {blank with removes := [⟨"p",i (.entity "E")⟩]}).state ⟨"E","a"⟩ = true := by transition_case
theorem TC011 : (run {blank with creates := [⟨"E",.node (i (.identifier "E")) (.literal (.text "b")),[("x",lit 3),("y",lit 4)],i (.entity "E")⟩]}).state.rows.length = 2 := by transition_case
theorem TC012 : (run {blank with creates := [⟨"E",.node (i (.identifier "E")) (.literal (.text "a")),[("x",lit 0),("y",lit 0)],i (.entity "E")⟩], removes := [⟨"p",i (.entity "E")⟩]}).status = .lifecycleConflict := by transition_case
theorem TC013 : (run {blank with emissions := [⟨[],truth false,[("v",.integer,.node (i .integer) (.parameter "missing"))],i .boolean⟩]}).status = .allow := by transition_case
theorem TC014 : (run {blank with emissions := [⟨[],truth true,[("v",.integer,lit 1)],i .boolean⟩,⟨[],truth true,[("v",.integer,lit 1)],i .boolean⟩]}).commands.length = 2 := by transition_case
theorem TC015 : (run {blank with emissions := [⟨[],truth true,[("v",.integer,lit 1)],i .boolean⟩], postconditions := [truth false]}).commands = [] := by transition_case

@[simp] def needsA : Expr := .node (i .boolean) (.existsValue (.node (i (.identifier "E")) (.literal (.text "a"))))
@[simp] def dependent : Program := ⟨[{decl with invariants := [⟨"needsA","it",needsA,i .boolean,none⟩]}],[]⟩
@[simp] def two : References.State := ⟨[row "a" 1 2,row "b" 7 8],[⟨"E","a"⟩,⟨"E","b"⟩]⟩
@[simp] def removeA : Action := {blank with removes := [⟨"p",i (.entity "E")⟩]}

theorem TC016 : (execute .current dependent two removeA env).status = .deny := by transition_case
theorem TC017 : (execute .current dependent two removeA env).state.rows.length = 2 := by transition_case
theorem TC018 : (execute .archived dependent two removeA env).status = .allow := by transition_case
theorem TC019 : (execute .archived dependent two removeA env).state.rows.length = 1 := by transition_case

theorem TC020 : (run {swap with postconditions := [equal (get "p" "x") (lit 2)]}).status = .allow := by transition_case
theorem TC021 : (run {swap with preconditions := [equal (get "p" "x") (lit 1)], postconditions := [equal (get "p" "x") (lit 2)]}).status = .allow := by transition_case
theorem TC022 : ((run {swap with emissions := [⟨[],truth true,[("v",.integer,get "p" "x")],i .boolean⟩]}).commands.map (·.fields)) = [[("v",.integer 1)]] := by transition_case
theorem TC023 : ((run {blank with preconditions := [truth false, .node (i .boolean) (.parameter "missing")]}).trace.getLast?).map (·.result) = some .skipped := by transition_case

@[simp] def firstCause (out : Outcome) : Option Cause :=
  match out.reasons with | .evaluation error :: _ => some error.cause | _ => none
@[simp] def bad (name : String) : Expr := .node (i .integer) (.parameter name)
theorem TC024 : firstCause (run {blank with effects := [⟨"p","x",bad "first",i .integer⟩,⟨"p","y",bad "second",i .integer⟩]}) = some (.missingParameter "first") := by transition_case
theorem TC025 : fieldResult (run {blank with effects := [⟨"p","x",lit 99,i .integer⟩,⟨"p","y",bad "late",i .integer⟩]}) "x" = some (.integer 1) := by transition_case

@[simp] def positive : Program := ⟨[{decl with invariants := [⟨"positive","it",.node (i .boolean) (.comparison .gt (get "it" "x") (lit 0)),i .boolean,none⟩]}],[]⟩
@[simp] def createZero : Action := {blank with creates := [⟨"E",.node (i (.identifier "E")) (.literal (.text "b")),[("x",lit 0),("y",lit 0)],i (.entity "E")⟩]}
theorem TC026 : (execute .current positive before createZero env).status = .deny := by transition_case
theorem TC027 : (execute .current positive before createZero env).state.rows.length = 1 := by transition_case
@[simp] def global : Program := ⟨[decl],[⟨⟨"needsA","",needsA,i .boolean,none⟩,[("E",none)]⟩]⟩
theorem TC028 : (execute .current global before removeA env).status = .deny := by transition_case

@[simp] def refDecl : Entity := ⟨"R",[("id",.identifier "R"),("target",.identifier "E")],[⟨"target","E",false⟩],[],[]⟩
@[simp] def refRow : References.Row := ⟨⟨"R","r"⟩,.cons "id" (.identifier "R" "r") (.cons "target" (.identifier "E" "a") .nil)⟩
@[simp] def refProgram : Program := ⟨[decl,refDecl],[]⟩
@[simp] def refBefore : References.State := ⟨[row "a" 1 2,refRow],[⟨"E","a"⟩,⟨"R","r"⟩]⟩
theorem TC029 : (execute .current refProgram refBefore removeA env).status = .deny := by transition_case
theorem TC030 : (execute .current refProgram refBefore {removeA with params := params ++ [⟨"q",.state,.entity "R"⟩], removes := [⟨"p",i (.entity "E")⟩,⟨"q",i (.entity "R")⟩]} (env ++ [("q",.entity (eraseFields refRow.fields))])).status = .allow := by transition_case
theorem TC031 : (execute .current program {before with used := [⟨"E","a"⟩,⟨"E","b"⟩]} createZero env).status = .alreadyUsed := by transition_case
theorem TC032 : (execute .current ⟨[decl,⟨"R",[("id",.identifier "R")],[],[],[]⟩],[]⟩ before {blank with creates := [⟨"R",.node (i (.identifier "R")) (.literal (.text "a")),[],i (.entity "R")⟩]} env).status = .allow := by transition_case

end Core038.Transitions.Checks
