import Core038.Expressions

/- Independent decoded action semantics. Every predicate/effect calls the
   concrete expression evaluator. Input decoding, declaration/binding validity,
   fact-provider faults, exact diagnostics/native observations and command
   encoding/hashes remain separate relations. Stored fields are native scalar
   forms; entity parameters are complete supplied records. This is no native
   execution/admission or whole-Core proof. -/
namespace Core038.Transitions
set_option warningAsError true
set_option autoImplicit false
set_option maxRecDepth 8192
open Core038.Values Core038.Expressions Core038.Sequencing

inductive Role where
  | state | input | context | read
  deriving DecidableEq
inductive Profile where
  | current | archived
  deriving DecidableEq
inductive Stage where
  | constraint | invariantPre | precondition | effect | create | remove
  | commandGuard | commandPayload | postcondition | invariantPost
  | constraintPost | invariantGlobal | reference
  deriving DecidableEq
inductive Status where
  | allow | deny | invalidInput | invalidContext | invalidState | invalidBinding
  | lifecycleConflict | alreadyUsed | error
  deriving DecidableEq

structure Parameter where
  name : String
  role : Role
  ty : Ty
structure Rule where
  name : String
  param : String
  body : Expr
  info : Info
  reference : Option String := none
structure Entity where
  name : String
  fields : List (String × Ty)
  references : List References.ReferenceDecl
  constraints : List Rule
  invariants : List Rule
structure Global where
  rule : Rule
  signature : List (String × Option (List String))
structure Program where
  entities : List Entity
  globals : List Global
structure Effect where
  param : String
  field : String
  value : Expr
  info : Info
structure Creation where
  entity : String
  id : Expr
  fields : List (String × Expr)
  info : Info
structure Removal where
  param : String
  info : Info
structure Emission where
  declaration : List UInt8
  guard : Expr
  fields : List (String × Ty × Expr)
  info : Info
structure Action where
  params : List Parameter
  preconditions : List Expr
  effects : List Effect
  creates : List Creation
  removes : List Removal
  emissions : List Emission
  postconditions : List Expr

structure Intent where
  declaration : List UInt8
  fields : List (String × RawValue)
  deriving DecidableEq
inductive Issue where
  | evaluation (error : Expressions.Error)
  | malformed (info : Info)
  | rejected (stage : Stage) (name : String) (info : Info)
  | lifecycle (status : Status) (key : References.Identity) (info : Info)
  | reference (error : References.Error) (info : Info)
  | dangling (key : References.Identity) (edges : List References.Edge) (info : Info)
  deriving DecidableEq
inductive StepResult where
  | predicate (value : Bool)
  | value (value : RawValue)
  | identity (key : References.Identity)
  | skipped
  | failed (issue : Issue)
  deriving DecidableEq
structure Step where
  stage : Stage
  info : Info
  name : String := ""
  subject : Option References.Identity := none
  result : StepResult
  events : List Event := []
  deriving DecidableEq
structure Progress where
  status : Status := .allow
  reasons : List Issue := []
  trace : List Step := []
structure Write where
  param : String
  key : References.Identity
  field : String
  ty : Ty
  value : Value
  raw : RawValue
structure Outcome where
  status : Status
  reasons : List Issue
  trace : List Step
  state : References.State
  changes : List Write
  commands : List Intent

def entity (p : Program) (name : String) : Option Entity := p.entities.find? (·.name == name)
def referenceSchema (p : Program) : References.Schema := fun name => (entity p name).map (·.references)
def fieldType (p : Program) (name field : String) : Option Ty :=
  (entity p name).bind (fun item => (item.fields.find? (·.1 == field)).map Prod.snd)
def parameter (a : Action) (name : String) : Option Parameter := a.params.find? (·.name == name)
def parameterEntity (a : Action) (name : String) : Option String :=
  (parameter a name).bind (fun p => match p.ty with | .entity e => some e | _ => none)
def rawId (env : Env) (param : String) : Option String :=
  match field env param "id" with | .ok (.text id) => some id | _ => none
