import Core038.UnaryTyping

set_option warningAsError true
set_option autoImplicit false

namespace Core038.UnaryDispatch

def present : List Core038.Values.Ty → Core038.UnaryTyping.Outcome
  | [.exact _] => .error .lossyConversion
  | values => Core038.UnaryTyping.present values

end Core038.UnaryDispatch
