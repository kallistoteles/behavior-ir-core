import Core038.EvaluationInputs

/- Effectful query semantics and input preservation. The relational judgments
   enumerate positive/negative decisions, eager set operands, first errors and
   exactly performed events. Predicate denotations are explicit inputs; native
   predicate/expression refinement and complete Core Safety remain separate. -/
namespace Core038.QueryEvaluation
set_option warningAsError true
set_option autoImplicit false
set_option maxRecDepth 8192
open Core038.Sequencing

abbrev Q (ε event α : Type) := Core038.Relational.Query ε event α
variable {ε event α : Type}

inductive Decides : Q ε event α → α → Except ε Bool → List event → Prop where
  | select (candidate : α) : Decides .select candidate (.ok true) []
  | whereError (base : Q ε event α) (predicate : α → Evaluation ε event Bool)
      (candidate : α) (error : ε) (events : List event)
      (first : Decides base candidate (.error error) events) :
      Decides (.where base predicate) candidate (.error error) events
  | whereSkip (base : Q ε event α) (predicate : α → Evaluation ε event Bool)
      (candidate : α) (events : List event) (first : Decides base candidate (.ok false) events) :
      Decides (.where base predicate) candidate (.ok false) events
  | whereStep (base : Q ε event α) (predicate : α → Evaluation ε event Bool)
      (candidate : α) (before : List event) (outcome : Except ε Bool) (after : List event)
      (first : Decides base candidate (.ok true) before)
      (second : predicate candidate = ⟨outcome, after⟩) :
      Decides (.where base predicate) candidate outcome (before ++ after)
  | setLeftError (op : Core038.Relational.SetOp) (a b : Q ε event α)
      (candidate : α) (error : ε) (events : List event)
      (first : Decides a candidate (.error error) events) :
      Decides (.set op a b) candidate (.error error) events
  | setRightError (op : Core038.Relational.SetOp) (a b : Q ε event α)
      (candidate : α) (left : Bool) (error : ε) (before after : List event)
      (first : Decides a candidate (.ok left) before) (second : Decides b candidate (.error error) after) :
      Decides (.set op a b) candidate (.error error) (before ++ after)
  | setValues (op : Core038.Relational.SetOp) (a b : Q ε event α)
      (candidate : α) (left right : Bool) (before after : List event)
      (first : Decides a candidate (.ok left) before) (second : Decides b candidate (.ok right) after) :
      Decides (.set op a b) candidate (.ok (Core038.Relational.setBoolean op left right)) (before ++ after)

theorem decides_sound (query : Q ε event α) (candidate : α) (outcome : Except ε Bool) (events : List event)
    (trace : Decides query candidate outcome events) :
    Core038.Relational.accepts query candidate = ⟨outcome, events⟩ := by
  induction trace <;> simp_all [Core038.Relational.accepts, Sequencing.bind, Sequencing.pure]

theorem decides_evaluation (query : Q ε event α) (candidate : α) :
    Decides query candidate (Core038.Relational.accepts query candidate).outcome
      (Core038.Relational.accepts query candidate).events := by
  induction query with
  | select => exact Decides.select candidate
  | «where» base predicate ih =>
    cases first : Core038.Relational.accepts base candidate with
    | mk outcome before =>
      have baseTrace : Decides base candidate outcome before := by simpa [first] using ih
      cases outcome with
      | error error =>
        simpa [Core038.Relational.accepts, first, Sequencing.bind] using
          Decides.whereError base predicate candidate error before baseTrace
      | ok included =>
        cases included with
        | false =>
          simpa [Core038.Relational.accepts, first, Sequencing.bind, Sequencing.pure] using
            Decides.whereSkip base predicate candidate before baseTrace
        | true =>
          cases second : predicate candidate with
          | mk outcome after =>
            simpa [Core038.Relational.accepts, first, Sequencing.bind, second] using
              Decides.whereStep base predicate candidate before outcome after baseTrace second
  | set op a b leftIH rightIH =>
    cases first : Core038.Relational.accepts a candidate with
    | mk outcome before =>
      have leftTrace : Decides a candidate outcome before := by simpa [first] using leftIH
      cases outcome with
      | error error =>
        simpa [Core038.Relational.accepts, first, Sequencing.bind] using
          Decides.setLeftError op a b candidate error before leftTrace
      | ok left =>
        cases second : Core038.Relational.accepts b candidate with
        | mk outcome after =>
          have rightTrace : Decides b candidate outcome after := by simpa [second] using rightIH
          cases outcome with
          | error error =>
            simpa [Core038.Relational.accepts, first, second, Sequencing.bind] using
              Decides.setRightError op a b candidate left error before after leftTrace rightTrace
          | ok right =>
            simpa [Core038.Relational.accepts, first, second, Sequencing.bind, Sequencing.pure] using
              Decides.setValues op a b candidate left right before after leftTrace rightTrace