def binding (a : Action) (env : Env) (name : String) : Option References.Identity := do
  let e ← parameterEntity a name
  let id ← rawId env name
  some ⟨e,id⟩
def boundStates (a : Action) (env : Env) : List (String × References.Identity) :=
  a.params.filterMap (fun p => if p.role = .state then (binding a env p.name).map (p.name,·) else none)
def aliased : List (String × References.Identity) → Bool
  | [] => false
  | (_,key) :: rest => rest.any (fun pair => pair.2 == key) || aliased rest
def context (profile : Profile) (p : Program) (before after : References.State) (env : Env) (phase : Phase) : Expressions.Context :=
  ⟨before,after,referenceSchema p,env,phase,profile == .current⟩

-- Type-directed interpretation of already decoded scalar payloads. This does
-- not parse JSON, establish declaration validity or certify native carriers.
def scalar (ty : Ty) (raw : RawValue) : Option Value :=
  match ty, raw with
  | .boolean, .boolean b => some (.primitive (.boolean b))
  | .integer, .integer n => some (.primitive (.integer n))
  | .decimal, .decimal q => some (.primitive (.decimal q))
  | .text, .text s => some (.primitive (.text s))
  | .identifier e, .text id => some (.identifier e id)
  | .enumeration d, .text member => some (.enumeration d member)
  | .nominal d, .boolean b => if d.underlying = .boolean then some (.nominal d (.boolean b)) else none
  | .nominal d, .integer n => if d.underlying = .integer then some (.nominal d (.integer n)) else none
  | .nominal d, .decimal q => if d.underlying = .decimal then some (.nominal d (.decimal q)) else none
  | .nominal d, .text s => if d.underlying = .text then some (.nominal d (.text s)) else none
  | .option inner, .absent => some (.absent inner)
  | .option inner, value => (scalar inner value).map Value.present
  | .exact unit, .exact q => some (.exact unit q)
  | _, _ => none

def stored (ty : Ty) (raw : RawValue) : Except NumericError RawValue :=
  match raw with
  | .exact q =>
    let result := match fixedScale ty with
      | some scale => Core038.Relational.losslessFixed scale q
      | none => Core038.Relational.checkedDecimal q
    result.map RawValue.decimal
  | _ => .ok raw

def setField : Fields → String → Value → Fields
  | .nil, name, value => .cons name value .nil
  | .cons name value rest, wanted, next =>
    if name = wanted then .cons name next rest else .cons name value (setField rest wanted next)
def setRawField : RawFields → String → RawValue → RawFields
  | .nil, name, value => .cons name value .nil
  | .cons name value rest, wanted, next =>
    if name = wanted then .cons name next rest else .cons name value (setRawField rest wanted next)
def setEnv (env : Env) (name : String) (value : RawValue) : Env :=
  (name,value) :: env.filter (fun pair => pair.1 != name)
def applyEnv (env : Env) (writes : List Write) : Env :=
  writes.foldl (fun env write => match lookupEnv env write.param with
    | .ok (.entity fields) => setEnv env write.param (.entity (setRawField fields write.field write.raw))
    | _ => env) env
def chain (first second : Ordering) : Ordering := if first = .eq then second else first
def hashCompare : List UInt8 → List UInt8 → Ordering
  | [], [] => .eq
  | [], _ :: _ => .lt
  | _ :: _, [] => .gt
  | a :: xs, b :: ys => chain (compare a b) (hashCompare xs ys)
-- Expose the standard comparison laws instead of recursively expanding the
-- byte-array implementation during closed proof normalization.
theorem stringCompare_cases (a b : String) :
    compare a b = (if a < b then Ordering.lt else if a = b then .eq else .gt) := by
  simp only [← (Std.compare_eq_lt (a := a) (b := b)),
    ← (Std.compare_eq_eq_iff_eq (a := a) (b := b))]
  cases compare a b <;> rfl

def rowLe (a b : References.Row) : Bool :=
  chain (compare a.key.entity b.key.entity) (compare a.key.id b.key.id) != .gt

