import Core038.Expressions
import Core038.ValueRepresentation
import Core038.OperationTyping

/- A declarative type discipline for the finite resolved syntax. All24 forms
   have rules; this is deliberately not a certificate of wire/program admission
   or evaluation type safety. Native conversion folding, renaming, scope roles,
   descriptor validity, annotation hashes/display and acquisition remain P1/P2.
   Conversion preimages retain the distinction between pre-conversion operator
   typing and child types after normalization. -/
namespace Core038.NormalizedTyping
set_option warningAsError true
set_option autoImplicit false
set_option maxRecDepth 8192
open Core038.Values Core038.Expressions

abbrev Scope := List (String × Ty)

def lookup (scope : Scope) (name : String) : Option Ty :=
  (scope.find? (fun pair => pair.1 == name)).map Prod.snd

def argumentsMatch (scope : Scope) : Scope → List String → Bool
  | [], [] => true
  | (_, ty) :: formals, actual :: actuals =>
    (lookup scope actual == some ty) && argumentsMatch scope formals actuals
  | _, _ => false

def conversionType (conversion : Core038.TypingRules.Conversion) (source : Ty) : Option Ty :=
  match conversion, source with
  | .keep, ty => some ty
  | .toDecimal, .integer => some .decimal
  | .present, .option _ => none
  | .present, ty => some (.option ty)
  | _, _ => none

def conversionTypes : List Core038.TypingRules.Conversion → List Ty → Option (List Ty)
  | [], [] => some []
  | c :: cs, ty :: tys => do
    let first ← conversionType c ty
    let rest ← conversionTypes cs tys
    some (first :: rest)
  | _, _ => none

def NormalizedOperation (op : Core038.OperationTyping.Op) (children : List Ty) (result : Ty) : Prop :=
  ∃ original conversions,
    Core038.OperationTyping.infer op original = .ok (result, conversions) ∧
    conversionTypes conversions original = some children

def shape (result : Ty) : ExprKind → Option (Core038.OperationTyping.Op × List Expr)
  | .comparison op a b =>
    let c := match op with | .eq => .eq | .ne => .ne | .lt => .lt | .le => .le | .gt => .gt | .ge => .ge
    some (.comparison c, [a,b])
  | .arithmetic op a b =>
    let c := match op with | .add => .add | .sub => .sub | .mul => .mul | .div => .div
    some (.arithmetic c, [a,b])
  | .allOf args => some (.allOf, args)
  | .anyOf args => some (.anyOf, args)
  | .negate arg => some (.negate, [arg])
  | .memberOf arg values => some (.memberOf values.length, [arg])
  | .isNone arg => some (.isNone, [arg])
  | .isSome arg => some (.isSome, [arg])
  | .valueOr arg fallback => some (.valueOr, [arg,fallback])
  | .someValue arg => some (.someValue, [arg])
  | .toDecimal arg => some (.toDecimal, [arg])
  | .wrap arg =>
    match result with
    | .nominal n | .exact (.nominal n) => some (.wrap n, [arg])
    | _ => none
  | .unwrap arg => some (.unwrap, [arg])
  | _ => none

def combine (a b : Bool × Bool) : Bool × Bool := (a.1 || b.1, a.2 || b.2)