theorem decides_exact (query : Q ε event α) (candidate : α) (outcome : Except ε Bool) (events : List event) :
    Decides query candidate outcome events ↔ Core038.Relational.accepts query candidate = ⟨outcome, events⟩ := by
  constructor
  · exact decides_sound query candidate outcome events
  · intro evaluated
    simpa [evaluated] using decides_evaluation query candidate

inductive MemberRun (query : Q ε event α) : List α → Except ε (List α) → List event → Prop where
  | empty : MemberRun query [] (.ok []) []
  | headError (candidate : α) (rest : List α) (error : ε) (events : List event)
      (first : Decides query candidate (.error error) events) :
      MemberRun query (candidate :: rest) (.error error) events
  | keepOk (candidate : α) (rest selected : List α) (before after : List event)
      (first : Decides query candidate (.ok true) before) (later : MemberRun query rest (.ok selected) after) :
      MemberRun query (candidate :: rest) (.ok (candidate :: selected)) (before ++ after)
  | keepError (candidate : α) (rest : List α) (error : ε) (before after : List event)
      (first : Decides query candidate (.ok true) before) (later : MemberRun query rest (.error error) after) :
      MemberRun query (candidate :: rest) (.error error) (before ++ after)
  | dropOk (candidate : α) (rest selected : List α) (before after : List event)
      (first : Decides query candidate (.ok false) before) (later : MemberRun query rest (.ok selected) after) :
      MemberRun query (candidate :: rest) (.ok selected) (before ++ after)
  | dropError (candidate : α) (rest : List α) (error : ε) (before after : List event)
      (first : Decides query candidate (.ok false) before) (later : MemberRun query rest (.error error) after) :
      MemberRun query (candidate :: rest) (.error error) (before ++ after)

theorem member_run_sound (query : Q ε event α) (candidates : List α)
    (outcome : Except ε (List α)) (events : List event) (trace : MemberRun query candidates outcome events) :
    Core038.Relational.members query candidates = ⟨outcome, events⟩ := by
  induction trace with
  | empty => rfl
  | headError candidate rest error events first =>
    have head := decides_sound query candidate (.error error) events first
    simp [Core038.Relational.members, head, Sequencing.bind]
  | keepOk candidate rest selected before after first _ ih =>
    have head := decides_sound query candidate (.ok true) before first
    simp [Core038.Relational.members, head, ih, Sequencing.bind, Sequencing.pure]
  | keepError candidate rest error before after first _ ih =>
    have head := decides_sound query candidate (.ok true) before first
    simp [Core038.Relational.members, head, ih, Sequencing.bind]
  | dropOk candidate rest selected before after first _ ih =>
    have head := decides_sound query candidate (.ok false) before first
    simp [Core038.Relational.members, head, ih, Sequencing.bind, Sequencing.pure]
  | dropError candidate rest error before after first _ ih =>
    have head := decides_sound query candidate (.ok false) before first
    simp [Core038.Relational.members, head, ih, Sequencing.bind]