def proposed (before : References.State) (writes : List Write) (created : List References.Row)
    (removed : List References.Identity) : References.State :=
  let retained := before.rows.filter (fun row => !removed.contains row.key)
  let updated := retained.map (fun row => writes.foldl (fun row write =>
    if row.key = write.key then {row with fields := setField row.fields write.field write.value} else row) row)
  ⟨(updated ++ created).mergeSort rowLe, before.used ++ created.map (·.key)⟩

def addStep (out : Progress) (step : Step) : Progress := {out with trace := out.trace ++ [step]}
def failed (out : Progress) (status : Status) (issue : Issue) : Progress :=
  {out with status := status, reasons := out.reasons ++ [issue]}
def malformed (info : Info) (phase : Phase) : Expressions.Error := ⟨.illTyped,info,phase⟩
def predicate (ctx : Expressions.Context) (body : Expr) : Evaluation Expressions.Error Event Bool :=
  let answer := evaluate ctx .normal body
  ⟨answer.outcome.bind (fun v => (boolean v).mapError (fun cause => ⟨cause,body.info,ctx.phase⟩)),answer.events⟩
def checkPredicate (out : Progress) (ctx : Expressions.Context) (stage : Stage) (name : String) (info : Info)
    (subject : Option References.Identity) (falseStatus : Status) (body : Expr) : Progress :=
  if out.status != .allow then addStep out ⟨stage,info,name,subject,.skipped,[]⟩
  else
    let answer := predicate ctx body
    match answer.outcome with
    | .ok b =>
      let out := addStep out ⟨stage,info,name,subject,.predicate b,answer.events⟩
      if b then out else failed out falseStatus (.rejected stage name info)
    | .error error =>
      let issue := Issue.evaluation error
      failed (addStep out ⟨stage,info,name,subject,.failed issue,answer.events⟩) .error issue
def conditions (out : Progress) (ctx : Expressions.Context) (stage : Stage) (bodies : List Expr) : Progress :=
  bodies.foldl (fun out body => checkPredicate out ctx stage "" body.info none .deny body) out
def ruleLe (a b : Rule) : Bool :=
  chain (compare a.name b.name) (hashCompare a.info.hash b.info.hash) != .gt
def constraintLe (a b : Rule) : Bool :=
  chain (compare a.reference.isSome b.reference.isSome)
    (chain (compare (a.reference.getD a.name) (b.reference.getD b.name)) (hashCompare a.info.hash b.info.hash)) != .gt

def checkRule (out : Progress) (ctx : Expressions.Context) (stage : Stage) (role : Role)
    (subject : Option References.Identity) (raw : RawValue) (rule : Rule) : Progress :=
  let status := if stage = .constraint then
      match role with | .input => .invalidInput | .context => .invalidContext | _ => .invalidState
    else if stage = .invariantPre then .invalidState else .deny
  checkPredicate out {ctx with env := [(rule.param,raw)]} stage rule.name rule.info subject status rule.body
def rules (out : Progress) (ctx : Expressions.Context) (stage : Stage) (role : Role)
    (subject : Option References.Identity) (raw : RawValue) (checks : List Rule) : Progress :=
  checks.foldl (fun out rule => checkRule out ctx stage role subject raw rule) out
def incoming (p : Program) (a : Action) (ctx : Expressions.Context) (out : Progress) : Progress :=
  a.params.foldl (fun out param => match param.ty, lookupEnv ctx.env param.name with
    | .entity name, .ok raw => match entity p name with
      | some d => rules out ctx .constraint param.role (binding a ctx.env param.name) raw
          ((d.constraints.mergeSort ruleLe).filter (fun rule => param.role != .state || rule.reference.isNone))
      | none => out
    | _, _ => out) out
def stateInvariants (p : Program) (a : Action) (ctx : Expressions.Context) (out : Progress) : Progress :=
  a.params.foldl (fun out param =>
    if param.role != .state then out else match param.ty, lookupEnv ctx.env param.name with
    | .entity name, .ok raw => match entity p name with
      | some d => rules out ctx .invariantPre .state (binding a ctx.env param.name) raw (d.invariants.mergeSort ruleLe)
      | none => out
    | _, _ => out) out

