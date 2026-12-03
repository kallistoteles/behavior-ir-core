import Core038.AdmittedSchema

/- Explicit declaration obligations for the complete finite normalized syntax.
   This is a data check before evaluation, not an assumed evaluation result or
   a native admission/refinement theorem. -/
namespace Core038.DeclaredExpressions
set_option warningAsError true
set_option autoImplicit false
set_option maxRecDepth 8192
open Core038.Values Core038.TypeResolution Core038.Expressions

def checkType (registry : Registry) : Ty → Bool
  | .boolean | .integer | .decimal | .text | .exact .dimensionless => true
  | .option inner => !isOption inner && checkType registry inner
  | .enumeration declaration => registry.enums declaration.name == some declaration
  | .nominal declaration => registry.nominals declaration.name == some declaration
  | .exact (.nominal declaration) =>
    (registry.nominals declaration.name == some declaration) && (declaration.underlying == .decimal)
  | .identifier name | .entity name => (registry.entities name).isSome

theorem check_type_exact (registry : Registry) (sound : RegistrySound registry) (ty : Ty) :
    checkType registry ty = true ↔ DeclaredType registry ty := by
  induction ty with
  | boolean | integer | decimal | text => simp [checkType, DeclaredType]
  | option inner ih =>
    cases shape : isOption inner <;> simp [checkType, DeclaredType, shape, ih]
  | enumeration declaration =>
    simp only [checkType, beq_iff_eq, DeclaredType]
    exact ⟨fun found => ⟨found, (sound.enums _ _ found).2⟩, And.left⟩
  | nominal declaration =>
    simp only [checkType, beq_iff_eq, DeclaredType]
    exact ⟨fun found => ⟨found, (sound.nominals _ _ found).2⟩, And.left⟩
  | exact unit =>
    cases unit with
    | dimensionless => simp [checkType, DeclaredType]
    | nominal declaration =>
      simp only [checkType, Bool.and_eq_true, beq_iff_eq, DeclaredType]
      exact ⟨fun ⟨found, decimal⟩ => ⟨found, (sound.nominals _ _ found).2, decimal⟩,
        fun ⟨found, _, decimal⟩ => ⟨found, decimal⟩⟩
  | identifier name | entity name =>
    cases found : registry.entities name <;> simp [checkType, DeclaredType, found]

theorem constructed_check_type_exact (hasher : Core038.RegistryConstruction.ByteHasher)
    (enums : List Core038.DeclarationValidation.RawEnum)
    (nominals : List Core038.DeclarationValidation.RawNominal)
    (entities : List Core038.EntityConstruction.RawEntity) (ty : Ty) :
    checkType (Core038.AdmittedSchema.finalRegistry hasher enums nominals entities) ty = true ↔
      DeclaredType (Core038.AdmittedSchema.finalRegistry hasher enums nominals entities) ty :=
  check_type_exact _ (Core038.AdmittedSchema.final_registry_sound hasher enums nominals entities) ty

inductive Requirement where
  | valueType (ty : Ty)
  | entity (name : String)
  deriving DecidableEq

def Declares (registry : Registry) : Requirement → Prop
  | .valueType ty => DeclaredType registry ty
  | .entity name => ∃ fields, registry.entities name = some fields

def checkRequirement (registry : Registry) : Requirement → Bool
  | .valueType ty => checkType registry ty
  | .entity name => (registry.entities name).isSome

theorem requirement_exact (registry : Registry) (sound : RegistrySound registry) (requirement : Requirement) :
    checkRequirement registry requirement = true ↔ Declares registry requirement := by
  cases requirement with
  | valueType ty => exact check_type_exact registry sound ty
  | entity name => cases found : registry.entities name <;> simp [checkRequirement, Declares, found]

