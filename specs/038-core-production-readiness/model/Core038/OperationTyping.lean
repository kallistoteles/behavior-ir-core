import Core038.TypingOperators

/- Independent pre-conversion operation typing. This is a specification over
   complete logical types, not an admission certificate for annotations, a
   definition by native execution, or a parser/diagnostic/normalization theorem.
   Raw descriptors deliberately remain broader than admitted declarations. -/
namespace Core038.OperationTyping
set_option warningAsError true
set_option autoImplicit false
open Core038.Values Core038.TypingRules

inductive Arithmetic where
  | add | sub | mul | div
  deriving DecidableEq
inductive Comparison where
  | eq | ne | lt | le | gt | ge
  deriving DecidableEq
inductive Op where
  | comparison (op : Comparison)
  | arithmetic (op : Arithmetic)
  | allOf | anyOf | negate
  | memberOf (count : Nat)
  | isNone | isSome | valueOr | someValue | toDecimal
  | wrap (declaration : NominalDecl)
  | unwrap
  deriving DecidableEq
inductive Code where
  | typeMismatch | opNotAllowed | emptyIn | nestedOption | lossyConversion
  deriving DecidableEq

abbrev Typed := Except Code (Ty × List Conversion)

def numeric : Ty → Bool | .integer | .decimal => true | _ => false
def isExact : Ty → Bool | .exact _ => true | _ => false
def isEntity : Ty → Bool | .entity _ => true | _ => false
def ratio : Ty := .exact .dimensionless
def quantity (n : NominalDecl) : Ty := .exact (.nominal n)
def keep2 : List Conversion := [.keep, .keep]
def sameUnit (a b : Ty) : Option NominalDecl :=
  match a, b with
  | .nominal x, .nominal y => if x = y then some x else none
  | _, _ => none

inductive QuantityKind where
  | number | ratio | unit (n : NominalDecl) (exact : Bool) | other
  deriving DecidableEq

def kind : Ty → QuantityKind
  | .integer | .decimal => .number
  | .exact .dimensionless => .ratio
  | .exact (.nominal n) => .unit n true
  | .nominal n => if n.underlying = .decimal then .unit n false else .other
  | _ => .other

def fixedContext : Ty → Bool
  | .exact (.nominal n) => n.scale.isSome
  | .nominal n => n.underlying == .decimal && n.scale.isSome
  | _ => false

def equality : Comparison → Bool | .eq | .ne => true | _ => false

def exactComparison (op : Comparison) (a b : Ty) : Typed :=
  match kind a, kind b with
  | .unit x _, .unit y _ =>
    if x ≠ y then .error .typeMismatch
    else if equality op || x.operations.order then .ok (.boolean, keep2)
    else .error .opNotAllowed
  | .number, .number | .number, .ratio | .ratio, .number | .ratio, .ratio =>
    .ok (.boolean, keep2)
  | _, _ => .error .typeMismatch

def exactArithmetic (op : Arithmetic) (a b : Ty) : Typed :=
  match op with
  | .add | .sub =>
    match kind a, kind b with
    | .unit x ex, .unit y ey =>
      if x ≠ y then .error .typeMismatch
      else if !x.operations.add then .error .opNotAllowed
      else if !ex && !ey && x.scale.isSome then .ok (.nominal x, keep2)
      else .ok (quantity x, keep2)
    | .number, .number | .number, .ratio | .ratio, .number | .ratio, .ratio =>
      .ok (ratio, keep2)
    | _, _ => .error .typeMismatch
  | .mul =>
    match kind a, kind b with
    | .unit n ex, .number | .number, .unit n ex =>
      let scalar := if kind a = .number then a else b
      if !n.operations.scale then .error .opNotAllowed
      else if !ex && scalar == .integer && n.scale.isSome then .ok (.nominal n, keep2)
      else .ok (quantity n, keep2)
    | .unit n _, .ratio | .ratio, .unit n _ =>
      if n.operations.scale then .ok (quantity n, keep2) else .error .opNotAllowed
    | .number, .number | .number, .ratio | .ratio, .number | .ratio, .ratio =>
      .ok (ratio, keep2)
    | _, _ => .error .typeMismatch
  | .div =>
    match kind a, kind b with
    | .unit x _, .unit y _ =>
      if x ≠ y then .error .typeMismatch
      else if x.operations.ratio then .ok (ratio, keep2) else .error .opNotAllowed
    | .unit n _, .number | .unit n _, .ratio =>
      if n.operations.scale then .ok (quantity n, keep2) else .error .opNotAllowed
    | .number, .number | .number, .ratio | .ratio, .number | .ratio, .ratio =>
      .ok (ratio, keep2)
    | _, _ => .error .typeMismatch

