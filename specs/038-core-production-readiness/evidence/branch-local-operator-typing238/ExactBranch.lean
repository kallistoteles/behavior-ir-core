namespace Admission238

inductive Signature where
  | wrap (scaled decimal : Bool)
  | compare
  | arithmetic (operator : Nat)
  | unwrap
  | some
  | valueOr
  | other

inductive OperandRefs (α : Type) where
  | one (a : α)
  | two (a b : α)
  | other

inductive Selection (α : Type) where
  | scaledWrap (a : α)
  | ratioWrap
  | comparison (a b : α)
  | arithmetic (operator : Nat) (a b : α)
  | lossy
  | mismatch
  | general

structure Flags where
  exact : Bool
  compare : Bool
  arithmetic : Bool

private def fallback (flags : Flags) : Selection α :=
  if flags.exact then .mismatch else .general

private def classify (operands : List α) : OperandRefs α :=
  match operands with
  | [a] => .one a
  | [a, b] => .two a b
  | _ => .other

def original (ratio exact : α → Bool) (flags : Flags)
    (sig : Signature) (operands : List α) : Selection α :=
  match sig, classify operands with
  | .wrap scaled decimal, .one a =>
    if scaled then .scaledWrap a
    else if ratio a && decimal then .ratioWrap
    else fallback flags
  | .compare, refs =>
    if !flags.compare then .general
    else match refs with
    | .two a b => .comparison a b
    | _ => fallback flags
  | .arithmetic op, refs =>
    if !flags.arithmetic then .general
    else match refs with
    | .two a b => .arithmetic op a b
    | _ => fallback flags
  | .unwrap, .one a | .some, .one a =>
    if exact a then .lossy else fallback flags
  | .valueOr, .two _ b => if exact b then .lossy else fallback flags
  | _, _ => fallback flags

def branchLocal (ratio exact : α → Bool) (flags : Flags)
    (sig : Signature) (operands : List α) : Option (Selection α) :=
  match sig, operands.length with
  | .wrap scaled decimal, 1 => do
    let a ← operands[0]?
    if scaled then return .scaledWrap a
    if ratio a && decimal then return .ratioWrap
    return fallback flags
  | .compare, arity =>
    if !flags.compare then some .general
    else if arity = 2 then return .comparison (← operands[0]?) (← operands[1]?)
    else some (fallback flags)
  | .arithmetic op, arity =>
    if !flags.arithmetic then some .general
    else if arity = 2 then return .arithmetic op (← operands[0]?) (← operands[1]?)
    else some (fallback flags)
  | .unwrap, 1 | .some, 1 => do
    let a ← operands[0]?
    return if exact a then .lossy else fallback flags
  | .valueOr, 2 => do
    let b ← operands[1]?
    return if exact b then .lossy else fallback flags
  | _, _ => some (fallback flags)

theorem branch_local_selection (ratio exact : α → Bool) (flags : Flags)
    (sig : Signature) (operands : List α) :
    branchLocal ratio exact flags sig operands = some (original ratio exact flags sig operands) := by
  cases operands with
  | nil => cases sig <;> simp [branchLocal, original, classify] <;> split <;> simp_all <;> split <;> simp_all
  | cons a rest =>
    cases rest with
    | nil => cases sig <;> simp [branchLocal, original, classify] <;> split <;> simp_all <;> split <;> simp_all
    | cons b rest =>
      cases rest with
      | nil => cases sig <;> simp [branchLocal, original, classify] <;> split <;> simp_all <;> split <;> simp_all
      | cons c rest => cases sig <;> simp [branchLocal, original, classify] <;> split <;> simp_all <;> split <;> simp_all

#print axioms branch_local_selection

end Admission238
