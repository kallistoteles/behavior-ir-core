import Core038.References
import Core038.Relational

/- Concrete independent expression evaluation over the existing erased-value
   carrier. Finite resolved derived bodies are model data, not a proof of native
   lookup/admission. Events are logical work, not the complete native observation.
   Native acquisition, canonical containers/keys, display/error encoding and
   source correspondence remain separate obligations. -/
namespace Core038.Expressions
set_option warningAsError true
set_option autoImplicit false
set_option maxRecDepth 8192
open Core038.Values
open Core038.Sequencing

deriving instance DecidableEq for RawValue, RawFields

structure Location where
  file : String := ""
  line : Nat := 0
  deriving DecidableEq

structure Info where
  ty : Ty
  hash : List UInt8 := []
  loc : Location := {}
  display : String := ""
  deriving DecidableEq

structure QueryInfo where
  entity : String
  hash : List UInt8 := []
  loc : Location := {}
  deriving DecidableEq

inductive ArithmeticOp where
  | add | sub | mul | div
  deriving DecidableEq

inductive CompareOp where
  | eq | ne | lt | le | gt | ge
  deriving DecidableEq

inductive FoldOp where
  | any | all | sum | minimum | maximum | unique
  deriving DecidableEq

mutual
  inductive Expr where
    | node (info : Info) (kind : ExprKind)
  inductive ExprKind where
    | literal (value : RawValue)
    | field (param field : String)
    | parameter (name : String)
    -- Both original call name and resolved declaration name are retained.
    -- Native name/hash resolution, arity/types, order and expansion are P1 work.
    | derived (names : String × String) (target : List UInt8) (arguments : List String)
        (formals : List (String × Ty)) (order : Nat) (body : Expr)
    | comparison (op : CompareOp) (a b : Expr)
    | arithmetic (op : ArithmeticOp) (a b : Expr)
    | allOf (operands : List Expr)
    | anyOf (operands : List Expr)
    | negate (arg : Expr)
    | memberOf (arg : Expr) (values : List RawValue)
    | isNone (arg : Expr)
    | isSome (arg : Expr)
    | valueOr (arg fallback : Expr)
    | someValue (arg : Expr)
    | toDecimal (arg : Expr)
    | wrap (arg : Expr)
    | unwrap (arg : Expr)
    | rescale (arg : Expr) (rounding : Rounding)
    | existsValue (arg : Expr)
    | referenced (arg : Expr)
    | count (query : Query)
    | fold (op : FoldOp) (query : Query) (param : String) (body : Expr)
    | strictUnwrap (arg : Expr)
    | enumMap (arg : Expr) (mapping : List (String × String)) (strict : Bool)
  inductive Query where
    | node (info : QueryInfo) (kind : QueryKind)
  inductive QueryKind where
    | select
    | where (base : Query) (param : String) (body : Expr)
    | set (op : Core038.Relational.SetOp) (a b : Query)
end

def Expr.info : Expr → Info | .node info _ => info
def Query.info : Query → QueryInfo | .node info _ => info

inductive Phase where
  | before | after
  deriving DecidableEq

abbrev Env := List (String × RawValue)

structure Context where
  before : References.State := ⟨[], []⟩
  after : References.State := ⟨[], []⟩
  schema : References.Schema := fun _ => some []
  env : Env := []
  phase : Phase := .before
  current : Bool := true

inductive Cause where
  | illTyped
  | missingParameter (name : String)
  | missingField (param field : String)
  | numeric (error : NumericError)
  | reference (error : References.Error)
  | absentStrict (display : String)
  | unmappedEnum (display member : String)
  | countOverflow
  deriving DecidableEq

structure Error where
  cause : Cause
  info : Info
  phase : Phase
  deriving DecidableEq

inductive Mode where
  | normal | exact
  deriving DecidableEq

abbrev Result : Mode → Type | .normal => RawValue | .exact => Rat

