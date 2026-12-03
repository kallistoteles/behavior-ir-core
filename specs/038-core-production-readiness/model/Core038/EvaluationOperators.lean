import Core038.QueryEvaluation

/- Successful operator results in the independent mathematical semantics.
   This module does not assert native Rust refinement or whole-expression
   preservation. Annotation and child obligations remain explicit. -/
namespace Core038.EvaluationOperators
set_option warningAsError true
set_option autoImplicit false
set_option maxRecDepth 8192
set_option exponentiation.threshold 1024
open Core038.Values Core038.Expressions Core038.EvaluationInputs

def SuccessRepresents (schema : Values.Context) (ty : Ty) (result : E RawValue) : Prop :=
  ∀ raw, result.outcome = .ok raw → RawRepresents schema ty raw

theorem bind_represents {α : Type} (schema : Values.Context) (ty : Ty)
    (first : E α) (next : α → E RawValue)
    (preserves : ∀ value, SuccessRepresents schema ty (next value)) :
    SuccessRepresents schema ty (Sequencing.bind first next) := by
  intro raw evaluated
  cases initial : first.outcome with
  | error error => simp [Sequencing.bind, initial] at evaluated
  | ok value => exact preserves value raw (by simpa [Sequencing.bind, initial] using evaluated)

theorem pure_boolean_represents (schema : Values.Context) (value : Bool) :
    SuccessRepresents schema .boolean (Sequencing.pure (.boolean value)) := by
  intro raw evaluated
  have same : RawValue.boolean value = raw := by simpa [Sequencing.pure] using evaluated
  subst raw
  exact ⟨.primitive (.boolean value), WellTyped.primitive _ (by trivial), rfl, rfl⟩

theorem failure_represents (schema : Values.Context) (ty : Ty)
    (context : Expressions.Context) (info : Info) (cause : Cause) :
    SuccessRepresents schema ty (failure context info cause) := by
  intro raw evaluated
  simp [Expressions.failure] at evaluated

def BooleanForm : ExprKind → Prop
  | .comparison _ _ _ | .allOf _ | .anyOf _ | .negate _
    | .memberOf _ _ | .isNone _ | .isSome _ | .existsValue _ | .referenced _ => True
  | _ => False

theorem boolean_operator_represents (schema : Values.Context) (context : Expressions.Context)
    (info : Info) (kind : ExprKind) (raw : RawValue) (form : BooleanForm kind)
    (annotation : info.ty = .boolean)
    (evaluated : (evaluate context .normal (.node info kind)).outcome = .ok raw) :
    RawRepresents schema info.ty raw := by
  rw [annotation]
  have safe : SuccessRepresents schema .boolean (evaluate context .normal (.node info kind)) := by
    cases kind <;> simp only [BooleanForm] at form
    all_goals try contradiction
    all_goals simp only [evaluate, finish]
    all_goals intro output successful
    all_goals rw [Core038.QueryEvaluation.capture_outcome] at successful
    all_goals revert output successful
    all_goals repeat first
      | apply bind_represents; intro value
      | exact pure_boolean_represents schema _
      | exact failure_represents schema .boolean context info _
      | split
    all_goals first
      | exact pure_boolean_represents schema _
      | exact failure_represents schema .boolean context info _
  exact safe raw evaluated

theorem except_bind_success {α β ε : Type} (first : Except ε α)
    (next : α → Except ε β) (result : β)
    (evaluated : first.bind next = .ok result) :
    ∃ value, first = .ok value ∧ next value = .ok result := by
  cases first with
  | error error => cases evaluated
  | ok value => exact ⟨value, rfl, evaluated⟩

theorem checked_integer_represents (schema : Values.Context) (n : Int) (raw : RawValue)
    (evaluated : ((checkedInt n).mapError Cause.numeric).bind
      (fun value => .ok (.integer value)) = .ok raw) :
    RawRepresents schema .integer raw := by
  unfold checkedInt at evaluated
  split at evaluated
  next valid =>
    have same : RawValue.integer n = raw := by simpa [Except.mapError, Except.bind] using evaluated
    subst raw
    exact ⟨.primitive (.integer n), WellTyped.primitive _ valid, rfl, rfl⟩
  next => simp [Except.mapError, Except.bind] at evaluated

theorem integer_arithmetic_represents (schema : Values.Context) (op : ArithmeticOp)
    (a b raw : RawValue) (evaluated : integerArithmetic op a b = .ok raw) :
    RawRepresents schema .integer raw := by
  simp only [integerArithmetic] at evaluated
  obtain ⟨x, _, evaluated⟩ := except_bind_success _ _ _ evaluated
  obtain ⟨y, _, evaluated⟩ := except_bind_success _ _ _ evaluated
  cases op with
  | div => cases evaluated
  | add => exact checked_integer_represents schema (x + y) raw evaluated
  | sub => exact checked_integer_represents schema (x - y) raw evaluated
  | mul => exact checked_integer_represents schema (x * y) raw evaluated

theorem bind_represents_of_success {α : Type} (schema : Values.Context) (ty : Ty)
    (first : E α) (next : α → E RawValue)
    (preserves : ∀ value, first.outcome = .ok value → SuccessRepresents schema ty (next value)) :
    SuccessRepresents schema ty (Sequencing.bind first next) := by
  intro raw evaluated
  cases initial : first.outcome with
  | error error => simp [Sequencing.bind, initial] at evaluated
  | ok value => exact preserves value initial raw (by simpa [Sequencing.bind, initial] using evaluated)

theorem present_represents (schema : Values.Context) (ty : Ty) (raw : RawValue)
    (formed : wellFormed (.option ty) = true) (represented : RawRepresents schema ty raw) :
    RawRepresents schema (.option ty) raw := by
  obtain ⟨value, typed, kind, erased⟩ := represented
  exact ⟨.present value, WellTyped.present value typed (by simpa [kind] using formed),
    by simpa [typeOf] using congrArg Ty.option kind, erased⟩

