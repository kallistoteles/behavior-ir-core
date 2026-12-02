import Core038.Transitions

/- Independent decoded migration candidate. Versioned digests, normalized declarations,
   constants and complete rows are supplied mathematical data. Native JSON admission,
   hash construction, exact diagnostics/report encoding, library refinements and
   actual-source correspondence remain separate obligations. Logical publication here
   is not Store acceptance, history authority or physical durability. -/
namespace Core038.Migrations
set_option warningAsError true
set_option autoImplicit false
set_option maxRecDepth 8192
open Core038.Values Core038.Expressions Core038.Transitions

structure Versioned where
  schema : List UInt8
  behavior : List UInt8
  program : Program
inductive FieldSource where
  | copy (field : String)
  | expr (body : Expr)
structure Transform where
  fields : List (String × FieldSource)
  drops : List String
  info : Option Info
structure Migration where
  sourceSchema : List UInt8
  targetSchema : List UInt8
  sourceBehavior : List UInt8
  targetBehavior : List UInt8
  constants : Env
  requirements : List Rule
  transforms : List (String × Transform)
  retired : List String
  digest : List UInt8
  summary : List UInt8
inductive Code where
  | schemaMismatch | behaviorMismatch | sourceInvalid | retiredNotEmpty
  | requirementFailed | transformError | invalidResult
  deriving DecidableEq
structure Refusal where
  code : Code
  rule : Option String := none
  entities : List References.Identity := []
  count : Nat := 0
  cause : Option Expressions.Error := none
  info : Option Info := none
  field : Option String := none
structure MigratedEntity where
  row : References.Row
  migrated : Bool
structure Product where
  entities : List MigratedEntity
  requirements : List (String × Bool)
  counts : List (String × Nat)
  digest : List UInt8
  summary : List UInt8
structure Outcome where
  result : Except Refusal Product
  world : References.State
structure Failure where
  name : String
  subject : Option References.Identity
  cause : Option Expressions.Error
  info : Info
structure Violation where
  name : String
  keys : List References.Identity
  cause : Option Expressions.Error
  info : Option Info

def refuse (code : Code) : Refusal := {code := code}
def bounded (code : Code) (rule : Option String) (keys : List References.Identity)
    (cause : Option Expressions.Error := none) (info : Option Info := none) : Refusal :=
  ⟨code,rule,keys.take 10,keys.length,cause,info,none⟩
def validPrimitive : PrimitiveValue → Bool
  | .integer n => decide (Core038.IntValid n)
  | .decimal q => (Core038.Relational.checkedDecimal q).isOk
  | _ => true
def validScalar : Ty → Value → Bool
  | .boolean, .primitive (.boolean _) => true
  | .integer, .primitive (.integer n) => decide (Core038.IntValid n)
  | .decimal, .primitive (.decimal q) => (Core038.Relational.checkedDecimal q).isOk
  | .text, .primitive (.text _) => true
  | .identifier e, .identifier actual _ => e == actual
  | .enumeration d, .enumeration actual member => d == actual && d.members.contains member
  | .nominal d, .nominal actual value => d == actual && primitiveKind value == d.underlying &&
      validPrimitive value && (match d.scale,value with
        | some scale,.decimal q => (Core038.Relational.losslessFixed scale q).isOk
        | _,_ => true)
  | .option inner, .absent actual => wellFormed (.option inner) && inner == actual
  | .option inner, .present value => wellFormed (.option inner) && validScalar inner value
  | .exact unit, .exact actual q => unit == actual && decide (Core038.ExactValid q)
  | _,_ => false
def validRow (p : Program) (row : References.Row) : Bool :=
  match entity p row.key.entity with
  | none => false
  | some d =>
    let names := fieldNames row.fields
    decide names.Nodup && names.length == d.fields.length &&
      d.fields.all (fun (name,ty) => match References.lookupField name row.fields with
        | some value => validScalar ty value | none => false) &&
      (match References.lookupField "id" row.fields with
        | some (.identifier e id) => e == row.key.entity && id == row.key.id
        | _ => false)
def decodeSource (p : Program) : List References.Row → List References.Row → Except Refusal (List References.Row)
  | [], seen => .ok (seen.mergeSort rowLe)
  | row :: rest, seen =>
    if !validRow p row then .error (refuse .sourceInvalid)
    else if seen.any (fun old => old.key == row.key) then .error (refuse .sourceInvalid)
    else decodeSource p rest (seen ++ [row])
def ruleFailures (ctx : Expressions.Context) (subject : Option References.Identity)
    (raw : RawValue) (rules : List Rule) : List Failure :=
  rules.filterMap (fun rule =>
    match (predicate {ctx with env := [(rule.param,raw)]} rule.body).outcome with
    | .ok true => none
    | .ok false => some ⟨rule.name,subject,none,rule.info⟩
    | .error error => some ⟨rule.name,subject,some error,rule.info⟩)