mutual
  def requirements (expression : Expr) : List Requirement :=
    match expression with
    | .node info kind => .valueType info.ty ::
      match kind with
      | .literal _ | .field _ _ | .parameter _ => []
      | .derived _ _ _ formals _ body => formals.map (fun formal => .valueType formal.2) ++ requirements body
      | .comparison _ a b | .arithmetic _ a b | .valueOr a b => requirements a ++ requirements b
      | .allOf operands | .anyOf operands =>
        operands.attach.flatMap (fun operand =>
          have _smaller := List.sizeOf_lt_of_mem operand.property
          requirements operand.val)
      | .negate arg | .memberOf arg _ | .isNone arg | .isSome arg | .someValue arg
      | .toDecimal arg | .wrap arg | .unwrap arg | .rescale arg _ | .existsValue arg
      | .referenced arg | .strictUnwrap arg | .enumMap arg _ _ => requirements arg
      | .count query => queryRequirements query
      | .fold _ query _ body => queryRequirements query ++ requirements body
  def queryRequirements (query : Query) : List Requirement :=
    match query with
    | .node info kind => .entity info.entity ::
      match kind with
      | .select => []
      | .where base _ body => queryRequirements base ++ requirements body
      | .set _ a b => queryRequirements a ++ queryRequirements b
end

def RequirementsDeclared (registry : Registry) (values : List Requirement) : Prop :=
  ∀ requirement ∈ values, Declares registry requirement

def checkExpression (registry : Registry) (expression : Expr) : Bool :=
  (requirements expression).all (checkRequirement registry)

def checkQuery (registry : Registry) (query : Query) : Bool :=
  (queryRequirements query).all (checkRequirement registry)

theorem requirements_exact (registry : Registry) (sound : RegistrySound registry) (values : List Requirement) :
    values.all (checkRequirement registry) = true ↔ RequirementsDeclared registry values := by
  simp [List.all_eq_true, RequirementsDeclared, requirement_exact registry sound]

theorem expression_requirements_exact (registry : Registry) (sound : RegistrySound registry) (expression : Expr) :
    checkExpression registry expression = true ↔ RequirementsDeclared registry (requirements expression) :=
  requirements_exact registry sound _

theorem query_requirements_exact (registry : Registry) (sound : RegistrySound registry) (query : Query) :
    checkQuery registry query = true ↔ RequirementsDeclared registry (queryRequirements query) :=
  requirements_exact registry sound _

theorem root_type_declared (registry : Registry) (sound : RegistrySound registry) (expression : Expr)
    (checked : checkExpression registry expression = true) : DeclaredType registry expression.info.ty := by
  cases expression with
  | node info kind =>
    change DeclaredType registry info.ty
    have valid := (expression_requirements_exact registry sound (.node info kind)).mp checked
    have member : Requirement.valueType info.ty ∈ requirements (.node info kind) := by
      cases kind <;> simp [requirements]
    exact valid _ member

theorem query_entity_declared (registry : Registry) (sound : RegistrySound registry) (query : Query)
    (checked : checkQuery registry query = true) : ∃ fields, registry.entities query.info.entity = some fields := by
  cases query with
  | node info kind =>
    change ∃ fields, registry.entities info.entity = some fields
    have valid := (query_requirements_exact registry sound (.node info kind)).mp checked
    have member : Requirement.entity info.entity ∈ queryRequirements (.node info kind) := by
      cases kind <;> simp [queryRequirements]
    exact valid _ member

theorem malformed_expression_rejected (registry : Registry) (sound : RegistrySound registry) :
    checkExpression registry Core038.EvaluationTyping.expression = false := by
  cases outcome : checkExpression registry Core038.EvaluationTyping.expression with
  | false => rfl
  | true =>
    have declared := root_type_declared registry sound _ outcome
    exact False.elim (malformed_not_declared registry declared)

/- The syntax containment relation below is independent of the collector. Each
   constructor names a real syntax edge; in particular, neither successful
   checking nor collector membership is a premise of containment. -/
inductive Vertex where
  | expression (value : Expr)
  | query (value : Query)

def vertexRequirements : Vertex → List Requirement
  | .expression value => requirements value
  | .query value => queryRequirements value

def checkVertex (registry : Registry) (vertex : Vertex) : Bool :=
  (vertexRequirements vertex).all (checkRequirement registry)