theorem present_option_represents (schema : Values.Context) (ty : Ty) (raw : RawValue)
    (represented : RawRepresents schema (.option ty) raw) (present : raw ≠ .absent) :
    RawRepresents schema ty raw := by
  obtain ⟨value, typed, kind, erased⟩ := represented
  cases value with
  | absent inner => exact False.elim (present (by simpa [erase] using erased.symm))
  | present value =>
    have same : typeOf value = ty := Ty.option.inj kind
    cases typed with
    | present _ child _ => exact ⟨value, child, same, erased⟩
  | primitive p => cases p <;> simp [typeOf, primitiveType] at kind
  | _ => simp [typeOf] at kind

theorem some_value_represents (schema : Values.Context) (context : Expressions.Context)
    (info : Info) (arg : Expr) (annotation : info.ty = .option arg.info.ty)
    (formed : wellFormed info.ty = true)
    (child : SuccessRepresents schema arg.info.ty (evaluate context .normal arg)) :
    SuccessRepresents schema info.ty (evaluate context .normal (.node info (.someValue arg))) := by
  intro raw evaluated
  simp only [evaluate, finish, Core038.QueryEvaluation.capture_outcome] at evaluated
  rw [annotation]
  exact present_represents schema arg.info.ty raw (by simpa [annotation] using formed) (child raw evaluated)

theorem value_or_represents (schema : Values.Context) (context : Expressions.Context)
    (info : Info) (arg fallback : Expr) (argument : arg.info.ty = .option info.ty)
    (child : SuccessRepresents schema arg.info.ty (evaluate context .normal arg))
    (other : SuccessRepresents schema info.ty (evaluate context .normal fallback)) :
    SuccessRepresents schema info.ty (evaluate context .normal (.node info (.valueOr arg fallback))) := by
  intro raw evaluated
  simp only [evaluate, finish, Core038.QueryEvaluation.capture_outcome] at evaluated
  apply bind_represents_of_success schema info.ty (evaluate context .normal arg) _ _ raw evaluated
  intro value successful
  cases value with
  | absent => exact other
  | boolean _ | integer _ | decimal _ | text _ | entity _ | exact _ =>
    intro output returned
    have same := Except.ok.inj returned
    subst output
    exact present_option_represents schema info.ty _ (by simpa [argument] using child _ successful) (by intro h; cases h)

theorem strict_unwrap_represents (schema : Values.Context) (context : Expressions.Context)
    (info : Info) (arg : Expr) (argument : arg.info.ty = .option info.ty)
    (child : SuccessRepresents schema arg.info.ty (evaluate context .normal arg)) :
    SuccessRepresents schema info.ty (evaluate context .normal (.node info (.strictUnwrap arg))) := by
  intro raw evaluated
  simp only [evaluate, finish, Core038.QueryEvaluation.capture_outcome] at evaluated
  apply bind_represents_of_success schema info.ty (evaluate context .normal arg) _ _ raw evaluated
  intro value successful
  cases value with
  | absent => exact failure_represents schema info.ty context info _
  | boolean _ | integer _ | decimal _ | text _ | entity _ | exact _ =>
    intro output returned
    have same := Except.ok.inj returned
    subst output
    exact present_option_represents schema info.ty _ (by simpa [argument] using child _ successful) (by intro h; cases h)

theorem derived_represents (program : Core038.NormalizedTyping.Program)
    (scope : Core038.NormalizedTyping.Scope) (context : Expressions.Context)
    (info : Info) (names : String × String) (target : List UInt8) (actuals : List String)
    (formals : Core038.NormalizedTyping.Scope) (order : Nat) (body : Expr)
    (models : Core038.NormalizedTyping.EnvironmentModels program.entities scope context.env)
    (matched : Core038.NormalizedTyping.argumentsMatch scope formals actuals = true)
    (annotation : info.ty = body.info.ty)
    (bodyPreserves : ∀ inner,
      Core038.NormalizedTyping.EnvironmentModels program.entities formals inner →
      SuccessRepresents program.entities body.info.ty (evaluate {context with env := inner} .normal body)) :
    SuccessRepresents program.entities info.ty
      (evaluate context .normal (.node info (.derived names target actuals formals order body))) := by
  obtain ⟨inner, created, innerModels⟩ := argument_environment_models program.entities scope formals actuals context.env models matched
  intro raw evaluated
  simp only [evaluate, finish, Core038.QueryEvaluation.capture_outcome, created, causeChecked,
    Sequencing.bind, Sequencing.pure] at evaluated
  cases bodyResult : (evaluate {context with env := inner} .normal body).outcome with
  | error error => simp [bodyResult] at evaluated
  | ok value =>
    have same : value = raw := by simpa [bodyResult] using evaluated
    subst raw
    rw [annotation]
    exact bodyPreserves inner innerModels value bodyResult

theorem evaluation_bind_success {α β : Type} (first : E α) (next : α → E β) (result : β)
    (evaluated : (Sequencing.bind first next).outcome = .ok result) :
    ∃ value, first.outcome = .ok value ∧ (next value).outcome = .ok result := by
  cases initial : first.outcome with
  | error error => simp [Sequencing.bind, initial] at evaluated
  | ok value => exact ⟨value, rfl, by simpa [Sequencing.bind, initial] using evaluated⟩

theorem checked_success {α : Type} (onNumeric : NumericError → Error)
    (result : Except NumericError α) (value : α)
    (evaluated : (Core038.Relational.checked onNumeric result : E α).outcome = .ok value) :
    result = .ok value := by
  cases result with
  | error error => cases evaluated
  | ok actual => exact congrArg Except.ok (Except.ok.inj evaluated)