def evalStored (ctx : Expressions.Context) (ty : Ty) (expr : Expr) : Evaluation Expressions.Error Event RawValue :=
  let answer := evaluate ctx .normal expr
  ⟨answer.outcome.bind (fun raw => (stored ty raw).mapError (fun error => ⟨.numeric error,expr.info,ctx.phase⟩)),answer.events⟩
def evaluateWrites (p : Program) (a : Action) (ctx : Expressions.Context) : List Effect → Progress → List Write → Progress × List Write
  | [], out, writes => (out,writes)
  | effect :: rest, out, writes =>
    let target := (parameterEntity a effect.param).bind (fun e => fieldType p e effect.field)
    let ty := target.getD effect.value.info.ty
    let answer := evalStored ctx ty effect.value
    match answer.outcome, binding a ctx.env effect.param with
    | .ok raw, some key => match scalar ty raw with
      | some value =>
        let out := addStep out ⟨.effect,effect.info,"",some key,.value raw,answer.events⟩
        evaluateWrites p a ctx rest out (writes ++ [⟨effect.param,key,effect.field,ty,value,raw⟩])
      | none =>
        let issue := Issue.malformed effect.info
        (failed (addStep out ⟨.effect,effect.info,"",some key,.failed issue,answer.events⟩) .error issue,writes)
    | .error error, _ =>
      let issue := Issue.evaluation error
      (failed (addStep out ⟨.effect,effect.info,"",none,.failed issue,answer.events⟩) .error issue,writes)
    | _, _ => (failed out .error (.malformed effect.info),writes)

def createFields (p : Program) (ctx : Expressions.Context) (name : String) :
    List (String × Expr) → Fields → List Event → Except (Issue × List Event) (Fields × List Event)
  | [], fields, events => .ok (fields,events)
  | (field,expr) :: rest, fields, events =>
    let ty := (fieldType p name field).getD expr.info.ty
    let answer := evalStored ctx ty expr
    let events := events ++ answer.events
    match answer.outcome with
    | .error error => .error (.evaluation error,events)
    | .ok raw => match scalar ty raw with
      | none => .error (.malformed expr.info,events)
      | some value => createFields p ctx name rest (setField fields field value) events
def evaluateCreations (p : Program) (ctx : Expressions.Context) : List Creation → Progress → List References.Row → Progress × List References.Row
  | [], out, rows => (out,rows)
  | creation :: rest, out, rows =>
    let id := evaluate ctx .normal creation.id
    let answer : Except (Issue × List Event) (References.Row × List Event) := match id.outcome with
      | .error error => Except.error (Issue.evaluation error,id.events)
      | .ok (.text key) =>
        match entity p creation.entity with
        | none => .error (.malformed creation.info,id.events)
        | some _ => (createFields p ctx creation.entity creation.fields
            (.cons "id" (.identifier creation.entity key) .nil) id.events).map (fun (fields,events) => ((⟨⟨creation.entity,key⟩,fields⟩ : References.Row),events))
      | _ => .error (.malformed creation.info,id.events)
    match answer with
    | .error (issue,events) =>
      (failed (addStep out ⟨.create,creation.info,"",none,.failed issue,events⟩) .error issue,rows)
    | .ok (row,events) => evaluateCreations p ctx rest
        (addStep out ⟨.create,creation.info,"",some row.key,.identity row.key,events⟩) (rows ++ [row])
def evaluateRemovals (a : Action) (ctx : Expressions.Context) : List Removal → Progress → List (References.Identity × Info) → Progress × List (References.Identity × Info)
  | [], out, removed => (out,removed)
  | removal :: rest, out, removed => match binding a ctx.env removal.param with
    | some key => evaluateRemovals a ctx rest
        (addStep out ⟨.remove,removal.info,"",some key,.identity key,[]⟩) (removed ++ [(key,removal.info)])
    | none => (failed out .error (.malformed removal.info),removed)
def conflicts (created : List References.Row) (removed : List (References.Identity × Info))
    (specs : List Creation) : Option (References.Identity × Info) :=
  let initial := removed.map Prod.fst
  let rec scan (seen : List References.Identity) : List References.Row → List Creation → Option (References.Identity × Info)
    | row :: rest, spec :: specs => if seen.contains row.key then some (row.key,spec.info)
        else scan (row.key :: seen) rest specs
    | _, _ => none
  scan initial created specs