inductive Event where
  | parameterRead (info : Info) (phase : Phase) (name : String) (value : RawValue)
  | fieldRead (info : Info) (phase : Phase) (param field : String) (value : RawValue)
  | derived (info : Info) (phase : Phase) (names : String × String) (target : List UInt8)
      (arguments : Env) (order : Nat) (value : RawValue)
  | rescaled (info : Info) (phase : Phase) (arg : Info) (exact : Rat)
      (rounding : Rounding) (scale : Nat) (result : Rat)
  | computed (info : Info) (phase : Phase) (mode : Mode) (value : RawValue)
  | failed (info : Info) (phase : Phase) (cause : Cause)
  deriving DecidableEq

abbrev E (α : Type) := Evaluation Error Event α

def failure {α : Type} (context : Context) (info : Info) (cause : Cause) : E α :=
  ⟨.error ⟨cause, info, context.phase⟩, []⟩

def causeChecked {α : Type} (context : Context) (info : Info) : Except Cause α → E α
  | .ok value => Sequencing.pure value
  | .error cause => failure context info cause

def numericChecked {α : Type} (context : Context) (info : Info) (result : Except NumericError α) : E α :=
  causeChecked context info (result.mapError Cause.numeric)

def lookupEnv (env : Env) (name : String) : Except Cause RawValue :=
  match env.find? (fun pair => pair.1 == name) with
  | some (_, value) => .ok value
  | none => .error (.missingParameter name)

def lookupRawField : RawFields → String → Option RawValue
  | .nil, _ => none
  | .cons name value rest, wanted =>
    if name = wanted then some value else lookupRawField rest wanted

def field (env : Env) (param name : String) : Except Cause RawValue := do
  let value ← lookupEnv env param
  match value with
  | .entity fields =>
    match lookupRawField fields name with
    | some value => .ok value
    | none => .error (.missingField param name)
  | _ => .error .illTyped

def boolean : RawValue → Except Cause Bool
  | .boolean b => .ok b
  | _ => .error .illTyped

def integer : RawValue → Except Cause Int
  | .integer n => .ok n
  | _ => .error .illTyped

def number : RawValue → Except Cause Rat
  | .integer n => .ok (n : Rat)
  | .decimal q | .exact q => .ok q
  | _ => .error .illTyped

def integerType : Ty → Bool
  | .integer => true
  | .nominal n => n.underlying == .integer
  | _ => false

def fixedScale : Ty → Option Nat
  | .nominal n => if n.underlying = .decimal then n.scale else none
  | _ => none

def exactType : Ty → Bool | .exact _ => true | _ => false
def idEntity : Ty → Option String
  | .identifier entity => some entity
  | .option (.identifier entity) => some entity
  | _ => none

def state (context : Context) : References.State :=
  match context.phase with | .before => context.before | .after => context.after

def argumentEnv (env : Env) : List (String × Ty) → List String → Except Cause Env
  | [], [] => .ok []
  | (formal, _) :: formals, actual :: actuals => do
    let value ← lookupEnv env actual
    let later ← argumentEnv env formals actuals
    .ok ((formal, value) :: later)
  | _, _ => .error .illTyped

def compareNumbers (op : CompareOp) (a b : Rat) : Bool :=
  match op with
  | .eq => decide (a = b) | .ne => decide (a ≠ b)
  | .lt => decide (a < b) | .le => decide (a ≤ b)
  | .gt => decide (b < a) | .ge => decide (b ≤ a)

def compareValues (op : CompareOp) (a b : RawValue) : Except Cause Bool :=
  let hasExact := match a, b with | .exact _, _ | _, .exact _ => true | _, _ => false
  if hasExact then do
    let x ← number a
    let y ← number b
    .ok (compareNumbers op x y)
  else
    match op with
    | .eq => .ok (decide (a = b))
    | .ne => .ok (decide (a ≠ b))
    | _ =>
      match a, b with
      | .integer x, .integer y => .ok (compareNumbers op (x : Rat) (y : Rat))
      | .decimal x, .decimal y => .ok (compareNumbers op x y)
      | _, _ => .error .illTyped