def rowFailures (p : Program) (world : References.State) :
    List References.Row → Except References.Identity (List Failure)
  | [] => .ok []
  | row :: rest =>
    if !validRow p row then .error row.key else do
      let later ← rowFailures p world rest
      let d := (entity p row.key.entity).getD ⟨row.key.entity,[],[],[],[]⟩
      let checks := d.constraints.mergeSort ruleLe ++ d.invariants.mergeSort ruleLe
      .ok (ruleFailures (context .current p world world [] .before) (some row.key)
        (.entity (eraseFields row.fields)) checks ++ later)
def failureLe (a b : Failure) : Bool := compare a.name b.name != .gt
def globalFailures (p : Program) (world : References.State) : List Failure :=
  (p.globals.mergeSort (fun a b => ruleLe a.rule b.rule)).filterMap (fun global =>
    match (predicate (context .current p world world [] .before) global.rule.body).outcome with
    | .ok true => none
    | .ok false => some ⟨global.rule.name,none,none,global.rule.info⟩
    | .error error => some ⟨global.rule.name,none,some error,global.rule.info⟩)
def firstViolation (p : Program) (world : References.State) : Option Violation :=
  match rowFailures p world world.rows with
  | .error key => some ⟨"the schema",[key],none,none⟩
  | .ok failures =>
    match (failures.mergeSort failureLe).head? with
    | some first => some ⟨first.name,(failures.filter (·.name == first.name)).filterMap (·.subject),first.cause,some first.info⟩
    | none => (globalFailures p world).head?.map (fun first => ⟨first.name,[],first.cause,some first.info⟩)
def violation (code : Code) (v : Violation) : Refusal :=
  bounded code (some v.name) v.keys v.cause v.info
def matching (ctx : Expressions.Context) (param : String) (body : Expr) (wanted : Bool) :
    List References.Row → Except Expressions.Error (List References.Identity)
  | [] => .ok []
  | row :: rest => do
    let holds ← (predicate {(candidateContext ctx row) with env := (param,.entity (eraseFields row.fields)) :: ctx.env} body).outcome
    let later ← matching ctx param body wanted rest
    .ok (if holds == wanted then row.key :: later else later)
def requirementViolators (ctx : Expressions.Context) (body : Expr) : List References.Identity :=
  let shape : Option (Query × String × Expr × Bool) := match body with
    | .node _ (.fold .all query param body) => some (query,param,body,false)
    | .node _ (.negate (.node _ (.fold .any query param body))) => some (query,param,body,true)
    | _ => none
  match shape with
  | none => []
  | some (query,param,body,wanted) =>
    let members := Core038.Relational.members (compileQuery ctx query) (candidates ctx query)
    let result := members.outcome.bind (matching ctx param body wanted)
    (result.toOption.getD []).mergeSort (fun a b =>
      chain (compare a.entity b.entity) (compare a.id b.id) != .gt)
def requirements (ctx : Expressions.Context) : List Rule → Except Refusal (List (String × Bool))
  | [] => .ok []
  | rule :: rest =>
    match (evaluate ctx .normal rule.body).outcome with
    | .ok (.boolean true) => (requirements ctx rest).map ((rule.name,true) :: ·)
    | .ok _ => .error (bounded .requirementFailed (some rule.name) (requirementViolators ctx rule.body) none (some rule.info))
    | .error error => .error (bounded .requirementFailed (some rule.name) [] (some error) (some rule.info))
def transformFields (target : Program) (key : References.Identity) (old : References.Row)
    (ctx : Expressions.Context) : List (String × FieldSource) → Fields → Except Refusal Fields
  | [], fields => .ok fields
  | (name,source) :: rest, fields =>
    let answer : Except Refusal RawValue := match source with
      | .copy origin => match References.lookupField origin old.fields with
        | some value => .ok (erase value)
        | none => .error {refuse .transformError with field := some origin}
      | .expr body => ((evaluate ctx .normal body).outcome.bind (fun raw =>
          (stored ((fieldType target key.entity name).getD body.info.ty) raw).mapError
            (fun cause => ⟨.numeric cause,body.info,ctx.phase⟩))).mapError (fun error =>
          {bounded .transformError none [key] (some error) (some body.info) with field := some name})
    answer.bind (fun raw => match (fieldType target key.entity name).bind (fun ty => scalar ty raw) with
      | none => .error {bounded .transformError none [key] with field := some name}
      | some value => transformFields target key old ctx rest (setField fields name value))
def transformRow (m : Migration) (source target : Versioned) (row : References.Row) : Except Refusal MigratedEntity :=
  match (m.transforms.find? (·.1 == row.key.entity)).map Prod.snd with
  | none => .ok ⟨row,false⟩
  | some transform =>
    let env := setEnv m.constants "old" (.entity (eraseFields row.fields))
    let ctx := context .current source.program ⟨[],[]⟩ ⟨[],[]⟩ env .before
    (transformFields target.program row.key row ctx transform.fields .nil).bind (fun fields =>
      let candidate : References.Row := ⟨row.key,fields⟩
      if validRow target.program candidate then .ok ⟨candidate,true⟩
      else .error (bounded .transformError none [row.key]))