theorem integer_sum_from_valid {α : Type} (onNumeric : NumericError → Error)
    (body : α → E Int) (rows : List α) (acc result : Int) (valid : IntValid acc)
    (evaluated : (Core038.Relational.sumIntFrom onNumeric body acc rows).outcome = .ok result) :
    IntValid result := by
  induction rows generalizing acc with
  | nil =>
    have same : acc = result := Except.ok.inj evaluated
    simpa [same] using valid
  | cons row rest ih =>
    simp only [Core038.Relational.sumIntFrom] at evaluated
    obtain ⟨value, _, later⟩ := evaluation_bind_success _ _ _ evaluated
    obtain ⟨next, checked, later⟩ := evaluation_bind_success _ _ _ later
    have checkedInt := checked_success onNumeric (checkedInt (acc + value)) next checked
    exact ih next (Core038.checkedInt_sound (acc + value) next checkedInt).2 later

theorem integer_sum_valid {α : Type} (onNumeric : NumericError → Error)
    (body : α → E Int) (rows : List α) (result : Int)
    (evaluated : (Core038.Relational.sumInt onNumeric body rows).outcome = .ok result) :
    IntValid result :=
  integer_sum_from_valid onNumeric body rows 0 result (by decide) evaluated

theorem exact_sum_from_valid {α : Type} (onNumeric : NumericError → Error)
    (body : α → E Rat) (rows : List α) (acc result : Rat) (valid : ExactValid acc)
    (evaluated : (Core038.Relational.sumRatFrom .exact onNumeric body acc rows).outcome = .ok result) :
    ExactValid result := by
  induction rows generalizing acc with
  | nil =>
    have same : acc = result := Except.ok.inj evaluated
    simpa [same] using valid
  | cons row rest ih =>
    simp only [Core038.Relational.sumRatFrom] at evaluated
    obtain ⟨value, _, later⟩ := evaluation_bind_success _ _ _ evaluated
    obtain ⟨next, checked, later⟩ := evaluation_bind_success _ _ _ later
    have step := checked_success onNumeric (Core038.Relational.stepRat .exact acc value) next checked
    have checkedExact : Core038.checkedExact (acc + value) = .ok next := by
      cases checked : Core038.checkedExact (acc + value) <;>
        simp_all [Core038.Relational.stepRat, exactAdd, Bind.bind, Except.bind]
    exact ih next (checkedExact_sound (acc + value) next checkedExact).2 later

theorem exact_sum_valid {α : Type} (onNumeric : NumericError → Error)
    (body : α → E Rat) (rows : List α) (result : Rat)
    (evaluated : (Core038.Relational.sumRat .exact onNumeric body rows).outcome = .ok result) :
    ExactValid result :=
  exact_sum_from_valid onNumeric body rows 0 result (by decide) evaluated

def BestModels {α : Type} (models : α → Prop) : Option (α × Rat) → Prop
  | none => True
  | some (value, _) => models value

theorem best_choice_models {α : Type} (models : α → Prop) (condition : Bool)
    (value : α × Rat) (best : Option (α × Rat))
    (newValue : models value.1) (previous : BestModels models best) :
    BestModels models (if condition then some value else best) := by
  cases condition
  · exact previous
  · exact newValue

theorem extreme_from_models {α payload : Type} (minimum : Bool) (body : α → E (payload × Rat))
    (rows : List α) (models : payload → Prop) (best result : Option (payload × Rat))
    (initial : BestModels models best)
    (children : ∀ row ∈ rows, ∀ value, (body row).outcome = .ok value → models value.1)
    (evaluated : (Core038.Relational.extremeFrom minimum body best rows).outcome = .ok result) :
    BestModels models result := by
  induction rows generalizing best with
  | nil =>
    have same : best = result := Except.ok.inj evaluated
    simpa [same] using initial
  | cons row rest ih =>
    simp only [Core038.Relational.extremeFrom] at evaluated
    obtain ⟨value, first, later⟩ := evaluation_bind_success _ _ _ evaluated
    apply ih _ _ (by intro row member; exact children row (List.mem_cons_of_mem _ member)) later
    exact best_choice_models models _ value best (children row (by simp) value first) initial

theorem integer_arithmetic_evaluation_represents (schema : Values.Context)
    (context : Expressions.Context) (info : Info) (op : ArithmeticOp) (a b : Expr)
    (annotation : info.ty = .integer) :
    SuccessRepresents schema info.ty (evaluate context .normal (.node info (.arithmetic op a b))) := by
  intro raw evaluated
  simp only [evaluate, integerType, annotation, Bool.true_or, ite_true, finish,
    Core038.QueryEvaluation.capture_outcome] at evaluated
  obtain ⟨x, _, later⟩ := evaluation_bind_success _ _ _ evaluated
  obtain ⟨y, _, checked⟩ := evaluation_bind_success _ _ _ later
  cases calculated : integerArithmetic op x y with
  | error error => simp [calculated, causeChecked, Expressions.failure] at checked
  | ok value =>
    have same : value = raw := by simpa [calculated, causeChecked, Sequencing.pure] using checked
    subst raw
    rw [annotation]
    exact integer_arithmetic_represents schema op x y value calculated

theorem integer_sum_evaluation_represents (schema : Values.Context) (context : Expressions.Context)
    (info : Info) (query : Query) (param : String) (body : Expr) (annotation : info.ty = .integer) :
    SuccessRepresents schema info.ty (evaluate context .normal (.node info (.fold .sum query param body))) := by
  intro raw evaluated
  simp only [evaluate, finish, Core038.QueryEvaluation.capture_outcome, annotation, integerType, ite_true] at evaluated
  obtain ⟨rows, _, later⟩ := evaluation_bind_success _ _ _ evaluated
  obtain ⟨value, bounded, returned⟩ := evaluation_bind_success _ _ _ later
  have same : RawValue.integer value = raw := Except.ok.inj returned
  subst raw
  rw [annotation]
  exact ⟨.primitive (.integer value), WellTyped.primitive _ (integer_sum_valid _ _ rows value bounded), rfl, rfl⟩