-- A result here takes precedence over ordinary typing, including its failures.
def exactInner (op : Op) (operands : List Ty) : Option Typed :=
  let anyExact := operands.any isExact
  let comparisonEngaged := anyExact || operands.any (fun t =>
    match kind t with | .unit n _ => n.scale.isSome | _ => false)
  let arithmeticEngaged := operands.any (fun t =>
    t == .decimal || match kind t with | .ratio | .unit _ _ => true | _ => false)
  match op, operands with
  | .wrap n, [a] =>
    if n.scale.isSome then some (
      if a = .integer then .ok (.nominal n, [.toDecimal])
      else if kind a = .ratio then .ok (quantity n, [.keep])
      else if a = .decimal || isExact a then .error .lossyConversion
      else .error .typeMismatch)
    else if a = .exact .dimensionless && n.underlying == .decimal then
      some (.ok (quantity n, [.keep]))
    else if anyExact then some (.error .typeMismatch) else none
  | .comparison cmp, _ =>
    if !comparisonEngaged then none
    else some (match operands with | [a,b] => exactComparison cmp a b | _ => .error .typeMismatch)
  | .arithmetic arith, _ =>
    if !arithmeticEngaged then none
    else some (match operands with | [a,b] => exactArithmetic arith a b | _ => .error .typeMismatch)
  | .unwrap, [.exact _] => some (.error .lossyConversion)
  | .someValue, [.exact _] => some (.error .lossyConversion)
  | .valueOr, [_, .exact _] => some (.error .lossyConversion)
  | _, _ => if anyExact then some (.error .typeMismatch) else none

def exactDispatch (op : Op) (operands : List Ty) : Option Typed :=
  (exactInner op operands).map (fun result => result.map (fun (ty, conversions) =>
    let binary := match op with | .comparison _ | .arithmetic _ => true | _ => false
    if binary && !operands.any fixedContext then
      (ty, operands.map (fun t => if t = .integer then .toDecimal else .keep))
    else (ty, conversions)))

def ordinaryComparison (op : Comparison) (a b : Ty) : Typed :=
  if equality op then
    if isEntity a || isEntity b then .error .typeMismatch
    else if a = b then .ok (.boolean, keep2)
    else if numeric a && numeric b then .ok (.boolean, Core038.TypingOperators.promotion a b)
    else match a, b with
      | .option inner, other =>
        if inner = other then .ok (.boolean, [.keep,.present]) else .error .typeMismatch
      | other, .option inner =>
        if inner = other then .ok (.boolean, [.present,.keep]) else .error .typeMismatch
      | _, _ => .error .typeMismatch
  else if numeric a && numeric b then .ok (.boolean, Core038.TypingOperators.promotion a b)
  else match sameUnit a b with
    | some n => if n.operations.order then .ok (.boolean, keep2) else .error .opNotAllowed
    | none => .error .typeMismatch