theorem member_run_evaluation (query : Q ε event α) (candidates : List α) :
    MemberRun query candidates (Core038.Relational.members query candidates).outcome
      (Core038.Relational.members query candidates).events := by
  induction candidates with
  | nil => exact MemberRun.empty
  | cons candidate rest ih =>
    cases first : Core038.Relational.accepts query candidate with
    | mk outcome before =>
      have headTrace : Decides query candidate outcome before := by
        simpa [first] using decides_evaluation query candidate
      cases outcome with
      | error error =>
        simpa [Core038.Relational.members, first, Sequencing.bind] using
          MemberRun.headError candidate rest error before headTrace
      | ok included =>
        cases second : Core038.Relational.members query rest with
        | mk outcome after =>
          have tailTrace : MemberRun query rest outcome after := by simpa [second] using ih
          cases outcome with
          | error error =>
            cases included with
            | false =>
              simpa [Core038.Relational.members, first, second, Sequencing.bind] using
                MemberRun.dropError candidate rest error before after headTrace tailTrace
            | true =>
              simpa [Core038.Relational.members, first, second, Sequencing.bind] using
                MemberRun.keepError candidate rest error before after headTrace tailTrace
          | ok selected =>
            cases included with
            | false =>
              simpa [Core038.Relational.members, first, second, Sequencing.bind, Sequencing.pure] using
                MemberRun.dropOk candidate rest selected before after headTrace tailTrace
            | true =>
              simpa [Core038.Relational.members, first, second, Sequencing.bind, Sequencing.pure] using
                MemberRun.keepOk candidate rest selected before after headTrace tailTrace

theorem member_run_exact (query : Q ε event α) (candidates : List α)
    (outcome : Except ε (List α)) (events : List event) :
    MemberRun query candidates outcome events ↔ Core038.Relational.members query candidates = ⟨outcome, events⟩ := by
  constructor
  · exact member_run_sound query candidates outcome events
  · intro evaluated
    simpa [evaluated] using member_run_evaluation query candidates

theorem member_run_success_sublist (query : Q ε event α) (candidates : List α)
    (outcome : Except ε (List α)) (events : List event) (trace : MemberRun query candidates outcome events) :
    ∀ selected, outcome = .ok selected → selected.Sublist candidates := by
  induction trace with
  | empty => intro selected same; cases same; exact List.Sublist.slnil
  | headError => intro selected same; cases same
  | keepOk candidate _ selected _ _ _ _ ih =>
    intro output same
    cases same
    exact List.Sublist.cons_cons candidate (ih selected rfl)
  | keepError => intro selected same; cases same
  | dropOk candidate _ selected _ _ _ _ ih =>
    intro output same
    cases same
    exact List.Sublist.cons candidate (ih selected rfl)
  | dropError => intro selected same; cases same

theorem members_success_sublist (query : Q ε event α) (candidates selected : List α) (events : List event)
    (evaluated : Core038.Relational.members query candidates = ⟨.ok selected, events⟩) : selected.Sublist candidates :=
  member_run_success_sublist query candidates (.ok selected) events
    ((member_run_exact query candidates (.ok selected) events).mpr evaluated) selected rfl

open Core038.Values Core038.Expressions Core038.NormalizedTyping Core038.EvaluationInputs

theorem query_members_models (schema : Values.Context) (context : Expressions.Context) (query : Expressions.Query)
    (models : StateModels schema (state context)) (selected : List References.Row) (events : List Expressions.Event)
    (evaluated : Core038.Relational.members (compileQuery context query) (candidates context query) = ⟨.ok selected, events⟩)
    (row : References.Row) (member : row ∈ selected) :
    RowModels schema row ∧ row.key.entity = query.info.entity := by
  have sublist := members_success_sublist (compileQuery context query) (candidates context query) selected events evaluated
  exact candidates_models schema context query models row (sublist.subset member)

theorem selected_candidate_environment_models (schema : Values.Context) (scope : Scope)
    (context : Expressions.Context) (param : String) (query : Expressions.Query)
    (models : EnvironmentModels schema scope context.env) (rows : StateModels schema (state context))
    (selected : List References.Row) (events : List Expressions.Event)
    (evaluated : Core038.Relational.members (compileQuery context query) (candidates context query) = ⟨.ok selected, events⟩)
    (row : References.Row) (member : row ∈ selected) :
    EnvironmentModels schema (candidateScope scope param query.info.entity) (candidateContext context row).env := by
  obtain ⟨valid, entity⟩ := query_members_models schema context query rows selected events evaluated row member
  have bound := candidate_environment_models schema scope context param row models valid
  simpa [entity] using bound