theorem exact_sum_evaluation_represents (schema : Values.Context) (context : Expressions.Context)
    (info : Info) (query : Query) (param : String) (body : Expr) (unit : QuantityUnit)
    (annotation : info.ty = .exact unit) :
    SuccessRepresents schema info.ty (evaluate context .normal (.node info (.fold .sum query param body))) := by
  intro raw evaluated
  simp only [evaluate, finish, Core038.QueryEvaluation.capture_outcome, annotation, integerType,
    Bool.false_eq_true, ite_false, fixedScale, exactType, ite_true] at evaluated
  obtain ⟨rows, _, later⟩ := evaluation_bind_success _ _ _ evaluated
  obtain ⟨value, bounded, returned⟩ := evaluation_bind_success _ _ _ later
  have same : RawValue.exact value = raw := Except.ok.inj returned
  subst raw
  rw [annotation]
  exact ⟨.exact unit value, WellTyped.exact unit value (exact_sum_valid _ _ rows value bounded), rfl, rfl⟩

theorem cause_checked_success {α : Type} (context : Expressions.Context) (info : Info)
    (result : Except Cause α) (value : α)
    (evaluated : (causeChecked context info result).outcome = .ok value) :
    result = .ok value := by
  cases result with
  | error error => cases evaluated
  | ok actual => exact congrArg Except.ok (Except.ok.inj evaluated)

theorem numeric_checked_success {α : Type} (context : Expressions.Context) (info : Info)
    (result : Except NumericError α) (value : α)
    (evaluated : (numericChecked context info result).outcome = .ok value) :
    result = .ok value := by
  have checked := cause_checked_success context info (result.mapError Cause.numeric) value evaluated
  cases result with
  | error error => cases checked
  | ok actual => simpa [Except.mapError] using checked

theorem fixed_decimal_represents (schema : Values.Context) (declaration : NominalDecl)
    (scale : Nat) (q : Rat) (underlying : declaration.underlying = .decimal)
    (valid : FixedValid scale q) : RawRepresents schema (.nominal declaration) (.decimal q) := by
  obtain ⟨coefficient, bounded, same⟩ := valid.2
  have carrier : DecimalCarrier q := ⟨coefficient, scale, valid.1, same⟩
  exact ⟨.nominal declaration (.decimal q), WellTyped.nominal declaration _ underlying.symm carrier, rfl, rfl⟩

theorem rescale_evaluation_represents (schema : Values.Context) (context : Expressions.Context)
    (info : Info) (arg : Expr) (rounding : Rounding) (declaration : NominalDecl) (scale : Nat)
    (annotation : info.ty = .nominal declaration) (underlying : declaration.underlying = .decimal)
    (scaled : declaration.scale = some scale) :
    SuccessRepresents schema info.ty (evaluate context .normal (.node info (.rescale arg rounding))) := by
  intro raw evaluated
  simp only [evaluate, finish, Core038.QueryEvaluation.capture_outcome, annotation, fixedScale,
    underlying, ite_true, scaled] at evaluated
  obtain ⟨q, _, later⟩ := evaluation_bind_success _ _ _ evaluated
  obtain ⟨value, checked, returned⟩ := evaluation_bind_success _ _ _ later
  have same : RawValue.decimal value = raw := Except.ok.inj returned
  subst raw
  rw [annotation]
  exact fixed_decimal_represents schema declaration scale value underlying
    (rescale_sound rounding scale q value (numeric_checked_success context info _ value checked))

theorem nominal_wrap_represents (schema : Values.Context) (declaration : NominalDecl)
    (raw : RawValue)
    (represented : RawRepresents schema (Core038.TypingOperators.primitiveType declaration.underlying) raw) :
    RawRepresents schema (.nominal declaration) raw := by
  obtain ⟨value, typed, kind, erased⟩ := represented
  cases value with
  | primitive p =>
    cases typed with
    | primitive _ valid =>
      have primitive : primitiveKind p = declaration.underlying := by
        cases p <;> cases underlying : declaration.underlying <;>
          simp_all [typeOf, primitiveType, primitiveKind, Core038.TypingOperators.primitiveType]
      exact ⟨.nominal declaration p, WellTyped.nominal declaration p primitive valid, rfl, erased⟩
  | _ => cases underlying : declaration.underlying <;>
      simp [typeOf, Core038.TypingOperators.primitiveType, underlying] at kind

theorem nominal_unwrap_represents (schema : Values.Context) (declaration : NominalDecl)
    (raw : RawValue) (represented : RawRepresents schema (.nominal declaration) raw) :
    RawRepresents schema (Core038.TypingOperators.primitiveType declaration.underlying) raw := by
  obtain ⟨value, typed, kind, erased⟩ := represented
  cases value with
  | nominal actual p =>
    have same : actual = declaration := Ty.nominal.inj kind
    subst actual
    cases typed with
    | nominal _ _ primitive valid =>
      have kindOf : primitiveType p = Core038.TypingOperators.primitiveType (primitiveKind p) := by
        cases p <;> rfl
      exact ⟨.primitive p, WellTyped.primitive p valid,
        kindOf.trans (congrArg Core038.TypingOperators.primitiveType primitive), erased⟩
  | primitive p => cases p <;> simp [typeOf, primitiveType] at kind
  | _ => simp [typeOf] at kind

theorem unwrap_evaluation_represents (schema : Values.Context) (context : Expressions.Context)
    (info : Info) (arg : Expr) (declaration : NominalDecl)
    (argument : arg.info.ty = .nominal declaration)
    (annotation : info.ty = Core038.TypingOperators.primitiveType declaration.underlying)
    (child : SuccessRepresents schema arg.info.ty (evaluate context .normal arg)) :
    SuccessRepresents schema info.ty (evaluate context .normal (.node info (.unwrap arg))) := by
  intro raw evaluated
  simp only [evaluate, finish, Core038.QueryEvaluation.capture_outcome] at evaluated
  rw [annotation]
  exact nominal_unwrap_represents schema declaration raw (by simpa [argument] using child raw evaluated)