def integerArithmetic (op : ArithmeticOp) (a b : RawValue) : Except Cause RawValue := do
  let x ← integer a
  let y ← integer b
  let next ← match op with
    | .add => (intAdd x y).mapError Cause.numeric
    | .sub => (intSub x y).mapError Cause.numeric
    | .mul => (intMul x y).mapError Cause.numeric
    | .div => .error .illTyped
  .ok (.integer next)

def exactArithmetic (ty : Ty) (op : ArithmeticOp) (a b : Rat) : Except NumericError Rat := do
  let next ← match op with
    | .add => exactAdd a b | .sub => exactSub a b
    | .mul => exactMul a b | .div => exactDiv a b
  match fixedScale ty with
  | some scale => Core038.Relational.losslessFixed scale next
  | none => .ok next

def exactValue (ty : Ty) (q : Rat) : Except Cause RawValue :=
  match ty with
  | .exact _ => .ok (.exact q)
  | _ => if (fixedScale ty).isSome then .ok (.decimal q) else .error .illTyped

def finish (context : Context) (info : Info) (mode : Mode) (normal : E RawValue) : E (Result mode) :=
  match mode with
  | .normal => normal
  | .exact => Sequencing.bind normal (fun value => causeChecked context info (number value))

def numericResult (context : Context) (info : Info) (mode : Mode) (q : Rat) : E (Result mode) :=
  match mode with
  | .normal => causeChecked context info (exactValue info.ty q)
  | .exact => Sequencing.pure q

def resultValue (mode : Mode) : Result mode → RawValue :=
  match mode with | .normal => id | .exact => RawValue.exact

def capture (context : Context) (info : Info) (mode : Mode) (evaluation : E (Result mode)) :
    E (Result mode) :=
  match evaluation.outcome with
  | .ok value => ⟨.ok value, evaluation.events ++ [.computed info context.phase mode (resultValue mode value)]⟩
  | .error error => ⟨.error error, evaluation.events ++ [.failed info context.phase error.cause]⟩

def candidateContext (context : Context) (row : References.Row) : Context :=
  {context with env := ("$c", .entity (eraseFields row.fields)) ::
    context.env.filter (fun pair => pair.1 != "$c")}

def candidates (context : Context) (query : Query) : List References.Row :=
  (state context).rows.filter (fun row => row.key.entity == query.info.entity)

def enumMap (value : RawValue) (display : String) (mapping : List (String × String)) :
    Except Cause RawValue :=
  match value with
  | .absent => .ok .absent
  | .text member =>
    match mapping.find? (fun pair => pair.1 == member) with
    | some (_, target) => .ok (.text target)
    | none => .error (.unmappedEnum display member)
  | _ => .error .illTyped

