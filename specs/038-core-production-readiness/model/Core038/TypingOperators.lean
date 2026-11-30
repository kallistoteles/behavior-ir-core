import Core038.TypingRules

namespace Core038.TypingOperators
set_option warningAsError true
set_option autoImplicit false

def primitiveType : Core038.Values.Primitive → Core038.Values.Ty
  | .boolean => .boolean
  | .integer => .integer
  | .decimal => .decimal
  | .text => .text

def numeric : Core038.Values.Ty → Bool
  | .integer | .decimal => true
  | _ => false

def numericConversion (ty : Core038.Values.Ty) : Core038.TypingRules.Conversion :=
  if ty = .integer then .toDecimal else .keep

def scaleConversion (nominal : Core038.Values.NominalDecl) (scalar : Core038.Values.Ty) :
    Core038.TypingRules.Conversion :=
  if nominal.underlying = .decimal ∧ scalar = .integer then .toDecimal else .keep

def promotion (a b : Core038.Values.Ty) : List Core038.TypingRules.Conversion :=
  if a = .integer ∧ b = .integer then [.keep, .keep]
  else [numericConversion a, numericConversion b]

end Core038.TypingOperators