theorem wrap_evaluation_represents (schema : Values.Context) (context : Expressions.Context)
    (info : Info) (arg : Expr) (declaration : NominalDecl)
    (annotation : info.ty = .nominal declaration)
    (argument : arg.info.ty = Core038.TypingOperators.primitiveType declaration.underlying)
    (child : SuccessRepresents schema arg.info.ty (evaluate context .normal arg)) :
    SuccessRepresents schema info.ty (evaluate context .normal (.node info (.wrap arg))) := by
  intro raw evaluated
  simp only [evaluate, finish, Core038.QueryEvaluation.capture_outcome] at evaluated
  obtain ⟨value, first, later⟩ := evaluation_bind_success _ _ _ evaluated
  cases scaled : fixedScale info.ty with
  | none =>
    have same : value = raw := by simpa [scaled, Sequencing.pure] using later
    subst raw
    rw [annotation]
    exact nominal_wrap_represents schema declaration value (by simpa [argument] using child value first)
  | some scale =>
    rw [scaled] at later
    obtain ⟨q, _, checked⟩ := evaluation_bind_success _ _ _ later
    obtain ⟨fixed, bounded, returned⟩ := evaluation_bind_success _ _ _ checked
    have same : RawValue.decimal fixed = raw := Except.ok.inj returned
    subst raw
    have underlying : declaration.underlying = .decimal := by
      cases underlying : declaration.underlying <;> simp_all [fixedScale]
    rw [annotation]
    exact fixed_decimal_represents schema declaration scale fixed underlying
      (Core038.Relational.losslessFixed_sound scale q fixed
        (numeric_checked_success context info _ fixed bounded)).2

theorem integer_decimal_represents (schema : Values.Context) (n : Int) :
    RawRepresents schema .decimal (.decimal (n : Rat)) := by
  have carrier : DecimalCarrier (n : Rat) :=
    ⟨n, 0, by decide, by simpa using (Rat.mkRat_self (n : Rat)).symm⟩
  exact ⟨.primitive (.decimal (n : Rat)), WellTyped.primitive _ carrier, rfl, rfl⟩

theorem to_decimal_evaluation_represents (schema : Values.Context) (context : Expressions.Context)
    (info : Info) (arg : Expr) (annotation : info.ty = .decimal) :
    SuccessRepresents schema info.ty (evaluate context .normal (.node info (.toDecimal arg))) := by
  intro raw evaluated
  simp only [evaluate, finish, Core038.QueryEvaluation.capture_outcome] at evaluated
  obtain ⟨value, _, later⟩ := evaluation_bind_success _ _ _ evaluated
  cases value with
  | integer n =>
    have same : RawValue.decimal (n : Rat) = raw := Except.ok.inj later
    subst raw
    rw [annotation]
    exact integer_decimal_represents schema n
  | _ => cases later

def EnumType (optional : Bool) (declaration : EnumDecl) : Ty :=
  if optional then .option (.enumeration declaration) else .enumeration declaration

theorem enum_input_shape (schema : Values.Context) (optional : Bool) (source : EnumDecl)
    (raw : RawValue) (represented : RawRepresents schema (EnumType optional source) raw) :
    (raw = .absent ∧ optional = true) ∨ ∃ member, raw = .text member := by
  obtain ⟨value, typed, kind, erased⟩ := represented
  cases optional with
  | false =>
    cases value with
    | enumeration declaration member => exact .inr ⟨member, erased.symm⟩
    | primitive p => cases p <;> simp [typeOf, primitiveType, EnumType] at kind
    | _ => simp [typeOf, EnumType] at kind
  | true =>
    cases value with
    | absent inner => exact .inl ⟨erased.symm, rfl⟩
    | present value =>
      have inner : typeOf value = .enumeration source := Ty.option.inj kind
      cases value with
      | enumeration declaration member => exact .inr ⟨member, erased.symm⟩
      | primitive p => cases p <;> simp [typeOf, primitiveType] at inner
      | _ => simp [typeOf] at inner
    | primitive p => cases p <;> simp [typeOf, primitiveType, EnumType] at kind
    | _ => simp [typeOf, EnumType] at kind

theorem enum_mapping_represents (schema : Values.Context) (optional : Bool) (source target : EnumDecl)
    (input output : RawValue) (display : String) (mapping : List (String × String))
    (represented : RawRepresents schema (EnumType optional source) input)
    (targets : ∀ pair ∈ mapping, pair.2 ∈ target.members)
    (evaluated : enumMap input display mapping = .ok output) :
    RawRepresents schema (EnumType optional target) output := by
  rcases enum_input_shape schema optional source input represented with ⟨rfl, rfl⟩ | ⟨member, rfl⟩
  · have same : RawValue.absent = output := Except.ok.inj evaluated
    subst output
    exact ⟨.absent (.enumeration target), WellTyped.absent _ (by rfl), rfl, rfl⟩
  · cases found : mapping.find? (fun pair => pair.1 == member) with
    | none => simp [enumMap, found] at evaluated
    | some pair =>
      have same : RawValue.text pair.2 = output := by simpa [enumMap, found] using evaluated
      subst output
      have value : RawRepresents schema (.enumeration target) (.text pair.2) :=
        ⟨.enumeration target pair.2, WellTyped.enumeration target pair.2
          (targets pair (List.mem_of_find?_eq_some found)), rfl, rfl⟩
      cases optional with
      | false => exact value
      | true => exact present_represents schema (.enumeration target) _ (by rfl) value

theorem enum_map_evaluation_represents (schema : Values.Context) (context : Expressions.Context)
    (info : Info) (arg : Expr) (mapping : List (String × String)) (strict optional : Bool)
    (source target : EnumDecl) (annotation : info.ty = EnumType optional target)
    (argument : arg.info.ty = EnumType optional source)
    (targets : ∀ pair ∈ mapping, pair.2 ∈ target.members)
    (child : SuccessRepresents schema arg.info.ty (evaluate context .normal arg)) :
    SuccessRepresents schema info.ty (evaluate context .normal (.node info (.enumMap arg mapping strict))) := by
  intro raw evaluated
  simp only [evaluate, finish, Core038.QueryEvaluation.capture_outcome] at evaluated
  obtain ⟨value, first, checked⟩ := evaluation_bind_success _ _ _ evaluated
  rw [annotation]
  exact enum_mapping_represents schema optional source target value raw arg.info.display mapping
    (by simpa [argument] using child value first) targets
    (cause_checked_success context info _ raw checked)