mutual
  def footprint (expression : Expr) : Bool × Bool :=
    match expression with
    | .node _ kind => match kind with
      | .literal _ | .field _ _ | .parameter _ => (false,false)
      | .derived _ _ _ _ _ body => footprint body
      | .comparison _ a b | .arithmetic _ a b | .valueOr a b => combine (footprint a) (footprint b)
      | .allOf args | .anyOf args =>
        args.attach.foldl (fun acc child =>
          have _smaller := List.sizeOf_lt_of_mem child.property
          combine acc (footprint child.val)) (false,false)
      | .negate arg | .memberOf arg _ | .isNone arg | .isSome arg | .someValue arg
      | .toDecimal arg | .wrap arg | .unwrap arg | .rescale arg _ | .strictUnwrap arg
      | .enumMap arg _ _ => footprint arg
      | .existsValue arg | .referenced arg => combine (footprint arg) (false,true)
      | .count query => combine (queryUniverse query) (true,false)
      | .fold _ query _ body => combine (combine (queryUniverse query) (footprint body)) (true,false)
  termination_by sizeOf expression
  decreasing_by all_goals first | decreasing_trivial | (simp_all; omega)
  def queryUniverse (query : Query) : Bool × Bool :=
    match query with
    | .node _ kind => match kind with
      | .select => (false,false)
      | .where base _ body => combine (queryUniverse base) (footprint body)
      | .set _ a b => combine (queryUniverse a) (queryUniverse b)
  termination_by sizeOf query
  decreasing_by all_goals decreasing_trivial
end

def enumMapping (source target : EnumDecl) (mapping : List (String × String)) (strict : Bool) : Bool :=
  let names := mapping.map Prod.fst
  decide names.Nodup &&
  mapping.all (fun pair => source.members.contains pair.1 && target.members.contains pair.2) &&
  (strict || source.members.all (fun member => names.contains member)) &&
  (names == source.members.filter (fun member => names.contains member))

def numericType : Ty → Bool
  | .integer | .decimal | .exact _ => true
  | .nominal n => n.underlying == .integer || n.underlying == .decimal
  | _ => false

def foldType (op : FoldOp) (body : Ty) : Option Ty :=
  match op with
  | .any | .all => if body = .boolean then some .boolean else none
  | .unique => some .boolean
  | .sum =>
    if numericType body then
      (Core038.OperationTyping.infer (.arithmetic .add) [body,body]).toOption.map Prod.fst
    else none
  | .minimum | .maximum =>
    let ordered := match body with
      | .integer | .decimal | .exact _ => true
      | .nominal _ => numericType body &&
          (Core038.OperationTyping.infer (.comparison .lt) [body,body]).isOk
      | _ => false
    if ordered && wellFormed (.option body) then some (.option body) else none

structure Flags where
  queries : Bool := true
  lambda : Bool := false
  migration : Bool := false

structure Derived where
  target : List UInt8
  formals : Scope
  order : Nat
  body : Expr

structure Program where
  entities : Core038.Values.Context
  derived : String → Option Derived

def candidateScope (scope : Scope) (param entity : String) : Scope :=
  ("$c", .entity entity) :: scope.filter (fun pair => pair.1 != param && pair.1 != "$c")

def scalarType : Ty → Bool
  | .entity _ | .exact _ => false
  | .option inner => !isOption inner && scalarType inner
  | _ => true

def gridValid : Ty → RawValue → Prop
  | .option _, .absent => True
  | .option inner, value => gridValid inner value
  | .nominal n, .decimal q =>
    match n.scale with | some scale => Core038.FixedValid scale q | none => True
  | _, _ => True

def rescaleAllowed (source : Ty) (target : NominalDecl) : Bool :=
  match source with
  | .integer | .decimal => true
  | .nominal n => n == target
  | .exact .dimensionless => true
  | .exact (.nominal n) => n == target
  | _ => false

def enumTypes : Ty → Ty → Option (EnumDecl × EnumDecl)
  | .enumeration a, .enumeration b => some (a,b)
  | .option (.enumeration a), .option (.enumeration b) => some (a,b)
  | _, _ => none

def MemberValues (program : Program) : ExprKind → Prop
  | .memberOf arg values => ∀ raw ∈ values, ∃ value,
      Core038.Values.Represents program.entities arg.info.ty raw value ∧ gridValid arg.info.ty raw
  | _ => True