def reused (a : Action) (ctx : Expressions.Context) (created : List References.Row) (specs : List Creation) : Option (References.Identity × Info) :=
  let rec scan : List References.Row → List Creation → Option (References.Identity × Info)
    | row :: rest, spec :: specs =>
      if (boundStates a ctx.env).any (fun b => b.2 == row.key) || References.wasUsed ctx.before row.key then some (row.key,spec.info)
      else scan rest specs
    | _, _ => none
  scan created specs

def payload (ctx : Expressions.Context) : List (String × Ty × Expr) → Progress → List (String × RawValue) → Progress × List (String × RawValue)
  | [], out, fields => (out,fields)
  | (name,ty,expr) :: rest, out, fields =>
    let answer := evalStored ctx ty expr
    match answer.outcome with
    | .error error =>
      let issue := Issue.evaluation error
      (failed (addStep out ⟨.commandPayload,expr.info,name,none,.failed issue,answer.events⟩) .error issue,fields)
    | .ok value => payload ctx rest (addStep out ⟨.commandPayload,expr.info,name,none,.value value,answer.events⟩) (fields ++ [(name,value)])
def emissions (ctx : Expressions.Context) : List Emission → Progress → List Intent → Progress × List Intent
  | [], out, intents => (out,intents)
  | emission :: rest, out, intents =>
    let answer := predicate ctx emission.guard
    match answer.outcome with
    | .error error =>
      let issue := Issue.evaluation error
      (failed (addStep out ⟨.commandGuard,emission.info,"",none,.failed issue,answer.events⟩) .error issue,intents)
    | .ok guard =>
      let out := addStep out ⟨.commandGuard,emission.info,"",none,.predicate guard,answer.events⟩
      if !guard then emissions ctx rest out intents else
        let (out,fields) := payload ctx emission.fields out []
        if out.status != .allow then (out,intents) else emissions ctx rest out (intents ++ [⟨emission.declaration,fields⟩])

def currentRows (p : Program) (ctx : Expressions.Context) (out : Progress) : Progress :=
  ctx.after.rows.foldl (fun out row => match entity p row.key.entity with
    | none => failed out .error (.malformed ⟨.entity row.key.entity,[],{},""⟩)
    | some d =>
      let raw := RawValue.entity (eraseFields row.fields)
      let out := rules out ctx .invariantPost .state (some row.key) raw (d.invariants.mergeSort ruleLe)
      rules out ctx .constraintPost .state (some row.key) raw (d.constraints.mergeSort constraintLe)) out
def archivedRows (p : Program) (a : Action) (ctx : Expressions.Context) (out : Progress)
    (created : List References.Row) (removed : List References.Identity) : Progress :=
  let bound := a.params.filterMap (fun param =>
    if param.role != .state then none else do
      let key ← binding a ctx.env param.name
      if removed.contains key then none else do
        let value ← (lookupEnv ctx.env param.name).toOption
        let declaration ← entity p key.entity
        some (param.name,key,value,declaration))
  let out := bound.foldl (fun out (_,key,value,d) => rules out ctx .invariantPost .state (some key) value (d.invariants.mergeSort ruleLe)) out
  let out := created.foldl (fun out row => match entity p row.key.entity with
    | some d => rules out ctx .invariantPost .state (some row.key) (.entity (eraseFields row.fields)) (d.invariants.mergeSort ruleLe)
    | none => out) out
  let out := bound.foldl (fun out (param,key,value,d) =>
    let checks := (d.constraints.mergeSort ruleLe).filter (fun rule => match rule.reference with
      | none => true | some field => a.effects.any (fun effect => effect.param == param && effect.field == field))
    rules out ctx .constraintPost .state (some key) value checks) out
  created.foldl (fun out row => match entity p row.key.entity with
    | some d => rules out ctx .constraintPost .state (some row.key) (.entity (eraseFields row.fields)) (d.constraints.mergeSort ruleLe)
    | none => out) out