theorem exact_arithmetic_valid (unit : QuantityUnit) (op : ArithmeticOp) (a b value : Rat)
    (evaluated : exactArithmetic (.exact unit) op a b = .ok value) : ExactValid value := by
  cases op <;> simp only [exactArithmetic, fixedScale] at evaluated
  all_goals obtain ⟨next, checked, same⟩ := except_bind_success _ _ _ evaluated
  all_goals have equal : next = value := Except.ok.inj same
  all_goals subst value
  · exact (checkedExact_sound (a + b) next checked).2
  · exact (checkedExact_sound (a - b) next checked).2
  · exact (checkedExact_sound (a * b) next checked).2
  · unfold exactDiv at checked
    split at checked
    · cases checked
    · exact (checkedExact_sound (a / b) next checked).2

theorem exact_arithmetic_evaluation_represents (schema : Values.Context) (context : Expressions.Context)
    (info : Info) (op : ArithmeticOp) (a b : Expr) (unit : QuantityUnit)
    (annotation : info.ty = .exact unit) :
    SuccessRepresents schema info.ty (evaluate context .normal (.node info (.arithmetic op a b))) := by
  intro raw evaluated
  simp only [evaluate, Core038.QueryEvaluation.capture_outcome, annotation, integerType, exactType,
    Bool.not_true, Bool.and_false, Bool.false_or] at evaluated
  obtain ⟨x, _, later⟩ := evaluation_bind_success _ _ _ evaluated
  obtain ⟨y, _, later⟩ := evaluation_bind_success _ _ _ later
  obtain ⟨value, checked, returned⟩ := evaluation_bind_success _ _ _ later
  have same : RawValue.exact value = raw := by
    simpa [numericResult, annotation, exactValue, causeChecked, Sequencing.pure] using returned
  subst raw
  rw [annotation]
  exact ⟨.exact unit value, WellTyped.exact unit value
    (exact_arithmetic_valid unit op x y value (numeric_checked_success context info _ value checked)), rfl, rfl⟩

theorem selected_rows_sublist (context : Expressions.Context) (query : Query) (rows : List References.Row)
    (selected : (Core038.Relational.members (compileQuery context query) (candidates context query)).outcome = .ok rows) :
    rows.Sublist (candidates context query) := by
  apply Core038.QueryEvaluation.members_success_sublist (compileQuery context query) (candidates context query) rows
    (Core038.Relational.members (compileQuery context query) (candidates context query)).events
  cases computed : Core038.Relational.members (compileQuery context query) (candidates context query) with
  | mk outcome events => simp_all

theorem extreme_evaluation_represents (schema : Values.Context) (context : Expressions.Context)
    (info : Info) (op : FoldOp) (query : Query) (param : String) (body : Expr)
    (allowed : op = .minimum ∨ op = .maximum) (annotation : info.ty = .option body.info.ty)
    (formed : wellFormed info.ty = true)
    (children : ∀ row ∈ candidates context query,
      SuccessRepresents schema body.info.ty (evaluate (candidateContext context row) .normal body)) :
    SuccessRepresents schema info.ty (evaluate context .normal (.node info (.fold op query param body))) := by
  intro raw evaluated
  rcases allowed with rfl | rfl
  all_goals
    simp only [evaluate, finish, Core038.QueryEvaluation.capture_outcome] at evaluated
    obtain ⟨rows, selected, later⟩ := evaluation_bind_success _ _ _ evaluated
    obtain ⟨best, selectedBest, returned⟩ := evaluation_bind_success _ _ _ later
    have valid : BestModels (RawRepresents schema body.info.ty) best := by
      apply extreme_from_models _ _ rows (RawRepresents schema body.info.ty) none best (by trivial) _ selectedBest
      intro row member value successful
      obtain ⟨payload, computed, converted⟩ := evaluation_bind_success _ _ _ successful
      obtain ⟨q, _, same⟩ := evaluation_bind_success _ _ _ converted
      have same : (payload, q) = value := Except.ok.inj same
      subst value
      exact children row ((selected_rows_sublist context query rows selected).subset member) payload computed
    rw [annotation]
    cases best with
    | none =>
      have same : RawValue.absent = raw := Except.ok.inj returned
      subst raw
      exact ⟨.absent body.info.ty, WellTyped.absent _ (by simpa [annotation] using formed), rfl, rfl⟩
    | some value =>
      have same : value.1 = raw := Except.ok.inj returned
      subst raw
      exact present_represents schema body.info.ty value.1 (by simpa [annotation] using formed) valid

-- Decimal/fixed sums always perform their terminal conversion check. Unlike
-- the exact-domain theorem, these bounds need no assumption on the initial
-- accumulator or a desired successful parent value.
theorem decimal_sum_from_valid {α : Type} (onNumeric : NumericError → Error)
    (body : α → E Rat) (rows : List α) (acc result : Rat)
    (evaluated : (Core038.Relational.sumRatFrom .decimal onNumeric body acc rows).outcome = .ok result) :
    DecimalValid result := by
  induction rows generalizing acc with
  | nil =>
    exact (Core038.Relational.checkedDecimal_sound acc result
      (checked_success onNumeric (Core038.Relational.checkedDecimal acc) result evaluated)).2
  | cons row rest ih =>
    simp only [Core038.Relational.sumRatFrom] at evaluated
    obtain ⟨value, _, later⟩ := evaluation_bind_success _ _ _ evaluated
    obtain ⟨next, _, later⟩ := evaluation_bind_success _ _ _ later
    exact ih next later