/- This translation judgment follows source IR constructors, including the
   body phase policy, independently of compileQuery's chosen output. -/
def predicateContext (context : Expressions.Context) (row : References.Row) : Expressions.Context :=
  {candidateContext context row with phase := if context.current then context.phase else .before}

def bodyPredicate (context : Expressions.Context) (body : Expr) (row : References.Row) : Expressions.E Bool :=
  Sequencing.bind (evaluate (predicateContext context row) .normal body) (fun value =>
    causeChecked (predicateContext context row) body.info (boolean value))

inductive Compiles (context : Expressions.Context) : Expressions.Query → Q Expressions.Error Expressions.Event References.Row → Prop where
  | select (info : QueryInfo) : Compiles context (.node info .select) .select
  | whereBody (info : QueryInfo) (base : Expressions.Query) (param : String) (body : Expr)
      (physical : Q Expressions.Error Expressions.Event References.Row) (compiled : Compiles context base physical) :
      Compiles context (.node info (.where base param body)) (.where physical (bodyPredicate context body))
  | set (info : QueryInfo) (op : Core038.Relational.SetOp) (a b : Expressions.Query)
      (left right : Q Expressions.Error Expressions.Event References.Row)
      (leftCompiled : Compiles context a left) (rightCompiled : Compiles context b right) :
      Compiles context (.node info (.set op a b)) (.set op left right)

theorem compilation_sound (context : Expressions.Context) (query : Expressions.Query)
    (physical : Q Expressions.Error Expressions.Event References.Row) (compiled : Compiles context query physical) :
    physical = compileQuery context query := by
  induction compiled with
  | select info => simp only [compileQuery]
  | whereBody info base param body physical _ ih =>
    simp only [compileQuery, ← ih]
    rfl
  | set info op a b left right _ _ leftIH rightIH =>
    simp only [compileQuery, ← leftIH, ← rightIH]

theorem compilation_complete (context : Expressions.Context) (query : Expressions.Query) :
    Compiles context query (compileQuery context query) := by
  cases query with
  | node info kind =>
    cases kind with
    | select => simpa only [compileQuery] using Compiles.select (context := context) info
    | «where» base param body =>
      have child := compilation_complete context base
      have built := Compiles.whereBody info base param body (compileQuery context base) child
      rw [← compilation_sound context _ _ built]
      exact built
    | set op a b =>
      have built := Compiles.set info op a b (compileQuery context a) (compileQuery context b)
        (compilation_complete context a) (compilation_complete context b)
      simpa only [compileQuery] using built
termination_by sizeOf query

def SourceDecision (context : Expressions.Context) (query : Expressions.Query) (row : References.Row)
    (outcome : Except Expressions.Error Bool) (events : List Expressions.Event) : Prop :=
  ∃ physical, Compiles context query physical ∧ Decides physical row outcome events

def SourceMembers (context : Expressions.Context) (query : Expressions.Query) (rows : List References.Row)
    (outcome : Except Expressions.Error (List References.Row)) (events : List Expressions.Event) : Prop :=
  ∃ physical, Compiles context query physical ∧ MemberRun physical rows outcome events

theorem source_decision_exact (context : Expressions.Context) (query : Expressions.Query) (row : References.Row)
    (outcome : Except Expressions.Error Bool) (events : List Expressions.Event) :
    SourceDecision context query row outcome events ↔
      Core038.Relational.accepts (compileQuery context query) row = ⟨outcome, events⟩ := by
  constructor
  · rintro ⟨physical, compiled, trace⟩
    have same := compilation_sound context query physical compiled
    subst physical
    exact decides_sound _ _ _ _ trace
  · intro evaluated
    exact ⟨_, compilation_complete context query, (decides_exact _ _ _ _).mpr evaluated⟩

theorem source_members_exact (context : Expressions.Context) (query : Expressions.Query) (rows : List References.Row)
    (outcome : Except Expressions.Error (List References.Row)) (events : List Expressions.Event) :
    SourceMembers context query rows outcome events ↔
      Core038.Relational.members (compileQuery context query) rows = ⟨outcome, events⟩ := by
  constructor
  · rintro ⟨physical, compiled, trace⟩
    have same := compilation_sound context query physical compiled
    subst physical
    exact member_run_sound _ _ _ _ trace
  · intro evaluated
    exact ⟨_, compilation_complete context query, (member_run_exact _ _ _ _).mpr evaluated⟩