inductive Child : Vertex → Vertex → Prop where
  | derived (info : Info) (names : String × String) (target : List UInt8)
      (args : List String) (formals : List (String × Ty)) (order : Nat) (body : Expr) :
      Child (.expression body) (.expression (.node info (.derived names target args formals order body)))
  | comparisonLeft (info : Info) (op : CompareOp) (a b : Expr) :
      Child (.expression a) (.expression (.node info (.comparison op a b)))
  | comparisonRight (info : Info) (op : CompareOp) (a b : Expr) :
      Child (.expression b) (.expression (.node info (.comparison op a b)))
  | arithmeticLeft (info : Info) (op : ArithmeticOp) (a b : Expr) :
      Child (.expression a) (.expression (.node info (.arithmetic op a b)))
  | arithmeticRight (info : Info) (op : ArithmeticOp) (a b : Expr) :
      Child (.expression b) (.expression (.node info (.arithmetic op a b)))
  | allOf (info : Info) (operands : List Expr) (operand : Expr) (member : operand ∈ operands) :
      Child (.expression operand) (.expression (.node info (.allOf operands)))
  | anyOf (info : Info) (operands : List Expr) (operand : Expr) (member : operand ∈ operands) :
      Child (.expression operand) (.expression (.node info (.anyOf operands)))
  | negate (info : Info) (arg : Expr) :
      Child (.expression arg) (.expression (.node info (.negate arg)))
  | memberOf (info : Info) (arg : Expr) (values : List RawValue) :
      Child (.expression arg) (.expression (.node info (.memberOf arg values)))
  | isNone (info : Info) (arg : Expr) :
      Child (.expression arg) (.expression (.node info (.isNone arg)))
  | isSome (info : Info) (arg : Expr) :
      Child (.expression arg) (.expression (.node info (.isSome arg)))
  | someValue (info : Info) (arg : Expr) :
      Child (.expression arg) (.expression (.node info (.someValue arg)))
  | toDecimal (info : Info) (arg : Expr) :
      Child (.expression arg) (.expression (.node info (.toDecimal arg)))
  | wrap (info : Info) (arg : Expr) :
      Child (.expression arg) (.expression (.node info (.wrap arg)))
  | unwrap (info : Info) (arg : Expr) :
      Child (.expression arg) (.expression (.node info (.unwrap arg)))
  | rescale (info : Info) (arg : Expr) (rounding : Rounding) :
      Child (.expression arg) (.expression (.node info (.rescale arg rounding)))
  | existsValue (info : Info) (arg : Expr) :
      Child (.expression arg) (.expression (.node info (.existsValue arg)))
  | referenced (info : Info) (arg : Expr) :
      Child (.expression arg) (.expression (.node info (.referenced arg)))
  | strictUnwrap (info : Info) (arg : Expr) :
      Child (.expression arg) (.expression (.node info (.strictUnwrap arg)))
  | enumMap (info : Info) (arg : Expr) (mapping : List (String × String)) (strict : Bool) :
      Child (.expression arg) (.expression (.node info (.enumMap arg mapping strict)))
  | valueOrLeft (info : Info) (a b : Expr) :
      Child (.expression a) (.expression (.node info (.valueOr a b)))
  | valueOrRight (info : Info) (a b : Expr) :
      Child (.expression b) (.expression (.node info (.valueOr a b)))
  | count (info : Info) (query : Query) :
      Child (.query query) (.expression (.node info (.count query)))
  | foldQuery (info : Info) (op : FoldOp) (query : Query) (param : String) (body : Expr) :
      Child (.query query) (.expression (.node info (.fold op query param body)))
  | foldBody (info : Info) (op : FoldOp) (query : Query) (param : String) (body : Expr) :
      Child (.expression body) (.expression (.node info (.fold op query param body)))
  | whereBase (info : QueryInfo) (base : Query) (param : String) (body : Expr) :
      Child (.query base) (.query (.node info (.where base param body)))
  | whereBody (info : QueryInfo) (base : Query) (param : String) (body : Expr) :
      Child (.expression body) (.query (.node info (.where base param body)))
  | setLeft (info : QueryInfo) (op : Core038.Relational.SetOp) (a b : Query) :
      Child (.query a) (.query (.node info (.set op a b)))
  | setRight (info : QueryInfo) (op : Core038.Relational.SetOp) (a b : Query) :
      Child (.query b) (.query (.node info (.set op a b)))