theorem fixed_sum_from_valid {α : Type} (onNumeric : NumericError → Error)
    (body : α → E Rat) (rows : List α) (scale : Nat) (acc result : Rat)
    (evaluated : (Core038.Relational.sumRatFrom (.fixed scale) onNumeric body acc rows).outcome = .ok result) :
    FixedValid scale result := by
  induction rows generalizing acc with
  | nil =>
    exact (Core038.Relational.losslessFixed_sound scale acc result
      (checked_success onNumeric (Core038.Relational.losslessFixed scale acc) result evaluated)).2
  | cons row rest ih =>
    simp only [Core038.Relational.sumRatFrom] at evaluated
    obtain ⟨value, _, later⟩ := evaluation_bind_success _ _ _ evaluated
    obtain ⟨next, _, later⟩ := evaluation_bind_success _ _ _ later
    exact ih next later

theorem nominal_integer_arithmetic_evaluation_represents (schema : Values.Context)
    (context : Expressions.Context) (info : Info) (op : ArithmeticOp) (a b : Expr)
    (declaration : NominalDecl) (annotation : info.ty = .nominal declaration)
    (underlying : declaration.underlying = .integer) :
    SuccessRepresents schema info.ty (evaluate context .normal (.node info (.arithmetic op a b))) := by
  intro raw evaluated
  simp only [evaluate, integerType, annotation, underlying, BEq.rfl, Bool.true_or, ite_true, finish,
    Core038.QueryEvaluation.capture_outcome] at evaluated
  obtain ⟨x, _, later⟩ := evaluation_bind_success _ _ _ evaluated
  obtain ⟨y, _, checked⟩ := evaluation_bind_success _ _ _ later
  cases calculated : integerArithmetic op x y with
  | error error => simp [calculated, causeChecked, Expressions.failure] at checked
  | ok value =>
    have same : value = raw := by simpa [calculated, causeChecked, Sequencing.pure] using checked
    subst raw
    rw [annotation]
    exact nominal_wrap_represents schema declaration value
      (by simpa only [Core038.TypingOperators.primitiveType, underlying] using
        integer_arithmetic_represents schema op x y value calculated)

theorem decimal_represents (schema : Values.Context) (q : Rat) (valid : DecimalValid q) :
    RawRepresents schema .decimal (.decimal q) := by
  obtain ⟨coefficient, scale, bound, _, same⟩ := valid
  exact ⟨.primitive (.decimal q), WellTyped.primitive _ ⟨coefficient, scale, bound, same⟩, rfl, rfl⟩

theorem nominal_integer_sum_evaluation_represents (schema : Values.Context)
    (context : Expressions.Context) (info : Info) (query : Query) (param : String) (body : Expr)
    (declaration : NominalDecl) (annotation : info.ty = .nominal declaration)
    (underlying : declaration.underlying = .integer) :
    SuccessRepresents schema info.ty (evaluate context .normal (.node info (.fold .sum query param body))) := by
  intro raw evaluated
  simp [evaluate, finish, Core038.QueryEvaluation.capture_outcome, annotation, integerType, underlying] at evaluated
  obtain ⟨rows, _, later⟩ := evaluation_bind_success _ _ _ evaluated
  obtain ⟨value, bounded, returned⟩ := evaluation_bind_success _ _ _ later
  have same : RawValue.integer value = raw := Except.ok.inj returned
  subst raw
  rw [annotation]
  exact nominal_wrap_represents schema declaration (.integer value)
    (by simpa only [Core038.TypingOperators.primitiveType, underlying] using
      (show RawRepresents schema .integer (.integer value) from
        ⟨.primitive (.integer value), WellTyped.primitive _ (integer_sum_valid _ _ rows value bounded), rfl, rfl⟩))

theorem decimal_sum_evaluation_represents (schema : Values.Context) (context : Expressions.Context)
    (info : Info) (query : Query) (param : String) (body : Expr) (annotation : info.ty = .decimal) :
    SuccessRepresents schema info.ty (evaluate context .normal (.node info (.fold .sum query param body))) := by
  intro raw evaluated
  simp [evaluate, finish, Core038.QueryEvaluation.capture_outcome, annotation, integerType,
    fixedScale, exactType] at evaluated
  obtain ⟨rows, _, later⟩ := evaluation_bind_success _ _ _ evaluated
  obtain ⟨value, bounded, returned⟩ := evaluation_bind_success _ _ _ later
  have same : RawValue.decimal value = raw := Except.ok.inj returned
  subst raw
  rw [annotation]
  exact decimal_represents schema value (decimal_sum_from_valid _ _ rows 0 value bounded)

theorem fixed_sum_evaluation_represents (schema : Values.Context) (context : Expressions.Context)
    (info : Info) (query : Query) (param : String) (body : Expr)
    (declaration : NominalDecl) (scale : Nat) (annotation : info.ty = .nominal declaration)
    (underlying : declaration.underlying = .decimal) (scaled : declaration.scale = some scale) :
    SuccessRepresents schema info.ty (evaluate context .normal (.node info (.fold .sum query param body))) := by
  intro raw evaluated
  simp [evaluate, finish, Core038.QueryEvaluation.capture_outcome, annotation, integerType,
    fixedScale, exactType, underlying, scaled] at evaluated
  obtain ⟨rows, _, later⟩ := evaluation_bind_success _ _ _ evaluated
  obtain ⟨value, bounded, returned⟩ := evaluation_bind_success _ _ _ later
  have same : RawValue.decimal value = raw := Except.ok.inj returned
  subst raw
  rw [annotation]
  exact fixed_decimal_represents schema declaration scale value underlying
    (fixed_sum_from_valid _ _ rows scale 0 value bounded)

theorem fixed_arithmetic_valid (declaration : NominalDecl) (scale : Nat) (op : ArithmeticOp)
    (a b result : Rat) (underlying : declaration.underlying = .decimal)
    (scaled : declaration.scale = some scale)
    (calculated : exactArithmetic (.nominal declaration) op a b = .ok result) : FixedValid scale result := by
  cases op <;> simp only [exactArithmetic] at calculated
  all_goals obtain ⟨next, _, later⟩ := except_bind_success _ _ result calculated
  all_goals exact (Core038.Relational.losslessFixed_sound scale next result
    (by simpa only [fixedScale, underlying, ite_true, scaled] using later)).2

