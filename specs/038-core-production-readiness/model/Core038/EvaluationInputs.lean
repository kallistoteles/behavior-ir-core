import Core038.DeclaredExpressions

/- Input preservation for generic admitted evaluation. Premises describe input
   bindings and stored typed rows, never the desired evaluator output. Native
   maps, candidate acquisition and complete evaluator refinement remain P1/P2. -/
namespace Core038.EvaluationInputs
set_option warningAsError true
set_option autoImplicit false
set_option maxRecDepth 8192
open Core038.Values Core038.Expressions Core038.NormalizedTyping

abbrev RawRepresents (schema : Values.Context) (ty : Ty) (raw : RawValue) : Prop :=
  ∃ value, Represents schema ty raw value

theorem bound_values_models (schema : Values.Context) (formals : Scope) (env : Env)
    (bound : BoundValues schema formals env) : EnvironmentModels schema formals env := by
  induction formals generalizing env with
  | nil => intro name ty found; simp [lookup] at found
  | cons formal formals ih =>
    rcases formal with ⟨formal, formalTy⟩
    cases env with
    | nil => simp [BoundValues] at bound
    | cons entry env =>
      rcases entry with ⟨actual, raw⟩
      rcases bound with ⟨same, represented, tail⟩
      subst actual
      intro name ty found
      by_cases named : formal = name
      · subst name
        have sameTy : formalTy = ty := by simpa [lookup] using found
        subst ty
        obtain ⟨value, represents⟩ := represented
        exact ⟨raw, value, by simp [lookupEnv], represents⟩
      · have rest : lookup formals name = some ty := by simpa [lookup, named] using found
        obtain ⟨raw, value, foundRaw, represents⟩ := ih env tail name ty rest
        exact ⟨raw, value, by simpa [lookupEnv, named] using foundRaw, represents⟩

theorem argument_environment_models (schema : Values.Context) (scope formals : Scope)
    (actuals : List String) (env : Env) (models : EnvironmentModels schema scope env)
    (matched : argumentsMatch scope formals actuals = true) :
    ∃ inner, argumentEnv env formals actuals = .ok inner ∧ EnvironmentModels schema formals inner := by
  obtain ⟨inner, created, bound⟩ := argument_binding schema scope formals actuals env models matched
  exact ⟨inner, created, bound_values_models schema formals inner bound⟩

theorem fields_lookup_represents (schema : Values.Context) (fields : Fields) (declarations : Scope)
    (typed : FieldsTyped schema fields declarations) (name : String) (ty : Ty)
    (found : lookup declarations name = some ty) :
    ∃ raw value, lookupRawField (eraseFields fields) name = some raw ∧ Represents schema ty raw value := by
  cases typed with
  | nil => simp [lookup] at found
  | @cons key value rest fieldTy declarations valueTyped valueKind restTyped =>
    by_cases named : key = name
    · subst name
      have sameTy : fieldTy = ty := by simpa [lookup] using found
      subst ty
      exact ⟨erase value, value, by simp [eraseFields, lookupRawField], valueTyped, valueKind, rfl⟩
    · have restFound : lookup declarations name = some ty := by simpa [lookup, named] using found
      obtain ⟨raw, result, rawFound, represented⟩ := fields_lookup_represents schema rest declarations restTyped name ty restFound
      exact ⟨raw, result, by simpa [eraseFields, lookupRawField, named] using rawFound, represented⟩
termination_by declarations.length

theorem entity_field_represents (schema : Values.Context) (entity : String) (raw : RawValue)
    (represented : RawRepresents schema (.entity entity) raw) (declarations : Scope)
    (declared : schema entity = some declarations) (name : String) (ty : Ty)
    (found : lookup declarations name = some ty) :
    ∃ fields result value, raw = .entity fields ∧ lookupRawField fields name = some result ∧
      Represents schema ty result value := by
  obtain ⟨value, valid, kind, erased⟩ := represented
  cases value with
  | entity actual fields =>
    have same : actual = entity := Ty.entity.inj kind
    subst actual
    cases valid with
    | entity _ _ actualSchema actualDeclared _ typed =>
      have sameSchema : actualSchema = declarations := Option.some.inj (actualDeclared.symm.trans declared)
      subst actualSchema
      obtain ⟨result, value, readField, represents⟩ := fields_lookup_represents schema fields declarations typed name ty found
      exact ⟨eraseFields fields, result, value, erased.symm, readField, represents⟩
  | primitive p => cases p <;> simp [typeOf, primitiveType] at kind
  | _ => simp [typeOf] at kind

