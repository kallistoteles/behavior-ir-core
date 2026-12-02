import Core038.Transitions

/- Independent post-decoding reads over supplied worlds/resolved declarations.
   Native acquisition, complete-snapshot/binding/admission validation, canonical
   projection encoding, diagnostics and original observations remain P1/P2/P6
   obligations. Logical argument steps/events are not native read JSON. -/
namespace Core038.Reads
set_option warningAsError true
set_option autoImplicit false
set_option maxRecDepth 8192
open Core038.Values Core038.Expressions Core038.Transitions Core038.Sequencing

inductive Item where
  | field (name : String) (info : Info)
  | derived (name : String) (target : List UInt8) (formals : List (String × Ty))
      (order : Nat) (body : Expr) (info : Info)
def Item.name : Item → String
  | .field name _ | .derived name _ _ _ _ _ => name
def itemExpr (item : Item) (param : String) : Expr :=
  match item with
  | .field name info => .node info (.field param name)
  | .derived name target formals order body info =>
    .node info (.derived (name,name) target [param] formals order body)
inductive Over where
  | query (query : Query)
  | param (name : String)
structure Projection where
  entity : String
  over : Over
  items : List Item
inductive Body where
  | value (expression : Expr)
  | project (projection : Projection)
structure Definition where
  name : String
  declared : Bool
  params : List Parameter
  body : Body
  info : Info

inductive ArgumentCause where
  | predicateFalse
  | evaluation (error : Expressions.Error)
  deriving DecidableEq
structure ArgumentFailure where
  param : String
  role : Role
  rule : String
  info : Info
  cause : ArgumentCause
  deriving DecidableEq
inductive ArgumentResult where
  | predicate (value : Bool)
  | failed (error : Expressions.Error)
  | skipped
  deriving DecidableEq
structure ArgumentStep where
  param : String
  role : Role
  rule : String
  info : Info
  result : ArgumentResult
  events : List Event
  deriving DecidableEq
structure Arguments where
  failure : Option ArgumentFailure := none
  steps : List ArgumentStep := []
inductive Error where
  | argument (failure : ArgumentFailure)
  | evaluation (error : Expressions.Error)
  | projection (entity id item : String) (error : Expressions.Error)
  | projectionBinding (param : String) (info : Info) (cause : Cause)
  deriving DecidableEq
inductive Product where
  | value (value : RawValue)
  | record (fields : RawFields)
  | table (rows : List RawFields)
  deriving DecidableEq
inductive Status where
  | value | invalidInput | invalidContext | evaluationError
  deriving DecidableEq
structure Outcome where
  result : Except Error Product
  arguments : Arguments
  events : List Event
  world : References.State
def Outcome.status (out : Outcome) : Status :=
  match out.result with
  | .ok _ => .value
  | .error (.argument refusal) => if refusal.role = .context then .invalidContext else .invalidInput
  | .error _ => .evaluationError

def checkArgument (ctx : Expressions.Context) (param : Parameter) (raw : RawValue)
    (out : Arguments) (rule : Rule) : Arguments :=
  if out.failure.isSome then
    {out with steps := out.steps ++ [⟨param.name,param.role,rule.name,rule.info,.skipped,[]⟩]}
  else
    let answer := predicate {ctx with env := [(rule.param,raw)]} rule.body
    match answer.outcome with
    | .ok value =>
      let out := {out with steps := out.steps ++ [⟨param.name,param.role,rule.name,rule.info,.predicate value,answer.events⟩]}
      if value then out else {out with failure := some ⟨param.name,param.role,rule.name,rule.info,.predicateFalse⟩}
    | .error error =>
      {failure := some ⟨param.name,param.role,rule.name,rule.info,.evaluation error⟩,
       steps := out.steps ++ [⟨param.name,param.role,rule.name,rule.info,.failed error,answer.events⟩]}
def checkArguments (profile : Profile) (p : Program) (d : Definition) (ctx : Expressions.Context) : Arguments :=
  if profile = .archived then {} else
  d.params.foldl (fun out param =>
    if param.role = .state then out else
    match param.ty, lookupEnv ctx.env param.name with
    | .entity name, .ok raw => match entity p name with
      | some declaration => (declaration.constraints.mergeSort ruleLe).foldl (checkArgument ctx param raw) out
      | none => out
    | _, _ => out) {}

def projectItems (ctx : Expressions.Context) (param entity id : String) :
    List Item → RawFields → Evaluation Error Event RawFields
  | [], fields => Sequencing.pure fields
  | item :: rest, fields =>
    let answer := evaluate ctx .normal (itemExpr item param)
    let wrapped : Evaluation Error Event RawValue :=
      ⟨answer.outcome.mapError (Error.projection entity id item.name),answer.events⟩
    Sequencing.bind wrapped (fun value => projectItems ctx param entity id rest (setRawField fields item.name value))