mutual
  inductive Typed (program : Program) : Scope → Flags → Expr → Prop where
    | node {scope : Scope} {flags : Flags} (info : Info) (kind : ExprKind) (formed : wellFormed info.ty = true)
        (typed : KindTyped program scope flags info kind) : Typed program scope flags (.node info kind)

  inductive KindTyped (program : Program) : Scope → Flags → Info → ExprKind → Prop where
    | literal {scope : Scope} {flags : Flags} (info : Info) (raw : RawValue) (value : Value)
        (represents : Core038.Values.Represents program.entities info.ty raw value)
        (scalar : scalarType info.ty = true) (grid : gridValid info.ty raw) :
        KindTyped program scope flags info (.literal raw)
    | parameter {scope : Scope} {flags : Flags} (info : Info) (name : String) (bound : lookup scope name = some info.ty)
        (scalar : Core038.OperationTyping.isEntity info.ty = false) :
        KindTyped program scope flags info (.parameter name)
    | field {scope : Scope} {flags : Flags} (info : Info) (param name entity : String) (fields : Scope)
        (bound : lookup scope param = some (.entity entity))
        (declared : program.entities entity = some fields) (fieldType : lookup fields name = some info.ty) :
        KindTyped program scope flags info (.field param name)
    | derived {scope : Scope} {flags : Flags} (info : Info) (names : String × String) (target : List UInt8) (actuals : List String)
        (formals : Scope) (order : Nat) (body : Expr) (declaration : Derived)
        (resolved : program.derived names.2 = some declaration)
        (binding : (target,formals,order,body) = (declaration.target,declaration.formals,declaration.order,declaration.body))
        (unique : (formals.map Prod.fst).Nodup) (arguments : argumentsMatch scope formals actuals = true)
        (result : info.ty = body.info.ty) (typed : Typed program formals {} body)
        (queries : flags.queries = false → (footprint body).1 = false)
        (locality : flags.lambda = true → (footprint body).2 = false ∧ actuals.all (· == "$c") = true) :
        KindTyped program scope flags info (.derived names target actuals formals order body)
    | operation {scope : Scope} {flags : Flags} (info : Info) (kind : ExprKind) (op : Core038.OperationTyping.Op) (args : List Expr)
        (shaped : shape info.ty kind = some (op,args))
        (children : ∀ child ∈ args, Typed program scope flags child)
        (members : MemberValues program kind)
        (operation : NormalizedOperation op (args.map (fun child => child.info.ty)) info.ty) :
        KindTyped program scope flags info kind
    | rescale {scope : Scope} {flags : Flags} (info : Info) (arg : Expr) (rounding : Rounding) (target : NominalDecl)
        (typed : Typed program scope flags arg) (result : info.ty = .nominal target)
        (fixed : target.underlying = .decimal ∧ target.scale.isSome = true)
        (allowed : rescaleAllowed arg.info.ty target = true) :
        KindTyped program scope flags info (.rescale arg rounding)
    | existsValue {scope : Scope} {flags : Flags} (info : Info) (arg : Expr) (entity : String)
        (typed : Typed program scope flags arg) (result : info.ty = .boolean)
        (argument : arg.info.ty = .identifier entity ∨ arg.info.ty = .option (.identifier entity))
        (locality : flags.lambda = false) : KindTyped program scope flags info (.existsValue arg)
    | referenced {scope : Scope} {flags : Flags} (info : Info) (arg : Expr) (entity : String)
        (typed : Typed program scope flags arg) (result : info.ty = .boolean)
        (argument : arg.info.ty = .identifier entity) (locality : flags.lambda = false) :
        KindTyped program scope flags info (.referenced arg)
    | count {scope : Scope} {flags : Flags} (info : Info) (query : Query) (typed : QueryTyped program scope flags query)
        (allowed : flags.queries = true) (result : info.ty = .integer) :
        KindTyped program scope flags info (.count query)
    | fold {scope : Scope} {flags : Flags} (info : Info) (op : FoldOp) (query : Query) (param : String) (body : Expr)
        (queryTyped : QueryTyped program scope flags query) (allowed : flags.queries = true)
        (bodyTyped : Typed program (candidateScope scope param query.info.entity) {flags with queries := false, lambda := true} body)
        (result : foldType op body.info.ty = some info.ty) :
        KindTyped program scope flags info (.fold op query param body)
    | strictUnwrap {scope : Scope} {flags : Flags} (info : Info) (arg : Expr) (typed : Typed program scope flags arg)
        (allowed : flags.migration = true) (argument : arg.info.ty = .option info.ty) :
        KindTyped program scope flags info (.strictUnwrap arg)
    | enumMap {scope : Scope} {flags : Flags} (info : Info) (arg : Expr) (mapping : List (String × String)) (strict : Bool)
        (source target : EnumDecl) (typed : Typed program scope flags arg) (allowed : flags.migration = true)
        (types : enumTypes arg.info.ty info.ty = some (source,target))
        (valid : enumMapping source target mapping strict = true) :
        KindTyped program scope flags info (.enumMap arg mapping strict)

  inductive QueryTyped (program : Program) : Scope → Flags → Query → Prop where
    | select {scope : Scope} {flags : Flags} (info : QueryInfo) (fields : Scope) (declared : program.entities info.entity = some fields) :
        QueryTyped program scope flags (.node info .select)
    | where {scope : Scope} {flags : Flags} (info : QueryInfo) (base : Query) (param : String) (body : Expr)
        (typed : QueryTyped program scope flags base) (entity : info.entity = base.info.entity)
        (bodyTyped : Typed program (candidateScope scope param info.entity) {flags with queries := false, lambda := true} body)
        (boolean : body.info.ty = .boolean) : QueryTyped program scope flags (.node info (.where base param body))
    | set {scope : Scope} {flags : Flags} (info : QueryInfo) (op : Core038.Relational.SetOp) (a b : Query)
        (left : QueryTyped program scope flags a) (right : QueryTyped program scope flags b)
        (leftEntity : a.info.entity = info.entity) (rightEntity : b.info.entity = info.entity) :
        QueryTyped program scope flags (.node info (.set op a b))