def transformRows (m : Migration) (source target : Versioned) :
    List References.Row → Except Refusal (List MigratedEntity)
  | [] => .ok []
  | row :: rest => do
    let first ← transformRow m source target row
    let later ← transformRows m source target rest
    .ok (first :: later)
def applyMigration (m : Migration) (source target : Versioned) (before : References.State) : Except Refusal Product :=
  if source.schema ≠ m.sourceSchema ∨ target.schema ≠ m.targetSchema then .error (refuse .schemaMismatch)
  else if source.behavior ≠ m.sourceBehavior ∨ target.behavior ≠ m.targetBehavior then .error (refuse .behaviorMismatch)
  else do
    let rows ← decodeSource source.program before.rows []
    let retired := (rows.filter (fun row => m.retired.contains row.key.entity)).map (·.key)
    if !retired.isEmpty then .error (bounded .retiredNotEmpty none retired) else do
      let world : References.State := ⟨rows,rows.map (·.key)⟩
      match firstViolation source.program world with
      | some bad => .error (violation .sourceInvalid bad)
      | none => do
        let held ← requirements (context .current source.program world world m.constants .before) (m.requirements.mergeSort ruleLe)
        let entities ← transformRows m source target rows
        let child : References.State := ⟨entities.map (·.row),(entities.map (·.row)).map (·.key)⟩
        match firstViolation target.program child with
        | some bad => .error (violation .invalidResult bad)
        | none => .ok ⟨entities,held,m.transforms.map (fun (name,_) =>
            (name,(entities.filter (fun entity => entity.migrated && entity.row.key.entity == name)).length)),m.digest,m.summary⟩
def finish (before : References.State) (result : Except Refusal Product) : Outcome :=
  ⟨result,match result with | .error _ => before | .ok product => ⟨product.entities.map (·.row),before.used⟩⟩
def execute (m : Migration) (source target : Versioned) (before : References.State) : Outcome :=
  finish before (applyMigration m source target before)

theorem finish_refused (before : References.State) (error : Refusal) :
    (finish before (.error error)).world = before := rfl
theorem finish_used (before : References.State) (result : Except Refusal Product) :
    (finish before result).world.used = before.used := by cases result <;> rfl
theorem schema_mismatch (m : Migration) (source target : Versioned) (before : References.State)
    (h : source.schema ≠ m.sourceSchema ∨ target.schema ≠ m.targetSchema) :
    applyMigration m source target before = .error (refuse .schemaMismatch) := by simp [applyMigration,h]
theorem behavior_mismatch (m : Migration) (source target : Versioned) (before : References.State)
    (hs : source.schema = m.sourceSchema ∧ target.schema = m.targetSchema)
    (hb : source.behavior ≠ m.sourceBehavior ∨ target.behavior ≠ m.targetBehavior) :
    applyMigration m source target before = .error (refuse .behaviorMismatch) := by simp [applyMigration,hs.1,hs.2,hb]
theorem unchanged_transform (m : Migration) (source target : Versioned) (row : References.Row)
    (h : (m.transforms.find? (·.1 == row.key.entity)).map Prod.snd = none) :
    transformRow m source target row = .ok ⟨row,false⟩ := by simp [transformRow,h]
theorem requirements_empty (ctx : Expressions.Context) : requirements ctx [] = .ok [] := rfl
theorem requirement_error (ctx : Expressions.Context) (rule : Rule) (rest : List Rule) (error : Expressions.Error)
    (h : (evaluate ctx .normal rule.body).outcome = .error error) :
    requirements ctx (rule :: rest) = .error (bounded .requirementFailed (some rule.name) [] (some error) (some rule.info)) := by simp [requirements,h]

set_option linter.unusedSimpArgs false in
macro "migration_case" : tactic => `(tactic|
  (simp +decide [execute,finish,applyMigration,decodeSource,validRow,validScalar,validPrimitive,
    firstViolation,rowFailures,ruleFailures,globalFailures,failureLe,violation,bounded,refuse,
    requirements,requirementViolators,matching,transformRows,transformRow,transformFields,
    context,entity,referenceSchema,fieldType,ruleLe,rowLe,chain,hashCompare,stringCompare_cases,
    Core038.Values.fieldNames,Core038.Values.eraseFields,Core038.Values.erase,Core038.Values.erasePrimitive,
    References.lookupField,setEnv,setField,scalar,stored,predicate,evaluate,capture,Expressions.finish,
    compileQuery,candidates,candidateContext,state,Core038.Relational.members,Core038.Relational.accepts,Core038.Relational.anyAll,List.attach,Query.info,
    field,lookupEnv,lookupRawField,boolean,compareValues,compareNumbers,causeChecked,
    Sequencing.pure,Sequencing.bind,List.foldl,List.find?,List.filter,List.filterMap,List.map,
    List.any,List.all,List.mergeSort,Rat.lt_iff,
    Except.bind,Except.map,Except.mapError,Except.toOption,Except.isOk,Option.bind,Option.map,
    Pure.pure,Bind.bind,Expr.info,Core038.IntValid,Core038.intMin,Core038.intMax] <;> decide))

end Core038.Migrations