def rowIdLe (a b : References.Row) : Bool := compare a.key.id b.key.id != .gt
def projectRows (ctx : Expressions.Context) (projection : Projection) :
    List References.Row → List RawFields → Evaluation Error Event (List RawFields)
  | [], rows => Sequencing.pure rows
  | row :: rest, rows =>
    let answer := projectItems (candidateContext ctx row) "$c" projection.entity row.key.id projection.items (.cons "id" (.text row.key.id) .nil)
    Sequencing.bind answer (fun fields => projectRows ctx projection rest (rows ++ [fields]))
def project (ctx : Expressions.Context) (p : Projection) (info : Info) : Evaluation Error Event Product :=
  match p.over with
  | .query query =>
    let selected := Core038.Relational.members (compileQuery ctx query) (candidates ctx query)
    let wrapped : Evaluation Error Event (List References.Row) := ⟨selected.outcome.mapError Error.evaluation,selected.events⟩
    Sequencing.bind wrapped (fun rows =>
      Sequencing.bind (projectRows ctx p (rows.mergeSort rowIdLe) []) (fun fields => Sequencing.pure (.table fields)))
  | .param name =>
    match field ctx.env name "id" with
    | .ok (.text id) =>
      Sequencing.bind (projectItems ctx name p.entity id p.items (.cons "id" (.text id) .nil)) (fun fields => Sequencing.pure (.record fields))
    | .error cause => ⟨.error (.projectionBinding name info cause),[]⟩
    | _ => ⟨.error (.projectionBinding name info .illTyped),[]⟩
def evaluateBody (ctx : Expressions.Context) (d : Definition) : Evaluation Error Event Product :=
  match d.body with
  | .value expression =>
    let answer := evaluate ctx .normal expression
    ⟨(answer.outcome.map Product.value).mapError Error.evaluation,answer.events⟩
  | .project projection => project ctx projection d.info

def execute (profile : Profile) (p : Program) (world : References.State) (d : Definition) (env : Env) : Outcome :=
  let ctx := context profile p world world env .before
  let arguments := checkArguments profile p d ctx
  match arguments.failure with
  | some refusal => ⟨.error (.argument refusal),arguments,[],world⟩
  | none =>
    let answer := evaluateBody ctx d
    ⟨answer.outcome,arguments,answer.events,world⟩

theorem execute_world (profile : Profile) (p : Program) (world : References.State) (d : Definition) (env : Env) :
    (execute profile p world d env).world = world := by
  dsimp only [execute]
  split <;> rfl

theorem archived_arguments (p : Program) (d : Definition) (ctx : Expressions.Context) :
    checkArguments .archived p d ctx = ({} : Arguments) := by simp [checkArguments]

theorem execute_argument_failure (profile : Profile) (p : Program) (world : References.State)
    (d : Definition) (env : Env) (refusal : ArgumentFailure)
    (h : (checkArguments profile p d (context profile p world world env .before)).failure = some refusal) :
    (execute profile p world d env).result = .error (.argument refusal) ∧
    (execute profile p world d env).events = [] := by
  simp [execute,h]

theorem execute_body (profile : Profile) (p : Program) (world : References.State)
    (d : Definition) (env : Env)
    (h : (checkArguments profile p d (context profile p world world env .before)).failure = none) :
    (execute profile p world d env).result = (evaluateBody (context profile p world world env .before) d).outcome ∧
    (execute profile p world d env).events = (evaluateBody (context profile p world world env .before) d).events := by
  simp [execute,h]

theorem stopped_argument (ctx : Expressions.Context) (param : Parameter) (raw : RawValue)
    (out : Arguments) (rule : Rule) (h : out.failure.isSome = true) :
    checkArgument ctx param raw out rule =
      {out with steps := out.steps ++ [⟨param.name,param.role,rule.name,rule.info,.skipped,[]⟩]} := by
  simp [checkArgument,h]

set_option linter.unusedSimpArgs false in
macro "read_case" : tactic => `(tactic|
  (simp [execute,Outcome.status,checkArguments,checkArgument,evaluateBody,project,projectRows,
    projectItems,itemExpr,Item.name,rowIdLe,context,entity,referenceSchema,ruleLe,chain,hashCompare,
    stringCompare_cases,setRawField,predicate,evaluate,compileQuery,candidates,candidateContext,state,
    Core038.Relational.members,Core038.Relational.accepts,List.attach,
    Core038.Values.eraseFields,Core038.Values.erase,Core038.Values.erasePrimitive,
    field,lookupEnv,lookupRawField,argumentEnv,capture,Expressions.finish,resultValue,
    boolean,compareValues,compareNumbers,Rat.lt_iff,causeChecked,Sequencing.pure,Sequencing.bind,
    List.foldl,List.find?,List.filter,List.filterMap,List.map,List.mergeSort,
    Except.bind,Except.map,Except.mapError,Option.bind,Option.map,Pure.pure,Bind.bind,
    Expr.info,Query.info] <;> decide))

end Core038.Reads