def ordinaryArithmetic (op : Arithmetic) (a b : Ty) : Typed :=
  match op with
  | .add | .sub =>
    if a = .integer && b = .integer then .ok (.integer, keep2)
    else if numeric a && numeric b then .ok (.decimal, Core038.TypingOperators.promotion a b)
    else match sameUnit a b with
      | some n => if n.operations.add then .ok (a, keep2) else .error .opNotAllowed
      | none => .error .typeMismatch
  | .mul =>
    if a = .integer && b = .integer then .ok (.integer, keep2)
    else if numeric a && numeric b then .ok (.decimal, Core038.TypingOperators.promotion a b)
    else
      let selected := match a, b with
        | .nominal n, s => if numeric s then some (n,s,true) else none
        | s, .nominal n => if numeric s then some (n,s,false) else none
        | _, _ => none
      match selected with
      | none => .error .typeMismatch
      | some (n,s,first) =>
        if !n.operations.scale then .error .opNotAllowed
        else if s = .decimal && n.underlying != .decimal then .error .typeMismatch
        else let c := Core038.TypingOperators.scaleConversion n s
             .ok (.nominal n, if first then [.keep,c] else [c,.keep])
  | .div =>
    if numeric a && numeric b then .ok (ratio, [.toDecimal,.toDecimal])
    else match sameUnit a b with
      | some n => if n.operations.ratio then .ok (ratio, keep2) else .error .opNotAllowed
      | none => match a, b with
        | .nominal n, s =>
          if !numeric s then .error .typeMismatch
          else if !n.operations.scale then .error .opNotAllowed
          else if n.underlying != .decimal then .error .typeMismatch
          else .ok (a, [.keep, Core038.TypingOperators.scaleConversion n s])
        | _, _ => .error .typeMismatch

def ordinary (op : Op) (operands : List Ty) : Typed :=
  match op, operands with
  | .comparison cmp, [a,b] => ordinaryComparison cmp a b
  | .arithmetic arith, [a,b] => ordinaryArithmetic arith a b
  | .allOf, _ | .anyOf, _ =>
    if operands.length >= 2 && operands.all (· == .boolean) then
      .ok (.boolean, operands.map (fun _ => .keep)) else .error .typeMismatch
  | .negate, [.boolean] => .ok (.boolean, [.keep])
  | .memberOf count, [a] =>
    if count = 0 then .error .emptyIn
    else match a with
      | .option _ | .entity _ => .error .typeMismatch
      | _ => .ok (.boolean, [.keep])
  | .isNone, [.option _] | .isSome, [.option _] => .ok (.boolean, [.keep])
  | .valueOr, [.option inner, fallback] =>
    match Core038.TypingRules.coerce inner fallback with
    | some .keep => .ok (inner, [.keep,.keep])
    | some .toDecimal => .ok (inner, [.keep,.toDecimal])
    | _ => .error .typeMismatch
  | .someValue, [.option _] => .error .nestedOption
  | .someValue, [.entity _] => .error .typeMismatch
  | .someValue, [a] => .ok (.option a, [.keep])
  | .toDecimal, [.integer] => .ok (.decimal, [.keep])
  | .wrap n, [a] =>
    match Core038.TypingRules.coerce (Core038.TypingOperators.primitiveType n.underlying) a with
    | some .keep => .ok (.nominal n, [.keep])
    | some .toDecimal => .ok (.nominal n, [.toDecimal])
    | _ => .error .typeMismatch
  | .unwrap, [.nominal n] => .ok (Core038.TypingOperators.primitiveType n.underlying, [.keep])
  | _, _ => .error .typeMismatch

def infer (op : Op) (operands : List Ty) : Typed :=
  match exactDispatch op operands with
  | some result => result
  | none => ordinary op operands

theorem allOf_arity : infer .allOf [] = Except.error Code.typeMismatch := by decide

theorem some_exact_rejected (unit : QuantityUnit) :
    infer .someValue [.exact unit] = Except.error Code.lossyConversion := by
  rfl

theorem unwrap_exact_rejected (unit : QuantityUnit) :
    infer .unwrap [.exact unit] = Except.error Code.lossyConversion := by
  rfl

theorem exact_fallback_rejected (a : Ty) (unit : QuantityUnit) :
    infer .valueOr [a, .exact unit] = Except.error Code.lossyConversion := by
  rfl

end Core038.OperationTyping