end

theorem arguments_match_arity (scope formals : Scope) (actuals : List String)
    (matched : argumentsMatch scope formals actuals = true) : formals.length = actuals.length := by
  induction formals generalizing actuals with
  | nil => cases actuals <;> simp_all [argumentsMatch]
  | cons first rest ih =>
    cases first with | mk name ty =>
      cases actuals with
      | nil => simp [argumentsMatch] at matched
      | cons actual actuals =>
        simp [argumentsMatch] at matched
        have tail := matched.2
        simpa using ih actuals tail

theorem typed_well_formed (program : Program) (scope : Scope) (flags : Flags) (expression : Expr)
    (typed : Typed program scope flags expression) : wellFormed expression.info.ty = true := by
  cases typed with | node info kind formed _ => exact formed

theorem parameter_annotation (program : Program) (scope : Scope) (flags : Flags) (info : Info) (name : String)
    (typed : Typed program scope flags (.node info (.parameter name))) : lookup scope name = some info.ty := by
  cases typed with
  | node _ _ _ kind => cases kind <;> simp_all [shape]

theorem count_annotation (program : Program) (scope : Scope) (flags : Flags) (info : Info) (query : Query)
    (typed : Typed program scope flags (.node info (.count query))) : info.ty = .integer ∧ flags.queries = true := by
  cases typed with
  | node _ _ _ kind => cases kind <;> simp_all [shape]

theorem strict_unwrap_migration (program : Program) (scope : Scope) (flags : Flags) (info : Info) (arg : Expr)
    (typed : Typed program scope flags (.node info (.strictUnwrap arg))) : flags.migration = true := by
  cases typed with
  | node _ _ _ kind => cases kind <;> simp_all [shape]