theorem operand_requirement_member (operands : List Expr) (operand : Expr)
    (member : operand ∈ operands) (requirement : Requirement)
    (occurs : requirement ∈ requirements operand) :
    requirement ∈ operands.attach.flatMap (fun entry => requirements entry.val) :=
  List.mem_flatMap_of_mem (List.mem_attach operands ⟨operand, member⟩) occurs

theorem child_requirement_member (child parent : Vertex) (edge : Child child parent)
    (requirement : Requirement) (occurs : requirement ∈ vertexRequirements child) :
    requirement ∈ vertexRequirements parent := by
  cases edge with
  | allOf info operands operand member =>
    simp only [vertexRequirements, requirements]
    exact List.mem_cons_of_mem _ (operand_requirement_member operands operand member requirement occurs)
  | anyOf info operands operand member =>
    simp only [vertexRequirements, requirements]
    exact List.mem_cons_of_mem _ (operand_requirement_member operands operand member requirement occurs)
  | _ => simp_all [vertexRequirements, requirements, queryRequirements]

inductive Contained : Vertex → Vertex → Prop where
  | self (vertex : Vertex) : Contained vertex vertex
  | via {child middle parent : Vertex} (edge : Child child middle)
      (outer : Contained middle parent) : Contained child parent

theorem contained_requirement_member (child parent : Vertex) (contained : Contained child parent)
    (requirement : Requirement) (occurs : requirement ∈ vertexRequirements child) :
    requirement ∈ vertexRequirements parent := by
  induction contained with
  | self => exact occurs
  | via edge _ ih => exact ih (child_requirement_member _ _ edge requirement occurs)

theorem contained_checked (registry : Registry) (child parent : Vertex) (contained : Contained child parent)
    (checked : checkVertex registry parent = true) : checkVertex registry child = true := by
  rw [checkVertex, List.all_eq_true] at checked ⊢
  intro requirement occurs
  exact checked requirement (contained_requirement_member child parent contained requirement occurs)

theorem contained_type_declared (registry : Registry) (sound : RegistrySound registry)
    (expression : Expr) (parent : Vertex) (contained : Contained (.expression expression) parent)
    (checked : checkVertex registry parent = true) : DeclaredType registry expression.info.ty :=
  root_type_declared registry sound expression (contained_checked registry _ _ contained checked)

theorem contained_entity_declared (registry : Registry) (sound : RegistrySound registry)
    (query : Query) (parent : Vertex) (contained : Contained (.query query) parent)
    (checked : checkVertex registry parent = true) : ∃ fields, registry.entities query.info.entity = some fields :=
  query_entity_declared registry sound query (contained_checked registry _ _ contained checked)

theorem derived_formal_declared (registry : Registry) (sound : RegistrySound registry)
    (info : Info) (names : String × String) (target : List UInt8) (args : List String)
    (formals : List (String × Ty)) (order : Nat) (body : Expr) (formal : String × Ty)
    (member : formal ∈ formals)
    (checked : checkExpression registry (.node info (.derived names target args formals order body)) = true) :
    DeclaredType registry formal.2 := by
  have valid := (expression_requirements_exact registry sound _).mp checked
  apply valid (.valueType formal.2)
  simp only [requirements, List.mem_cons, List.mem_append]
  exact Or.inr (Or.inl (List.mem_map.mpr ⟨formal, member, rfl⟩))

namespace Checks
open Core038.AdmittedSchema

