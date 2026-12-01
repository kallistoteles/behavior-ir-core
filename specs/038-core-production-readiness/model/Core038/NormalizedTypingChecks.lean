import Core038.OperationTypingChecks
import Core038.NormalizedTyping

namespace Core038.NormalizedTyping.Checks
set_option warningAsError true
set_option autoImplicit false
open Core038.Values Core038.Expressions

theorem NT001 : argumentsMatch [("x",.integer)] [("a",.integer)] ["x"] = true := by decide
theorem NT002 : argumentsMatch [("x",.integer)] [("a",.integer)] [] = false := by decide
theorem NT003 : argumentsMatch [("x",.integer)] [] ["x"] = false := by decide
theorem NT004 : argumentsMatch [("x",.integer)] [("a",.decimal)] ["x"] = false := by decide
theorem NT005 : argumentsMatch [("x",.integer)] [("a",.integer),("b",.integer)] ["x","x"] = true := by decide
theorem NT006 : argumentsMatch [("x",.text),("x",.integer)] [("a",.integer)] ["x"] = false := by decide
theorem NT007 : conversionType .toDecimal .integer = some .decimal := by decide
theorem NT008 : conversionType .toDecimal .decimal = none := by decide
theorem NT009 : conversionType .present (.option .integer) = none := by decide
theorem NT010 : conversionTypes [.keep,.toDecimal] [.text,.integer] = some [.text,.decimal] := by decide
theorem NT011 : conversionTypes [.keep] [.integer,.integer] = none := by decide
theorem NT012 : enumMapping ⟨"A",["a","b"],[]⟩ ⟨"B",["c"],[]⟩ [("a","c")] false = false := by decide
theorem NT013 : enumMapping ⟨"A",["a","b"],[]⟩ ⟨"B",["c"],[]⟩ [("a","c")] true = true := by decide
theorem NT014 : enumMapping ⟨"A",["a"],[]⟩ ⟨"B",["c"],[]⟩ [("a","c"),("a","c")] true = false := by decide
theorem NT015 : enumMapping ⟨"A",["a","b"],[]⟩ ⟨"B",["c"],[]⟩ [("b","c"),("a","c")] false = false := by decide
theorem NT016 : enumMapping ⟨"A",["a"],[]⟩ ⟨"B",["c"],[]⟩ [("a","bad")] true = false := by decide
theorem NT017 : footprint (.node ⟨.boolean,[],{},""⟩ (.existsValue (.node ⟨.identifier "E",[],{},""⟩ (.parameter "x")))) = (false,true) := by simp [footprint, combine]
theorem NT018 : footprint (.node ⟨.integer,[],{},""⟩ (.count (.node ⟨"E",[],{}⟩ .select))) = (true,false) := by simp [footprint, queryUniverse, combine]
theorem NT019 : foldType .minimum .integer = some (.option .integer) := by decide
theorem NT020 : foldType .sum .decimal = some (.exact .dimensionless) := by decide
theorem NT021 : foldType .sum .text = none := by decide
theorem NT022 : foldType .any .integer = none := by decide
theorem NT023 : foldType .unique (.option .text) = some .boolean := by decide
theorem NT024 : lookup [("x",.integer),("x",.text)] "x" = some .integer := by decide

def exampleProgram : Program := ⟨fun name => if name = "E" then some [] else none, fun _ => none⟩
def boolInfo : Info := ⟨.boolean,[],{},""⟩
def intInfo : Info := ⟨.integer,[],{},""⟩
def queryInfo : QueryInfo := ⟨"E",[],{}⟩

-- Non-vacuity witnesses for the judgment, not native admitted programs.
theorem NT025 : Typed exampleProgram [] {} (.node boolInfo (.literal (.boolean true))) := by
  refine .node _ _ rfl (.literal _ _ (.primitive (.boolean true)) ?_ rfl trivial)
  exact ⟨.primitive _ trivial,rfl,rfl⟩

theorem NT026 : Typed exampleProgram [("x",.integer)] {} (.node intInfo (.parameter "x")) := by
  exact .node _ _ rfl (.parameter _ _ rfl rfl)

theorem NT027 : Typed exampleProgram [] {} (.node intInfo (.count (.node queryInfo .select))) := by
  refine .node _ _ rfl (.count _ _ (.select _ [] ?_) rfl rfl)
  simp [exampleProgram, queryInfo]

theorem NT028 : NormalizedOperation (.wrap Core038.OperationTyping.Checks.money) [.decimal]
    (.nominal Core038.OperationTyping.Checks.money) := by
  refine ⟨[.integer],[.toDecimal],?_,?_⟩ <;> decide

end Core038.NormalizedTyping.Checks