theorem count_evaluation_represents (program : Program) (scope : Scope) (flags : Flags)
    (context : Expressions.Context) (info : Info) (query : Expressions.Query) (raw : RawValue)
    (typed : Typed program scope flags (.node info (.count query)))
    (evaluated : (evaluate context .normal (.node info (.count query))).outcome = .ok raw) :
    RawRepresents program.entities info.ty raw := by
  have annotation := (count_annotation program scope flags info query typed).1
  cases selected : Core038.Relational.members (compileQuery context query) (candidates context query) with
  | mk outcome events =>
    cases outcome with
    | error error =>
      simp [evaluate, capture, finish, selected, Sequencing.bind] at evaluated
    | ok rows =>
      by_cases valid : IntValid (rows.length : Int)
      · have same : RawValue.integer (rows.length : Int) = raw := by
          simpa [evaluate, capture, finish, selected, Sequencing.bind, Sequencing.pure, valid] using evaluated
        subst raw
        exact ⟨.primitive (.integer (rows.length : Int)), WellTyped.primitive _ valid, annotation.symm, rfl⟩
      · simp [evaluate, capture, finish, selected, Sequencing.bind, Expressions.failure, valid] at evaluated

def IsBooleanFold (op : FoldOp) : Prop := op = .any ∨ op = .all ∨ op = .unique

def booleanFold (context : Expressions.Context) (op : FoldOp) (body : Expr) (rows : List References.Row) : Expressions.E Bool :=
  let per := fun row => evaluate (candidateContext context row) .normal body
  let asBool := fun row => Sequencing.bind (per row) (fun value => causeChecked context body.info (boolean value))
  match op with
  | .any => Core038.Relational.anyAll true asBool rows
  | .all => Core038.Relational.anyAll false asBool rows
  | .unique => Core038.Relational.unique per rows
  | _ => Expressions.failure context body.info .illTyped

theorem boolean_fold_evaluation_exact (context : Expressions.Context) (info : Info)
    (op : FoldOp) (query : Expressions.Query) (param : String) (body : Expr) (allowed : IsBooleanFold op) :
    evaluate context .normal (.node info (.fold op query param body)) =
      capture context info .normal (Sequencing.bind
        (Core038.Relational.members (compileQuery context query) (candidates context query)) (fun rows =>
          Sequencing.bind (booleanFold context op body rows) (fun value => Sequencing.pure (.boolean value)))) := by
  rcases allowed with rfl | rfl | rfl <;> simp only [evaluate, finish, booleanFold]

theorem capture_outcome (context : Expressions.Context) (info : Info) (mode : Mode) (result : Expressions.E (Result mode)) :
    (capture context info mode result).outcome = result.outcome := by
  cases result with
  | mk outcome events => cases outcome <;> rfl

theorem mapped_boolean_represents (schema : Values.Context) (result : Expressions.E Bool) (raw : RawValue)
    (evaluated : (Sequencing.bind result (fun value => Sequencing.pure (.boolean value))).outcome = .ok raw) :
    RawRepresents schema .boolean raw := by
  cases result with
  | mk outcome events =>
    cases outcome with
    | error error => simp [Sequencing.bind] at evaluated
    | ok value =>
      have same : RawValue.boolean value = raw := by simpa [Sequencing.bind, Sequencing.pure] using evaluated
      subst raw
      exact ⟨.primitive (.boolean value), WellTyped.primitive _ (by trivial), rfl, rfl⟩

theorem boolean_fold_annotation (program : Program) (scope : Scope) (flags : Flags) (info : Info)
    (op : FoldOp) (query : Expressions.Query) (param : String) (body : Expr)
    (typed : Typed program scope flags (.node info (.fold op query param body))) (allowed : IsBooleanFold op) :
    info.ty = .boolean := by
  have annotation : foldType op body.info.ty = some info.ty := by
    cases typed with
    | node _ _ _ kind =>
      cases kind
      case fold => assumption
      case operation => simp_all [shape]
  rcases allowed with rfl | rfl | rfl
  · simp only [foldType] at annotation
    split at annotation <;> simp_all
  · simp only [foldType] at annotation
    split at annotation <;> simp_all
  · simpa only [foldType, Option.some.injEq] using annotation.symm

