import Core038.UnaryTyping

namespace Core038.ComparisonTyping
set_option warningAsError true
set_option autoImplicit false
open Core038.Values Core038.TypingRules

/- Independent base comparison rules. Full public exact/fixed-scale pre-dispatch
   is separate and must be composed before claiming public operator coverage. -/
def nominalOrder (a b : Ty) : Core038.UnaryTyping.Outcome :=
  match a, b with
  | .nominal x, .nominal y =>
    if x = y then
      if x.operations.order then .ok (.boolean, [.keep, .keep])
      else .error .opNotAllowed
    else .error .typeMismatch
  | _, _ => .error .typeMismatch

def ordering (values : List Ty) : Core038.UnaryTyping.Outcome :=
  match values with
  | [a,b] =>
    if Core038.TypingOperators.numeric a && Core038.TypingOperators.numeric b then
      .ok (.boolean, Core038.TypingOperators.promotion a b)
    else nominalOrder a b
  | _ => .error .typeMismatch

end Core038.ComparisonTyping