mutual
  def evaluate (context : Context) (mode : Mode) (expression : Expr) : E (Result mode) :=
    match expression with
    | .node info kind =>
      capture context info mode (
      match kind with
      | .literal value => finish context info mode (Sequencing.pure value)
      | .parameter name => finish context info mode (
          Sequencing.bind (causeChecked context info (lookupEnv context.env name)) (fun value =>
            ⟨.ok value, [.parameterRead info context.phase name value]⟩))
      | .field param name => finish context info mode (
          Sequencing.bind (causeChecked context info (field context.env param name)) (fun value =>
            ⟨.ok value, [.fieldRead info context.phase param name value]⟩))
      | .derived names target actuals formals order body => finish context info mode (
          Sequencing.bind (causeChecked context info (argumentEnv context.env formals actuals)) (fun inner =>
            Sequencing.bind (evaluate {context with env := inner} .normal body) (fun value =>
              ⟨.ok value, [.derived info context.phase names target inner order value]⟩)))
      | .comparison op a b => finish context info mode (
          Sequencing.bind (evaluate context .normal a) (fun x =>
            Sequencing.bind (evaluate context .normal b) (fun y =>
              Sequencing.bind (causeChecked context info (compareValues op x y)) (fun result =>
                Sequencing.pure (.boolean result)))))
      | .arithmetic op a b =>
          if integerType info.ty || (mode == .normal && !exactType info.ty && (fixedScale info.ty).isNone) then finish context info mode (
            Sequencing.bind (evaluate context .normal a) (fun x =>
              Sequencing.bind (evaluate context .normal b) (fun y =>
                causeChecked context info (integerArithmetic op x y))))
          else
            Sequencing.bind (evaluate context .exact a) (fun x =>
              Sequencing.bind (evaluate context .exact b) (fun y =>
                Sequencing.bind (numericChecked context info (exactArithmetic info.ty op x y)) (fun q =>
                  numericResult context info mode q)))
      | .allOf operands => finish context info mode (
          Sequencing.bind (Core038.Relational.anyAll false (fun (operand : {value : Expr // value ∈ operands}) =>
            have _smaller := List.sizeOf_lt_of_mem operand.property
            Sequencing.bind (evaluate context .normal operand.val) (fun value =>
              causeChecked context info (boolean value))) operands.attach)
            (fun result => Sequencing.pure (.boolean result)))
      | .anyOf operands => finish context info mode (
          Sequencing.bind (Core038.Relational.anyAll true (fun (operand : {value : Expr // value ∈ operands}) =>
            have _smaller := List.sizeOf_lt_of_mem operand.property
            Sequencing.bind (evaluate context .normal operand.val) (fun value =>
              causeChecked context info (boolean value))) operands.attach)
            (fun result => Sequencing.pure (.boolean result)))
      | .negate arg => finish context info mode (
          Sequencing.bind (evaluate context .normal arg) (fun value =>
            Sequencing.bind (causeChecked context info (boolean value)) (fun b =>
              Sequencing.pure (.boolean (!b)))))
      | .memberOf arg values => finish context info mode (
          Sequencing.bind (evaluate context .normal arg) (fun value =>
            Sequencing.pure (.boolean (decide (value ∈ values)))))
      | .isNone arg => finish context info mode (
          Sequencing.bind (evaluate context .normal arg) (fun value =>
            Sequencing.pure (.boolean (match value with | .absent => true | _ => false))))
      | .isSome arg => finish context info mode (
          Sequencing.bind (evaluate context .normal arg) (fun value =>
            Sequencing.pure (.boolean (match value with | .absent => false | _ => true))))
      | .valueOr arg fallback => finish context info mode (
          Sequencing.bind (evaluate context .normal arg) (fun value =>
            match value with | .absent => evaluate context .normal fallback | _ => Sequencing.pure value))
      | .someValue arg | .unwrap arg => finish context info mode (evaluate context .normal arg)
      | .toDecimal arg => finish context info mode (
          Sequencing.bind (evaluate context .normal arg) (fun value =>
            match value with
            | .integer n => Sequencing.pure (.decimal (n : Rat))
            | _ => failure context info .illTyped))
      | .wrap arg => finish context info mode (
          Sequencing.bind (evaluate context .normal arg) (fun value =>
            match fixedScale info.ty with
            | none => Sequencing.pure value
            | some scale =>
              Sequencing.bind (causeChecked context info (number value)) (fun q =>
                Sequencing.bind (numericChecked context info (Core038.Relational.losslessFixed scale q)) (fun fixed =>
                  Sequencing.pure (.decimal fixed)))))
      | .rescale arg rounding => finish context info mode (
          match fixedScale info.ty with
          | none => failure context info .illTyped
          | some scale =>
            Sequencing.bind (evaluate context .exact arg) (fun q =>
              Sequencing.bind (numericChecked context info (Core038.rescale rounding scale q)) (fun rounded =>
                ⟨.ok (.decimal rounded), [.rescaled info context.phase arg.info q rounding scale rounded]⟩)))
      | .existsValue arg => finish context info mode (
          Sequencing.bind (evaluate context .normal arg) (fun value =>
            match idEntity arg.info.ty, value with
            | some _, .absent => Sequencing.pure (.boolean false)
            | some entity, .text id => Sequencing.pure (.boolean (References.hasEntity (state context) ⟨entity, id⟩))
            | _, _ => failure context info .illTyped))
      | .referenced arg => finish context info mode (
          Sequencing.bind (evaluate context .normal arg) (fun value =>
            match idEntity arg.info.ty, value with
            | some entity, .text id =>
              Sequencing.bind (causeChecked context info (
                (References.referenced context.schema (state context) ⟨entity, id⟩).mapError Cause.reference))
                (fun result => Sequencing.pure (.boolean result))
            | _, _ => failure context info .illTyped))
      | .count query => finish context info mode (
          Sequencing.bind (Core038.Relational.members (compileQuery context query) (candidates context query)) (fun rows =>
            let n : Int := rows.length
            if IntValid n then Sequencing.pure (.integer n) else failure context info .countOverflow))
      | .fold op query _ body => finish context info mode (
          Sequencing.bind (Core038.Relational.members (compileQuery context query) (candidates context query)) (fun rows =>
            let per := fun row => evaluate (candidateContext context row) .normal body
            let asBool := fun row => Sequencing.bind (per row) (fun value =>
              causeChecked context body.info (boolean value))
            let asInt := fun row => Sequencing.bind (per row) (fun value =>
              causeChecked context body.info (integer value))
            let asNumber := fun row => Sequencing.bind (per row) (fun value =>
              causeChecked context body.info (number value))
            let onNumeric := fun error => (⟨.numeric error, body.info, context.phase⟩ : Error)
            match op with
            | .any => Sequencing.bind (Core038.Relational.anyAll true asBool rows) (fun b => Sequencing.pure (.boolean b))
            | .all => Sequencing.bind (Core038.Relational.anyAll false asBool rows) (fun b => Sequencing.pure (.boolean b))
            | .unique => Sequencing.bind (Core038.Relational.unique per rows) (fun b => Sequencing.pure (.boolean b))
            | .sum =>
              if integerType info.ty then
                Sequencing.bind (Core038.Relational.sumInt onNumeric asInt rows) (fun n => Sequencing.pure (.integer n))
              else
                let domain := match fixedScale info.ty with
                  | some scale => Core038.Relational.SumDomain.fixed scale
                  | none => if exactType info.ty then .exact else .decimal
                Sequencing.bind (Core038.Relational.sumRat domain onNumeric asNumber rows) (fun q =>
                  Sequencing.pure (if exactType info.ty then .exact q else .decimal q))
            | .minimum | .maximum =>
              let values := fun row => Sequencing.bind (per row) (fun value =>
                Sequencing.bind (causeChecked context body.info (number value)) (fun q =>
                  Sequencing.pure (value, q)))
              Sequencing.bind (Core038.Relational.extreme (op == .minimum) values rows) (fun best =>
                Sequencing.pure (match best with | none => .absent | some (value, _) => value))))
      | .strictUnwrap arg => finish context info mode (
          Sequencing.bind (evaluate context .normal arg) (fun value =>
            match value with
            | .absent => failure context info (.absentStrict arg.info.display)
            | _ => Sequencing.pure value))
      | .enumMap arg mapping _ => finish context info mode (
          Sequencing.bind (evaluate context .normal arg) (fun value =>
            causeChecked context info (enumMap value arg.info.display mapping))))
  termination_by sizeOf expression
  decreasing_by
    all_goals first | decreasing_trivial | (simp_all; omega)

  def compileQuery (context : Context) (query : Query) : Core038.Relational.Query Error Event References.Row :=
    match query with
    | .node _ kind =>
      match kind with
      | .select => .select
      | .set op a b => .set op (compileQuery context a) (compileQuery context b)
      | .where base _ body =>
        .where (compileQuery context base) (fun row =>
          let candidate := candidateContext context row
          let phase := if context.current then context.phase else Phase.before
          Sequencing.bind (evaluate {candidate with phase := phase} .normal body) (fun value =>
            causeChecked {candidate with phase := phase} body.info (boolean value)))
  termination_by sizeOf query
  decreasing_by all_goals decreasing_trivial
end

end Core038.Expressions