theorem boolean_fold_evaluation_represents (program : Program) (scope : Scope) (flags : Flags)
    (context : Expressions.Context) (info : Info) (op : FoldOp) (query : Expressions.Query)
    (param : String) (body : Expr) (raw : RawValue)
    (typed : Typed program scope flags (.node info (.fold op query param body))) (allowed : IsBooleanFold op)
    (evaluated : (evaluate context .normal (.node info (.fold op query param body))).outcome = .ok raw) :
    RawRepresents program.entities info.ty raw := by
  rw [boolean_fold_annotation program scope flags info op query param body typed allowed]
  rw [boolean_fold_evaluation_exact context info op query param body allowed, capture_outcome] at evaluated
  cases selected : Core038.Relational.members (compileQuery context query) (candidates context query) with
  | mk outcome events =>
    cases outcome with
    | error error => simp [selected, Sequencing.bind] at evaluated
    | ok rows =>
      apply mapped_boolean_represents program.entities (booleanFold context op body rows) raw
      simpa only [selected, Sequencing.bind] using evaluated

namespace Checks

abbrev AbstractQuery := Q String Int Int

def excludingOne : AbstractQuery := .where .select (fun value => ⟨.ok (value != 1), [value]⟩)
def errorAtTwo : AbstractQuery := .where .select (fun value =>
  if value = 2 then ⟨.error "bad", [value]⟩ else ⟨.ok (decide (value > 0)), [value]⟩)
def failingRight : AbstractQuery := .where .select (fun value => ⟨.error "right", [value]⟩)
def skippedWhere : AbstractQuery := .where
  (.where .select (fun value => ⟨.ok false, [value]⟩)) (fun _ => ⟨.error "unperformed", [99]⟩)

theorem ordered_duplicates_and_negative_events :
    Core038.Relational.members excludingOne [3, 1, 3, 2] = ⟨.ok [3, 3, 2], [3, 1, 3, 2]⟩ := by rfl

theorem error_retains_exact_prefix :
    Core038.Relational.members errorAtTwo [1, 0, 2, 3] = ⟨.error "bad", [1, 0, 2]⟩ := by rfl

theorem union_right_error_is_observed :
    Core038.Relational.accepts (.set .union .select failingRight) 4 = ⟨.error "right", [4]⟩ := by rfl

theorem where_false_skips_predicate :
    Core038.Relational.accepts skippedWhere 4 = ⟨.ok false, [4]⟩ := by rfl

theorem intersection_and_difference_exact :
    Core038.Relational.members (.set .intersection .select excludingOne) [1, 2] = ⟨.ok [2], [1, 2]⟩ ∧
    Core038.Relational.members (.set .difference .select excludingOne) [1, 2] = ⟨.ok [1], [1, 2]⟩ := by constructor <;> rfl

def context : Expressions.Context := Core038.EvaluationInputs.Checks.context
def query : Expressions.Query := Core038.EvaluationInputs.Checks.query
def countInfo : Info := {ty := .integer, display := "count"}
def boolInfo : Info := {ty := .boolean, display := "flag"}
def differenceQuery : Expressions.Query := .node {entity := "Box"} (.set .difference query query)
def falseBody : Expr := .node boolInfo (.literal (.boolean false))
def filteredQuery : Expressions.Query := .node {entity := "Box"} (.where query "x" falseBody)
def legacyContext : Expressions.Context :=
  {context with
    current := false
    phase := Phase.after
    «after» := ⟨[Core038.EvaluationInputs.Checks.row 7], []⟩}

theorem difference_count_exact :
    (evaluate context .normal (.node countInfo (.count differenceQuery))).outcome = .ok (.integer 0) := by
  simp [evaluate, compileQuery, Expressions.Query.info, context, query, differenceQuery, Core038.EvaluationInputs.Checks.context,
    Core038.EvaluationInputs.Checks.query, Core038.EvaluationInputs.Checks.row,
    capture, finish, candidates, state, Sequencing.bind, Sequencing.pure,
    Core038.Relational.members, Core038.Relational.accepts, Core038.Relational.setBoolean]
  decide