theorem field_input_represents (schema : Values.Context) (scope : Scope) (env : Env)
    (models : EnvironmentModels schema scope env) (param entity name : String) (declarations : Scope) (ty : Ty)
    (bound : lookup scope param = some (.entity entity)) (declared : schema entity = some declarations)
    (found : lookup declarations name = some ty) :
    ∃ raw value, field env param name = .ok raw ∧ Represents schema ty raw value := by
  obtain ⟨raw, value, readParam, represents⟩ := models param (.entity entity) bound
  obtain ⟨fields, result, value, rawKind, readField, represents⟩ :=
    entity_field_represents schema entity raw ⟨value, represents⟩ declarations declared name ty found
  exact ⟨result, value, by simp only [field, readParam, rawKind, Bind.bind, Except.bind, readField], represents⟩

def RowModels (schema : Values.Context) (row : References.Row) : Prop :=
  WellTyped schema (.entity row.key.entity row.fields)

def StateModels (schema : Values.Context) (state : References.State) : Prop :=
  ∀ row ∈ state.rows, RowModels schema row

theorem candidates_models (schema : Values.Context) (context : Expressions.Context) (query : Query)
    (models : StateModels schema (state context)) (row : References.Row)
    (member : row ∈ candidates context query) :
    RowModels schema row ∧ row.key.entity = query.info.entity := by
  have parts := List.mem_filter.mp member
  exact ⟨models row parts.1, by simpa using parts.2⟩

theorem find_name_filter {α : Type} (values : List (String × α)) (name : String)
    (keep : String × α → Bool) (preserved : ∀ entry, entry.1 = name → keep entry = true) :
    (values.filter keep).find? (fun entry => entry.1 == name) =
      values.find? (fun entry => entry.1 == name) := by
  rw [List.find?_filter]
  congr 1
  funext entry
  by_cases same : entry.1 = name
  · simp [same, preserved entry same]
  · simp [same]

theorem lookup_filter_current (scope : Scope) (param name : String) (different : name ≠ param)
    (notCurrent : name ≠ "$c") :
    lookup (scope.filter (fun pair => pair.1 != param && pair.1 != "$c")) name = lookup scope name := by
  unfold lookup
  rw [find_name_filter scope name _ (by intro entry same; simp [same, different, notCurrent])]

theorem lookupEnv_filter_current (env : Env) (name : String) (notCurrent : name ≠ "$c") :
    lookupEnv (env.filter (fun pair => pair.1 != "$c")) name = lookupEnv env name := by
  unfold lookupEnv
  rw [find_name_filter env name _ (by intro entry same; simp [same, notCurrent])]

theorem lookup_filter_param_absent (scope : Scope) (param : String) :
    lookup (scope.filter (fun pair => pair.1 != param && pair.1 != "$c")) param = none := by
  unfold lookup
  have absent : (scope.filter (fun pair => pair.1 != param && pair.1 != "$c")).find?
      (fun pair => pair.1 == param) = none := by
    apply List.find?_eq_none.mpr
    intro entry member named
    have kept := (List.mem_filter.mp member).2
    have same : entry.1 = param := by simpa using named
    simp [same] at kept
  rw [absent]
  rfl

