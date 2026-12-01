import Core038.OperationTyping

namespace Core038.OperationTyping.Checks
set_option warningAsError true
set_option autoImplicit false
open Core038.Values Core038.TypingRules

def money : NominalDecl := ⟨"Money", .decimal, ⟨true,true,true,true⟩, some 2, []⟩
def units : NominalDecl := ⟨"Units", .integer, ⟨true,true,true,true⟩, none, []⟩
def unscaled : NominalDecl := {money with scale := none}
def ratio : Ty := .exact .dimensionless
def quantity : Ty := .exact (.nominal money)
def color : EnumDecl := ⟨"Color", ["red","blue"], []⟩

theorem OT001 : infer (.arithmetic .add) [.integer,.integer] = .ok (.integer,[.keep,.keep]) := by decide
theorem OT002 : infer (.arithmetic .add) [.integer,.decimal] = .ok (ratio,[.toDecimal,.keep]) := by decide
theorem OT003 : infer (.arithmetic .div) [.integer,.integer] = .ok (ratio,[.toDecimal,.toDecimal]) := by decide
theorem OT004 : infer (.arithmetic .add) [.nominal money,.nominal money] = .ok (.nominal money,[.keep,.keep]) := by decide
theorem OT005 : infer (.arithmetic .sub) [quantity,.nominal money] = .ok (quantity,[.keep,.keep]) := by decide
theorem OT006 : infer (.arithmetic .mul) [.nominal money,.integer] = .ok (.nominal money,[.keep,.keep]) := by decide
theorem OT007 : infer (.arithmetic .mul) [.integer,.nominal money] = .ok (.nominal money,[.keep,.keep]) := by decide
theorem OT008 : infer (.arithmetic .mul) [.nominal money,.decimal] = .ok (quantity,[.keep,.keep]) := by decide
theorem OT009 : infer (.arithmetic .div) [.nominal money,.integer] = .ok (quantity,[.keep,.keep]) := by decide
theorem OT010 : infer (.arithmetic .div) [.nominal money,.nominal money] = .ok (ratio,[.keep,.keep]) := by decide
theorem OT011 : infer (.arithmetic .add) [.nominal money,.nominal {money with digest := [1]}] = .error .typeMismatch := by decide
theorem OT012 : infer (.arithmetic .add) [.nominal {money with operations.add := false},.nominal {money with operations.add := false}] = .error .opNotAllowed := by decide
theorem OT013 : infer (.arithmetic .mul) [.nominal {money with operations.scale := false},.integer] = .error .opNotAllowed := by decide
theorem OT014 : infer (.arithmetic .div) [.nominal {money with operations.ratio := false},.nominal {money with operations.ratio := false}] = .error .opNotAllowed := by decide
theorem OT015 : infer (.arithmetic .add) [.nominal units,.nominal units] = .ok (.nominal units,[.keep,.keep]) := by decide
theorem OT016 : infer (.arithmetic .mul) [.nominal units,.integer] = .ok (.nominal units,[.keep,.keep]) := by decide
theorem OT017 : infer (.arithmetic .mul) [.nominal units,.decimal] = .error .typeMismatch := by decide
theorem OT018 : infer (.arithmetic .div) [.nominal units,.nominal units] = .ok (ratio,[.keep,.keep]) := by decide
theorem OT019 : infer (.arithmetic .div) [.nominal units,.integer] = .error .typeMismatch := by decide
theorem OT020 : infer (.arithmetic .add) [.nominal unscaled,.nominal unscaled] = .ok (.exact (.nominal unscaled),[.keep,.keep]) := by decide
theorem OT021 : infer (.comparison .eq) [.text,.text] = .ok (.boolean,[.keep,.keep]) := by decide
theorem OT022 : infer (.comparison .lt) [.text,.text] = .error .typeMismatch := by decide
theorem OT023 : infer (.comparison .eq) [.entity "E",.entity "E"] = .error .typeMismatch := by decide
theorem OT024 : infer (.comparison .eq) [.option .integer,.integer] = .ok (.boolean,[.keep,.present]) := by decide
theorem OT025 : infer (.comparison .ne) [.integer,.option .integer] = .ok (.boolean,[.present,.keep]) := by decide
theorem OT026 : infer (.comparison .lt) [.integer,.decimal] = .ok (.boolean,[.toDecimal,.keep]) := by decide
theorem OT027 : infer (.comparison .lt) [ratio,.integer] = .ok (.boolean,[.keep,.toDecimal]) := by decide
theorem OT028 : infer (.comparison .lt) [.nominal money,.integer] = .error .typeMismatch := by decide
theorem OT029 : infer (.comparison .lt) [.nominal {money with operations.order := false},.nominal {money with operations.order := false}] = .error .opNotAllowed := by decide
theorem OT030 : infer (.comparison .eq) [.nominal {money with operations.order := false},.nominal {money with operations.order := false}] = .ok (.boolean,[.keep,.keep]) := by decide
theorem OT031 : infer .allOf [.boolean,.boolean] = .ok (.boolean,[.keep,.keep]) := by decide
theorem OT032 : infer .anyOf [.boolean] = .error .typeMismatch := by decide
theorem OT033 : infer .negate [.boolean] = .ok (.boolean,[.keep]) := by decide
theorem OT034 : infer .negate [.boolean,.boolean] = .error .typeMismatch := by decide
theorem OT035 : infer (.memberOf 0) [.integer] = .error .emptyIn := by decide
theorem OT036 : infer (.memberOf 1) [.option .integer] = .error .typeMismatch := by decide
theorem OT037 : infer (.memberOf 1) [.enumeration color] = .ok (.boolean,[.keep]) := by decide
theorem OT038 : infer .isNone [.option .text] = .ok (.boolean,[.keep]) := by decide
theorem OT039 : infer .isSome [.text] = .error .typeMismatch := by decide
theorem OT040 : infer .valueOr [.option .decimal,.integer] = .ok (.decimal,[.keep,.toDecimal]) := by decide
theorem OT041 : infer .valueOr [.option .integer,.decimal] = .error .typeMismatch := by decide
theorem OT042 : infer .someValue [.option .integer] = .error .nestedOption := by decide
theorem OT043 : infer .someValue [.entity "E"] = .error .typeMismatch := by decide
theorem OT044 : infer .someValue [ratio] = .error .lossyConversion := by decide
theorem OT045 : infer .valueOr [.option .integer,ratio] = .error .lossyConversion := by decide
theorem OT046 : infer .toDecimal [.integer] = .ok (.decimal,[.keep]) := by decide
theorem OT047 : infer .toDecimal [.decimal] = .error .typeMismatch := by decide
theorem OT048 : infer (.wrap money) [.integer] = .ok (.nominal money,[.toDecimal]) := by decide
theorem OT049 : infer (.wrap money) [.decimal] = .error .lossyConversion := by decide
theorem OT050 : infer (.wrap money) [ratio] = .ok (quantity,[.keep]) := by decide
theorem OT051 : infer (.wrap unscaled) [ratio] = .ok (.exact (.nominal unscaled),[.keep]) := by decide
theorem OT052 : infer .unwrap [quantity] = .error .lossyConversion := by decide
theorem OT053 : infer .unwrap [.nominal money] = .ok (.decimal,[.keep]) := by decide
theorem OT054 : infer (.arithmetic .add) [] = .error .typeMismatch := by decide
theorem OT055 : infer (.comparison .eq) [.integer] = .error .typeMismatch := by decide
theorem OT056 : infer (.arithmetic .add) [.option ratio,.integer] = .error .typeMismatch := by decide
theorem OT057 : infer (.memberOf 0) [ratio] = .error .typeMismatch := by decide
theorem OT058 : infer (.wrap units) [.integer] = .ok (.nominal units,[.keep]) := by decide
theorem OT059 : infer (.wrap unscaled) [.integer] = .ok (.nominal unscaled,[.toDecimal]) := by decide
theorem OT060 : infer (.comparison .eq) [.nominal money,.nominal unscaled] = .error .typeMismatch := by decide

end Core038.OperationTyping.Checks
