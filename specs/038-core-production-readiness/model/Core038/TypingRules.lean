import Core038.ValueDomain

/- Independent typing rules. These definitions do not import native/extracted
   functions or define correctness by the implementation's selected result. -/
namespace Core038.TypingRules

set_option warningAsError true
set_option autoImplicit false

inductive Conversion where
  | keep
  | toDecimal
  | present
  deriving DecidableEq, Repr

def coerce (expected actual : Core038.Values.Ty) : Option Conversion :=
  if expected = actual then some .keep
  else match expected, actual with
    | .decimal, .integer => some .toDecimal
    | .option inner, value => if inner = value then some .present else none
    | _, _ => none

end Core038.TypingRules
