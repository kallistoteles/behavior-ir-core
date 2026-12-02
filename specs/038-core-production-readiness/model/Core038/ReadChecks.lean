import Core038.Reads

namespace Core038.Reads.Checks
set_option warningAsError true
set_option autoImplicit false
set_option maxRecDepth 8192
set_option pp.maxSteps 1000
set_option linter.unusedSimpArgs false
open Core038.Values Core038.Expressions Core038.Transitions

@[simp] def i (ty : Ty) : Info := ⟨ty,[],{},""⟩
@[simp] def lit (n : Int) : Expr := .node (i .integer) (.literal (.integer n))
@[simp] def truth (b : Bool) : Expr := .node (i .boolean) (.literal (.boolean b))
@[simp] def row (id : String) (x : Int) : References.Row := ⟨⟨"E",id⟩,.cons "id" (.identifier "E" id) (.cons "x" (.primitive (.integer x)) .nil)⟩
@[simp] def declaration : Entity := ⟨"E",[("id",.identifier "E"),("x",.integer)],[],[],[]⟩
@[simp] def program : Program := ⟨[declaration],[]⟩
@[simp] def world : References.State := ⟨[row "a" 1],[⟨"E","a"⟩]⟩
@[simp] def env : Env := [("p",.entity (eraseFields (row "a" 1).fields))]
@[simp] def definition (body : Body) : Definition := ⟨"read",true,[],body,i .integer⟩
@[simp] def run (body : Body) : Outcome := execute .current program world (definition body) env
@[simp] def select : Query := .node ⟨"E",[],{}⟩ .select
@[simp] def item : Item := .field "x" (i .integer)
@[simp] def projection (over : Over) (items : List Item) : Projection := ⟨"E",over,items⟩
@[simp] def ids (out : Outcome) : List String :=
  match out.result with
  | .ok (.table rows) => rows.filterMap (fun fields => match lookupRawField fields "id" with | some (.text id) => some id | _ => none)
  | _ => []

theorem RC001 : (run (.value (lit 7))).result = .ok (.value (.integer 7)) := by read_case
theorem RC002 : (run (.value (.node (i .integer) (.parameter "absent")))).status = .evaluationError := by read_case
theorem RC003 : (run (.project (projection (.param "p") [item]))).result = .ok (.record (.cons "id" (.text "a") (.cons "x" (.integer 1) .nil))) := by read_case
theorem RC004 : ids (execute .current program ⟨[row "b" 2,row "a" 1],[]⟩ (definition (.project (projection (.query select) [item]))) []) = ["a","b"] := by read_case
theorem RC005 : (execute .current program ⟨[],[]⟩ (definition (.project (projection (.query select) [item]))) []).result = .ok (.table []) := by read_case
@[simp] def derived : Item := .derived "dx" [] [("it",.entity "E")] 0 (.node (i .integer) (.field "it" "x")) (i .integer)
theorem RC006 : (run (.project (projection (.param "p") [derived]))).result = .ok (.record (.cons "id" (.text "a") (.cons "dx" (.integer 1) .nil))) := by read_case
@[simp] def firstProjectionError (out : Outcome) : Option (String × String × String) :=
  match out.result with | .error (.projection entity id name _) => some (entity,id,name) | _ => none
theorem RC007 : firstProjectionError (execute .current program ⟨[row "b" 2,row "a" 1],[]⟩ (definition (.project (projection (.query select) [.field "missing" (i .integer),.field "later" (i .integer)]))) []) = some ("E","a","missing") := by read_case
theorem RC008 : (run (.project (projection (.param "absent") [item]))).status = .evaluationError := by read_case

@[simp] def constrained (body : Expr) : Program := ⟨[{declaration with constraints := [⟨"c","it",body,i .boolean,none⟩]}],[]⟩
@[simp] def argument (role : Role) : Definition := {definition (.value (lit 7)) with params := [⟨"p",role,.entity "E"⟩]}
theorem RC009 : (execute .current (constrained (truth false)) ⟨[],[]⟩ (argument .input) env).status = .invalidInput := by read_case
theorem RC010 : (execute .current (constrained (truth false)) ⟨[],[]⟩ (argument .context) env).status = .invalidContext := by read_case
@[simp] def badPredicate : Expr := .node (i .boolean) (.comparison .gt (.node (i .integer) (.arithmetic .add (.node (i .integer) (.field "it" "x")) (lit 1))) (lit 0))
@[simp] def overflowEnv : Env := [("p",.entity (eraseFields (row "a" Core038.intMax).fields))]
@[simp] def positive : Expr := .node (i .boolean) (.comparison .gt (.node (i .integer) (.field "it" "x")) (lit 0))
theorem RC011 : (execute .current (constrained badPredicate) ⟨[],[]⟩ (argument .context) overflowEnv).status = .invalidContext := by read_case
theorem RC012 : (execute .current (constrained badPredicate) ⟨[],[]⟩ (argument .input) overflowEnv).status = .invalidInput := by read_case
theorem RC013 : (execute .archived (constrained (truth false)) world (argument .context) env).result = .ok (.value (.integer 7)) := by read_case
theorem RC014 : (execute .current (constrained positive) world (argument .state) env).result = .ok (.value (.integer 7)) := by read_case
theorem RC015 : (execute .current (constrained (truth false)) ⟨[],[]⟩ {argument .input with body := .value (.node (i .integer) (.parameter "body-must-not-run"))} env).events = [] := by read_case

theorem RC016 : (execute .current (constrained (truth false)) ⟨[],[]⟩ {argument .input with params := [⟨"p",.input,.entity "E"⟩,⟨"q",.context,.entity "E"⟩]} (env ++ [("q",.entity (eraseFields (row "a" 1).fields))])).arguments.steps.map (·.result) = [.predicate false,.skipped] := by read_case
@[simp] def filtered : Query := .node ⟨"E",[],{}⟩ (.where select "$c" (.node (i .boolean) (.comparison .gt (.node (i .integer) (.field "$c" "x")) (lit 1))))
theorem RC017 : ids (execute .current program ⟨[row "a" 1,row "b" 2],[]⟩ (definition (.project (projection (.query filtered) [item]))) []) = ["b"] := by read_case

theorem RC018 : (execute .current (constrained positive) world (argument .state) env).arguments.steps = [] := by read_case

end Core038.Reads.Checks