theorem fixed_arithmetic_evaluation_represents (schema : Values.Context) (context : Expressions.Context)
    (info : Info) (op : ArithmeticOp) (a b : Expr) (declaration : NominalDecl) (scale : Nat)
    (annotation : info.ty = .nominal declaration) (underlying : declaration.underlying = .decimal)
    (scaled : declaration.scale = some scale) :
    SuccessRepresents schema info.ty (evaluate context .normal (.node info (.arithmetic op a b))) := by
  intro raw evaluated
  simp [evaluate, Core038.QueryEvaluation.capture_outcome, annotation, integerType,
    fixedScale, exactType, underlying, scaled] at evaluated
  obtain ⟨x, _, later⟩ := evaluation_bind_success _ _ _ evaluated
  obtain ⟨y, _, later⟩ := evaluation_bind_success _ _ _ later
  obtain ⟨value, bounded, returned⟩ := evaluation_bind_success _ _ _ later
  have same : RawValue.decimal value = raw := by
    simpa [numericResult, exactValue, annotation, fixedScale, underlying, scaled, causeChecked, Sequencing.pure] using returned
  subst raw
  rw [annotation]
  exact fixed_decimal_represents schema declaration scale value underlying
    (fixed_arithmetic_valid declaration scale op x y value underlying scaled
      (numeric_checked_success context info _ value bounded))

theorem count_evaluation_represents (schema : Values.Context) (context : Expressions.Context)
    (info : Info) (query : Query) (annotation : info.ty = .integer) :
    SuccessRepresents schema info.ty (evaluate context .normal (.node info (.count query))) := by
  intro raw evaluated
  simp only [evaluate, finish, Core038.QueryEvaluation.capture_outcome] at evaluated
  obtain ⟨rows, _, later⟩ := evaluation_bind_success _ _ _ evaluated
  by_cases valid : IntValid (rows.length : Int)
  · have same : RawValue.integer (rows.length : Int) = raw := by
      simpa [valid, Sequencing.pure] using later
    subst raw
    rw [annotation]
    exact ⟨.primitive (.integer (rows.length : Int)), WellTyped.primitive _ valid, rfl, rfl⟩
  · simp [valid, Expressions.failure] at later

theorem boolean_fold_evaluation_represents (schema : Values.Context) (context : Expressions.Context)
    (info : Info) (op : FoldOp) (query : Query) (param : String) (body : Expr)
    (form : op = .any ∨ op = .all ∨ op = .unique) (annotation : info.ty = .boolean) :
    SuccessRepresents schema info.ty (evaluate context .normal (.node info (.fold op query param body))) := by
  rcases form with rfl | rfl | rfl
  all_goals intro raw evaluated
  all_goals simp only [evaluate, finish, Core038.QueryEvaluation.capture_outcome] at evaluated
  all_goals obtain ⟨rows, _, later⟩ := evaluation_bind_success _ _ _ evaluated
  all_goals obtain ⟨value, _, returned⟩ := evaluation_bind_success _ _ _ later
  all_goals have same : RawValue.boolean value = raw := Except.ok.inj returned
  all_goals subst raw
  all_goals rw [annotation]
  all_goals exact ⟨.primitive (.boolean value), WellTyped.primitive _ trivial, rfl, rfl⟩

theorem fixed_wrap_evaluation_represents (schema : Values.Context) (context : Expressions.Context)
    (info : Info) (arg : Expr) (declaration : NominalDecl) (scale : Nat)
    (annotation : info.ty = .nominal declaration) (underlying : declaration.underlying = .decimal)
    (scaled : declaration.scale = some scale) :
    SuccessRepresents schema info.ty (evaluate context .normal (.node info (.wrap arg))) := by
  intro raw evaluated
  simp [evaluate, finish, Core038.QueryEvaluation.capture_outcome, annotation, fixedScale, underlying, scaled] at evaluated
  obtain ⟨value, _, later⟩ := evaluation_bind_success _ _ _ evaluated
  obtain ⟨q, _, later⟩ := evaluation_bind_success _ _ _ later
  obtain ⟨fixed, bounded, returned⟩ := evaluation_bind_success _ _ _ later
  have same : RawValue.decimal fixed = raw := Except.ok.inj returned
  subst raw
  rw [annotation]
  exact fixed_decimal_represents schema declaration scale fixed underlying
    (Core038.Relational.losslessFixed_sound scale q fixed
      (numeric_checked_success context info _ fixed bounded)).2

theorem exact_retag_represents (schema : Values.Context) (source target : QuantityUnit)
    (raw : RawValue) (represented : RawRepresents schema (.exact source) raw) :
    RawRepresents schema (.exact target) raw := by
  obtain ⟨value, typed, kind, erased⟩ := represented
  cases value with
  | exact actual q =>
    cases typed with
    | exact _ _ valid => exact ⟨.exact target q, WellTyped.exact target q valid, rfl, erased⟩
  | primitive p => cases p <;> simp [typeOf, primitiveType] at kind
  | _ => simp [typeOf] at kind

theorem exact_wrap_evaluation_represents (schema : Values.Context) (context : Expressions.Context)
    (info : Info) (arg : Expr) (declaration : NominalDecl)
    (annotation : info.ty = .exact (.nominal declaration)) (argument : arg.info.ty = .exact .dimensionless)
    (child : SuccessRepresents schema arg.info.ty (evaluate context .normal arg)) :
    SuccessRepresents schema info.ty (evaluate context .normal (.node info (.wrap arg))) := by
  intro raw evaluated
  simp [evaluate, finish, Core038.QueryEvaluation.capture_outcome, annotation, fixedScale] at evaluated
  obtain ⟨value, first, later⟩ := evaluation_bind_success _ _ _ evaluated
  have same : value = raw := Except.ok.inj later
  subst raw
  rw [annotation]
  exact exact_retag_represents schema .dimensionless (.nominal declaration) value
    (by simpa only [argument] using child value first)

end Core038.EvaluationOperators
