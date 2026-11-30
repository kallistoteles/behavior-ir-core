import Core038.TypingOperators

namespace Core038.UnaryTyping
set_option warningAsError true
set_option autoImplicit false

inductive Error where
  | typeMismatch | opNotAllowed | emptyIn | nestedOption | lossyConversion
  deriving DecidableEq, Repr

abbrev Outcome := Except Error (Core038.Values.Ty × List Core038.TypingRules.Conversion)

def logicalNot : List Core038.Values.Ty → Outcome
  | [.boolean] => .ok (.boolean, [.keep])
  | _ => .error .typeMismatch

def presence : List Core038.Values.Ty → Outcome
  | [.option _] => .ok (.boolean, [.keep])
  | _ => .error .typeMismatch

def present : List Core038.Values.Ty → Outcome
  | [.option _] => .error .nestedOption
  | [.entity _] => .error .typeMismatch
  | [inner] => .ok (.option inner, [.keep])
  | _ => .error .typeMismatch

end Core038.UnaryTyping