theorem candidate_environment_models (schema : Values.Context) (scope : Scope)
    (context : Expressions.Context) (param : String) (row : References.Row)
    (models : EnvironmentModels schema scope context.env) (rowModel : RowModels schema row) :
    EnvironmentModels schema (candidateScope scope param row.key.entity) (candidateContext context row).env := by
  intro name ty found
  by_cases current : name = "$c"
  · subst name
    have sameTy : Ty.entity row.key.entity = ty := by simpa [candidateScope, lookup] using found
    subst ty
    exact ⟨.entity (eraseFields row.fields), .entity row.key.entity row.fields,
      by simp [candidateContext, lookupEnv], rowModel, rfl, rfl⟩
  · have fromFilter : lookup (scope.filter (fun pair => pair.1 != param && pair.1 != "$c")) name = some ty := by
      simpa [candidateScope, lookup, Ne.symm current] using found
    have notParam : name ≠ param := by
      intro same
      subst name
      rw [lookup_filter_param_absent] at fromFilter
      cases fromFilter
    rw [lookup_filter_current scope param name notParam current] at fromFilter
    obtain ⟨raw, value, readValue, represents⟩ := models name ty fromFilter
    have filtered := (lookupEnv_filter_current context.env name current).trans readValue
    exact ⟨raw, value, by simpa [candidateContext, lookupEnv, Ne.symm current] using filtered, represents⟩

theorem query_candidate_environment_models (schema : Values.Context) (scope : Scope)
    (context : Expressions.Context) (param : String) (query : Query) (row : References.Row)
    (models : EnvironmentModels schema scope context.env) (rows : StateModels schema (state context))
    (member : row ∈ candidates context query) :
    EnvironmentModels schema (candidateScope scope param query.info.entity) (candidateContext context row).env := by
  obtain ⟨valid, entity⟩ := candidates_models schema context query rows row member
  have bound := candidate_environment_models schema scope context param row models valid
  simpa [entity] using bound

theorem parameter_evaluation_represents (program : Program) (scope : Scope) (flags : Flags)
    (context : Expressions.Context) (info : Info) (name : String)
    (models : EnvironmentModels program.entities scope context.env)
    (typed : Typed program scope flags (.node info (.parameter name))) :
    ∃ raw value, (evaluate context .normal (.node info (.parameter name))).outcome = .ok raw ∧
      Represents program.entities info.ty raw value := by
  obtain ⟨raw, value, readValue, represents⟩ := models name info.ty
    (parameter_annotation program scope flags info name typed)
  exact ⟨raw, value, by simp [evaluate, finish, capture, causeChecked, readValue,
    Sequencing.bind, Sequencing.pure], represents⟩

theorem field_evaluation_represents (schema : Values.Context) (scope : Scope)
    (context : Expressions.Context) (info : Info) (param entity name : String) (declarations : Scope)
    (models : EnvironmentModels schema scope context.env)
    (bound : lookup scope param = some (.entity entity)) (declared : schema entity = some declarations)
    (found : lookup declarations name = some info.ty) :
    ∃ raw value, (evaluate context .normal (.node info (.field param name))).outcome = .ok raw ∧
      Represents schema info.ty raw value := by
  obtain ⟨raw, value, readValue, represents⟩ :=
    field_input_represents schema scope context.env models param entity name declarations info.ty bound declared found
  exact ⟨raw, value, by simp [evaluate, finish, capture, causeChecked, readValue,
    Sequencing.bind, Sequencing.pure], represents⟩

theorem literal_evaluation_represents (program : Program) (scope : Scope) (flags : Flags)
    (context : Expressions.Context) (info : Info) (raw : RawValue)
    (typed : Typed program scope flags (.node info (.literal raw))) :
    ∃ value, (evaluate context .normal (.node info (.literal raw))).outcome = .ok raw ∧
      Represents program.entities info.ty raw value := by
  have represented : RawRepresents program.entities info.ty raw := by
    cases typed with
    | node _ _ _ kind =>
      cases kind
      case literal => exact ⟨_, by assumption⟩
      case operation => simp_all [shape]
  obtain ⟨value, represents⟩ := represented
  exact ⟨value, by simp [evaluate, finish, capture, Sequencing.pure], represents⟩

namespace Checks