def affects (a : Action) (signature : List (String × Option (List String))) : Bool :=
  signature.any (fun (name,fields) =>
    a.effects.any (fun e => parameterEntity a e.param == some name &&
      match fields with | none => true | some fs => fs.contains e.field) ||
    a.creates.any (·.entity == name) ||
    a.removes.any (fun r => parameterEntity a r.param == some name))
def globalRules (profile : Profile) (p : Program) (a : Action) (ctx : Expressions.Context) (out : Progress) : Progress :=
  (p.globals.mergeSort (fun a b => ruleLe a.rule b.rule)).foldl (fun out global =>
    if profile = .archived && !affects a global.signature then out else
      checkPredicate out ctx .invariantGlobal global.rule.name global.rule.info none .deny global.rule.body) out
def removedReferences (p : Program) (ctx : Expressions.Context) : List (References.Identity × Info) → Progress → Progress
  | [], out => out
  | (key,info) :: rest, out =>
    if !p.entities.any (fun d => d.references.any (·.targetEntity == key.entity)) then removedReferences p ctx rest out
    else match References.incoming (referenceSchema p) ctx.after key with
      | .error error => failed out .error (.reference error info)
      | .ok [] => removedReferences p ctx rest out
      | .ok edges => failed out .deny (.dangling key edges info)

def finish (before after : References.State) (out : Progress) (writes : List Write) (intents : List Intent) : Outcome :=
  if out.status = .allow then ⟨out.status,out.reasons,out.trace,after,writes,intents⟩
  else ⟨out.status,out.reasons,out.trace,before,[],[]⟩
-- Internal proposal products may contain a rejected child. Only execute's
-- final projection publishes a semantic outcome.
structure Prepared where
  progress : Progress
  state : References.State
  changes : List Write
  commands : List Intent

def prepare (profile : Profile) (p : Program) (before : References.State) (a : Action) (env : Env) : Prepared := Id.run do
  if aliased (boundStates a env) then return ⟨⟨.invalidBinding,[],[]⟩,before,[],[]⟩
  let ctx := context profile p before before env .before
  let out := incoming p a ctx {}
  if out.status != .allow then return ⟨out,before,[],[]⟩
  let out := stateInvariants p a ctx out
  if out.status != .allow then return ⟨out,before,[],[]⟩
  let out := conditions out ctx .precondition a.preconditions
  if out.status != .allow then return ⟨out,before,[],[]⟩
  let (out,writes) := evaluateWrites p a ctx a.effects out []
  if out.status != .allow then return ⟨out,before,[],[]⟩
  let (out,created) := evaluateCreations p ctx a.creates out []
  if out.status != .allow then return ⟨out,before,[],[]⟩
  let (out,removed) := evaluateRemovals a ctx a.removes out []
  if out.status != .allow then return ⟨out,before,[],[]⟩
  if let some (key,info) := conflicts created removed a.creates then
    return ⟨failed out .lifecycleConflict (.lifecycle .lifecycleConflict key info),before,[],[]⟩
  if let some (key,info) := reused a ctx created a.creates then
    return ⟨failed out .alreadyUsed (.lifecycle .alreadyUsed key info),before,[],[]⟩
  let (out,intents) := emissions ctx a.emissions out []
  if out.status != .allow then return ⟨out,before,[],[]⟩
  let after := proposed before writes created (removed.map Prod.fst)
  let afterEnv := created.foldl (fun env row => setEnv env (row.key.entity ++ "#" ++ row.key.id) (.entity (eraseFields row.fields))) (applyEnv env writes)
  let ctx := context profile p before after afterEnv .after
  let out := conditions out ctx .postcondition a.postconditions
  let out := if profile = .current then currentRows p ctx out else archivedRows p a ctx out created (removed.map Prod.fst)
  let out := globalRules profile p a ctx out
  if out.status != .allow then return ⟨out,after,[],[]⟩
  let out := removedReferences p ctx removed out
  return ⟨out,after,writes,intents⟩