theorem derived_arity (program : Program) (scope : Scope) (flags : Flags) (info : Info)
    (names : String × String) (target : List UInt8) (actuals : List String) (formals : Scope) (order : Nat) (body : Expr)
    (typed : Typed program scope flags (.node info (.derived names target actuals formals order body))) :
    formals.length = actuals.length := by
  cases typed with
  | node _ _ _ kind =>
    cases kind
    case derived => exact arguments_match_arity scope formals actuals (by assumption)
    case operation => simp_all [shape]

def EnvironmentModels (schema : Core038.Values.Context) (scope : Scope) (env : Env) : Prop :=
  ∀ name ty, lookup scope name = some ty → ∃ raw value,
    lookupEnv env name = .ok raw ∧ Core038.Values.Represents schema ty raw value

def BoundValues (schema : Core038.Values.Context) : Scope → Env → Prop
  | [], [] => True
  | (formal,ty) :: formals, (name,raw) :: values =>
      formal = name ∧ (∃ value, Core038.Values.Represents schema ty raw value) ∧ BoundValues schema formals values
  | _, _ => False

-- Connect static argument checks to the actual independent evaluator's binding
-- function, retaining every formal and its typed raw value. This does not assume
-- a desired evaluation result or native environment correspondence.
theorem argument_binding (schema : Core038.Values.Context) (scope formals : Scope)
    (actuals : List String) (env : Env) (models : EnvironmentModels schema scope env)
    (matched : argumentsMatch scope formals actuals = true) :
    ∃ inner, argumentEnv env formals actuals = .ok inner ∧ BoundValues schema formals inner := by
  induction formals generalizing actuals with
  | nil =>
    cases actuals with
    | nil => exact ⟨[], rfl, trivial⟩
    | cons => simp [argumentsMatch] at matched
  | cons formal formals ih =>
    cases formal with | mk name ty =>
      cases actuals with
      | nil => simp [argumentsMatch] at matched
      | cons actual actuals =>
        have parts : lookup scope actual = some ty ∧ argumentsMatch scope formals actuals = true := by
          simpa [argumentsMatch] using matched
        obtain ⟨raw,value,found,represents⟩ := models actual ty parts.1
        obtain ⟨inner,bound,typed⟩ := ih actuals parts.2
        refine ⟨(name,raw) :: inner, ?_, rfl, ⟨value,represents⟩, typed⟩
        simp only [argumentEnv, found, bound]
        rfl

theorem membership_values_typed (program : Program) (scope : Scope) (flags : Flags) (info : Info)
    (arg : Expr) (values : List RawValue)
    (typed : Typed program scope flags (.node info (.memberOf arg values))) :
    ∀ raw ∈ values, ∃ value,
      Core038.Values.Represents program.entities arg.info.ty raw value ∧ gridValid arg.info.ty raw := by
  cases typed with
  | node _ _ _ kind => cases kind <;> simp_all [shape, MemberValues]

theorem set_query_entities (program : Program) (scope : Scope) (flags : Flags) (info : QueryInfo)
    (op : Core038.Relational.SetOp) (a b : Query)
    (typed : QueryTyped program scope flags (.node info (.set op a b))) : a.info.entity = b.info.entity := by
  cases typed with | set _ _ _ _ _ _ left right => exact left.trans right.symm

theorem derived_declaration_binding (program : Program) (scope : Scope) (flags : Flags) (info : Info)
    (names : String × String) (target : List UInt8) (actuals : List String) (formals : Scope) (order : Nat) (body : Expr)
    (typed : Typed program scope flags (.node info (.derived names target actuals formals order body))) :
    ∃ declaration, program.derived names.2 = some declaration ∧
      (target,formals,order,body) = (declaration.target,declaration.formals,declaration.order,declaration.body) := by
  cases typed with
  | node _ _ _ kind =>
    cases kind
    case derived => exact ⟨_, by assumption, by assumption⟩
    case operation => simp_all [shape]

end Core038.NormalizedTyping