theorem legacy_predicate_events_exact :
    (evaluate legacyContext .normal (.node countInfo (.count filteredQuery))).events =
      [.computed boolInfo .before .normal (.boolean false), .computed countInfo .after .normal (.integer 0)] := by
  simp [evaluate, compileQuery, Expressions.Query.info, legacyContext, context, query, filteredQuery, falseBody,
    Core038.EvaluationInputs.Checks.context, Core038.EvaluationInputs.Checks.query, Core038.EvaluationInputs.Checks.row,
    capture, finish, candidates, state, Sequencing.bind, Sequencing.pure, causeChecked, boolean,
    Core038.Relational.members, Core038.Relational.accepts, resultValue]
  decide

def falseRow : References.Row := ⟨⟨"Box", "first"⟩,
  .cons "n" (.primitive (.integer 1)) (.cons "flag" (.primitive (.boolean false)) .nil)⟩
def mixedContext : Expressions.Context := {context with before := ⟨[falseRow, Core038.EvaluationInputs.Checks.row 7], []⟩}
def flagBody : Expr := .node boolInfo (.field "$c" "flag")
def constantBody : Expr := .node boolInfo (.literal (.boolean true))

theorem boolean_folds_exact :
    (evaluate mixedContext .normal (.node boolInfo (.fold .any query "x" flagBody))).outcome = .ok (.boolean true) ∧
    (evaluate mixedContext .normal (.node boolInfo (.fold .all query "x" flagBody))).outcome = .ok (.boolean false) ∧
    (evaluate mixedContext .normal (.node boolInfo (.fold .unique query "x" constantBody))).outcome = .ok (.boolean false) := by
  simp [evaluate, compileQuery, Expressions.Query.info, mixedContext, context, query, flagBody, constantBody, falseRow,
    Core038.EvaluationInputs.Checks.context, Core038.EvaluationInputs.Checks.query, Core038.EvaluationInputs.Checks.row,
    Core038.EvaluationInputs.Checks.fields, capture, finish, candidates, state, Sequencing.bind, Sequencing.pure,
    causeChecked, boolean, candidateContext, field, lookupEnv, lookupRawField, eraseFields, erase, erasePrimitive,
    Bind.bind, Except.bind, Core038.Relational.members, Core038.Relational.accepts,
    Core038.Relational.anyAll, Core038.Relational.unique, Core038.Relational.uniqueFrom]

def program : Program := ⟨Core038.EvaluationInputs.Checks.schema, fun _ => none⟩

theorem difference_count_typed : Typed program [] {} (.node countInfo (.count differenceQuery)) := by
  refine Typed.node countInfo (.count differenceQuery) (by rfl) ?_
  refine KindTyped.count countInfo differenceQuery ?_ (by rfl) (by rfl)
  refine QueryTyped.set {entity := "Box"} .difference query query ?_ ?_ (by rfl) (by rfl)
  all_goals exact QueryTyped.select {entity := "Box"} [("n", .integer), ("flag", .boolean)] (by rfl)

theorem boolean_folds_typed (op : FoldOp) (allowed : IsBooleanFold op) :
    Typed program [] {} (.node boolInfo (.fold op query "x" flagBody)) := by
  refine Typed.node boolInfo (.fold op query "x" flagBody) (by rfl) ?_
  refine KindTyped.fold boolInfo op query "x" flagBody ?_ (by rfl) ?_ ?_
  · exact QueryTyped.select {entity := "Box"} [("n", .integer), ("flag", .boolean)] (by rfl)
  · refine Typed.node boolInfo (.field "$c" "flag") (by rfl) ?_
    exact KindTyped.field boolInfo "$c" "flag" "Box" [("n", .integer), ("flag", .boolean)]
      (by rfl) (by rfl) (by rfl)
  · rcases allowed with rfl | rfl | rfl <;> rfl

end Checks

end Core038.QueryEvaluation