def execute (profile : Profile) (p : Program) (before : References.State) (a : Action) (env : Env) : Outcome :=
  let next := prepare profile p before a env
  finish before next.state next.progress next.changes next.commands

-- These laws quantify over complete arbitrary mathematical products. No
-- successful test result or implementation-equivalence premise is assumed.
theorem finish_status (before after : References.State) (out : Progress)
    (writes : List Write) (intents : List Intent) :
    (finish before after out writes intents).status = out.status := by
  unfold finish
  split <;> rfl

theorem finish_rejected (before after : References.State) (out : Progress)
    (writes : List Write) (intents : List Intent) (h : out.status ≠ .allow) :
    (finish before after out writes intents).state = before ∧
    (finish before after out writes intents).changes = [] ∧
    (finish before after out writes intents).commands = [] := by
  simp [finish,h]

theorem finish_allowed (before after : References.State) (out : Progress)
    (writes : List Write) (intents : List Intent) (h : out.status = .allow) :
    (finish before after out writes intents).state = after ∧
    (finish before after out writes intents).changes = writes ∧
    (finish before after out writes intents).commands = intents := by
  simp [finish,h]

theorem finish_evidence (before after : References.State) (out : Progress)
    (writes : List Write) (intents : List Intent) :
    (finish before after out writes intents).reasons = out.reasons ∧
    (finish before after out writes intents).trace = out.trace := by
  unfold finish
  split <;> exact ⟨rfl,rfl⟩

theorem execute_rejected (profile : Profile) (p : Program) (before : References.State)
    (a : Action) (env : Env) (h : (execute profile p before a env).status ≠ .allow) :
    (execute profile p before a env).state = before ∧
    (execute profile p before a env).changes = [] ∧
    (execute profile p before a env).commands = [] := by
  unfold execute at *
  apply finish_rejected
  simpa only [finish_status] using h

theorem proposed_used (before : References.State) (writes : List Write)
    (created : List References.Row) (removed : List References.Identity) :
    (proposed before writes created removed).used = before.used ++ created.map (·.key) := rfl

theorem stopped_predicate (out : Progress) (ctx : Expressions.Context) (stage : Stage)
    (name : String) (info : Info) (subject : Option References.Identity)
    (falseStatus : Status) (body : Expr) (h : out.status ≠ .allow) :
    checkPredicate out ctx stage name info subject falseStatus body =
      addStep out ⟨stage,info,name,subject,.skipped,[]⟩ := by
  simp [checkPredicate,h]

-- The test normalizer unfolds only mathematical definitions; it does not use
-- native_decide, a native evaluator, or an external success oracle.
set_option linter.unusedSimpArgs false in
macro "transition_case" : tactic => `(tactic|
  (simp [execute,prepare,finish,incoming,stateInvariants,conditions,checkPredicate,predicate,
    evaluateWrites,evaluateCreations,createFields,evaluateRemovals,conflicts,reused,
    emissions,payload,currentRows,archivedRows,globalRules,removedReferences,rules,checkRule,
    context,entity,referenceSchema,parameter,parameterEntity,fieldType,binding,rawId,boundStates,aliased,evalStored,
    List.filterMap,List.foldl,List.map,List.filter,List.any,List.find?,List.mergeSort,
    Core038.Values.eraseFields,Core038.Values.erase,Core038.Values.erasePrimitive,Option.bind,Option.map,Id.run,Pure.pure,
    proposed,rowLe,chain,hashCompare,stringCompare_cases,applyEnv,setEnv,setField,setRawField,scalar,stored,addStep,failed,
    Expressions.evaluate,Expressions.capture,Expressions.finish,Expressions.field,
    Expressions.lookupEnv,Expressions.lookupRawField,Expressions.boolean,Expressions.causeChecked,
    Expressions.compareValues,Expressions.compareNumbers,Sequencing.pure,Sequencing.bind,
    Expr.info,Except.bind,Except.map,Bind.bind,Except.mapError,conflicts.scan,reused.scan,Core038.IntValid,Core038.intMin,Core038.intMax,
    References.wasUsed,affects,ruleLe,constraintLe] <;> decide))

end Core038.Transitions