def registry : Registry := finalRegistry Core038.AdmittedSchema.Checks.hasher Core038.AdmittedSchema.Checks.enums Core038.AdmittedSchema.Checks.nominals Core038.AdmittedSchema.Checks.entities
def info : Info := ⟨.boolean, [], {}, "bool"⟩
def leaf : Expr := .node info (.literal (.boolean true))
def query : Query := .node { entity := "Target" } .select
def missingQuery : Query := .node { entity := "Missing" } .select
def malformedLeaf : Expr := .node { ty := .nominal Core038.EvaluationTyping.malformed } (.literal (.decimal 0))

-- These exercise metadata traversal only. They are not a claim that arbitrary
-- operator/argument combinations satisfy the independent typing judgment.
def expressionCases : List Expr := [
  leaf, .node info (.field "x" "f"), .node info (.parameter "x"),
  .node info (.derived ("d", "d") [] ["x"] [("x", .boolean)] 0 leaf),
  .node info (.comparison .eq leaf leaf), .node info (.arithmetic .add leaf leaf),
  .node info (.allOf [leaf]), .node info (.anyOf [leaf]), .node info (.negate leaf),
  .node info (.memberOf leaf []), .node info (.isNone leaf), .node info (.isSome leaf),
  .node info (.valueOr leaf leaf), .node info (.someValue leaf), .node info (.toDecimal leaf),
  .node info (.wrap leaf), .node info (.unwrap leaf), .node info (.rescale leaf .halfEven),
  .node info (.existsValue leaf), .node info (.referenced leaf), .node info (.count query),
  .node info (.fold .sum query "x" leaf), .node info (.strictUnwrap leaf),
  .node info (.enumMap leaf [] false)]

def queryCases : List Query := [query, .node { entity := "Target" } (.where query "x" leaf),
  .node { entity := "Target" } (.set .union query query)]

theorem every_expression_form_checked : expressionCases.length = 24 ∧
    expressionCases.all (checkExpression registry) = true := by
  simp [checkExpression, expressionCases, leaf, query, info, requirements, queryRequirements] <;> decide

theorem every_query_form_checked : queryCases.length = 3 ∧
    queryCases.all (checkQuery registry) = true := by
  simp [checkQuery, queryCases, leaf, query, info, requirements, queryRequirements] <;> decide

theorem malformed_nested_rejected :
    checkExpression registry (.node info (.arithmetic .add leaf malformedLeaf)) = false := by
  simp [checkExpression, leaf, malformedLeaf, info, requirements] <;> decide

theorem malformed_list_operand_rejected :
    checkExpression registry (.node info (.allOf [leaf, malformedLeaf])) = false := by
  simp [checkExpression, leaf, malformedLeaf, info, requirements] <;> decide

theorem malformed_formal_rejected :
    checkExpression registry (.node info (.derived ("d", "d") [] []
      [("x", .nominal Core038.EvaluationTyping.malformed)] 0 leaf)) = false := by
  simp [checkExpression, leaf, info, requirements] <;> decide

theorem missing_fold_query_rejected :
    checkExpression registry (.node info (.fold .sum missingQuery "x" leaf)) = false := by
  simp [checkExpression, leaf, missingQuery, info, requirements, queryRequirements] <;> decide

theorem malformed_where_body_rejected :
    checkQuery registry (.node { entity := "Target" } (.where query "x" malformedLeaf)) = false := by
  simp [checkQuery, query, malformedLeaf, requirements, queryRequirements] <;> decide

theorem missing_set_branch_rejected :
    checkQuery registry (.node { entity := "Target" } (.set .union query missingQuery)) = false := by
  simp [checkQuery, query, missingQuery, queryRequirements] <;> decide

theorem nested_option_rejected : checkType registry (.option (.option .boolean)) = false := by decide

theorem forged_nominal_rejected :
    checkType registry (.nominal ⟨"N", .decimal, ⟨false, true, false, false⟩, some 2,
      Core038.AdmittedSchema.Checks.zeros⟩) = false := by decide

theorem forged_enum_rejected :
    checkType registry (.enumeration ⟨"E", ["red"], Core038.AdmittedSchema.Checks.zeros⟩) = false := by decide

end Checks

end Core038.DeclaredExpressions