def schema : Values.Context := fun name =>
  if name = "Box" then some [("n", .integer), ("flag", .boolean)] else none

def fields (n : Int) : Fields := .cons "n" (.primitive (.integer n))
  (.cons "flag" (.primitive (.boolean true)) .nil)
def row (n : Int) : References.Row := ⟨⟨"Box", "id"⟩, fields n⟩
def scope : Scope := [("$c", .entity "Box"), ("outside", .integer), ("x", .entity "Box")]
def env : Env := [("$c", .entity (eraseFields (fields 1))), ("outside", .integer 9),
  ("x", .entity (eraseFields (fields 7)))]
def context : Expressions.Context := {before := ⟨[row 7], []⟩, env := env}
def query : Query := .node {entity := "Box"} .select
def info : Info := {ty := .integer, display := "Int"}

theorem row_models (n : Int) (valid : IntValid n) : RowModels schema (row n) := by
  apply WellTyped.entity "Box" (fields n) [("n", .integer), ("flag", .boolean)] (by simp [schema]) (by decide)
  exact FieldsTyped.cons (WellTyped.primitive (.integer n) valid) rfl
    (FieldsTyped.cons (WellTyped.primitive (.boolean true) (by trivial)) rfl FieldsTyped.nil)

theorem environment_models : EnvironmentModels schema scope env := by
  apply bound_values_models
  refine ⟨rfl, ⟨.entity "Box" (fields 1), row_models 1 (by decide), rfl, rfl⟩,
    rfl, ⟨.primitive (.integer 9), WellTyped.primitive (.integer 9) (by change IntValid 9; decide), rfl, rfl⟩,
    rfl, ⟨.entity "Box" (fields 7), row_models 7 (by decide), rfl, rfl⟩, trivial⟩

theorem repeated_actuals_bound :
    argumentEnv env [("first", .integer), ("second", .integer)] ["outside", "outside"] =
      .ok [("first", .integer 9), ("second", .integer 9)] := by decide

theorem missing_actual_rejected :
    argumentEnv env [("first", .integer), ("second", .integer)] ["outside"] = .error .illTyped := by decide

theorem wrong_actual_type_rejected :
    argumentsMatch scope [("first", .boolean)] ["outside"] = false := by decide

theorem candidate_models :
    EnvironmentModels schema (candidateScope scope "x" "Box") (candidateContext context (row 7)).env :=
  candidate_environment_models schema scope context "x" (row 7) environment_models (row_models 7 (by decide))

theorem candidate_scope_hides_parameter : lookup (candidateScope scope "x" "Box") "x" = none := by decide

theorem unrelated_parameter_retained :
    lookupEnv (candidateContext context (row 7)).env "outside" = .ok (.integer 9) := by decide

theorem current_field_exact : field (candidateContext context (row 7)).env "$c" "n" = .ok (.integer 7) := by decide

theorem stale_field_distinct : field env "$c" "n" = .ok (.integer 1) ∧
    field (candidateContext context (row 7)).env "$c" "n" ≠ .ok (.integer 1) := by decide

theorem candidate_field_evaluation_exact :
    (evaluate (candidateContext context (row 7)) .normal (.node info (.field "$c" "n"))).outcome =
      .ok (.integer 7) := by
  simp [evaluate, finish, capture, Sequencing.bind, Sequencing.pure, causeChecked,
    candidateContext, context, env, row, fields, info, field, lookupEnv, eraseFields, erase,
    erasePrimitive, lookupRawField, Bind.bind, Except.bind]

theorem malformed_environment_rejected :
    ¬ EnvironmentModels schema [("x", .entity "Box")] [("x", .integer 3)] := by
  intro models
  obtain ⟨raw, value, found, _⟩ := field_input_represents schema [("x", .entity "Box")]
    [("x", .integer 3)] models "x" "Box" "n" [("n", .integer), ("flag", .boolean)] .integer
    (by decide) (by decide) (by decide)
  simp [field, lookupEnv, Bind.bind, Except.bind] at found

end Checks

end Core038.EvaluationInputs
