import BehaviorCore.Funs
import Core038.ValueDomain

set_option warningAsError true

namespace Core038.TypingCheck

abbrev NativeType := behavior_core.semantic.types.Type

/- This relation preserves type constructors/option nesting only. It is not a
   full metadata/value representation relation or an admission judgment. The
   check_type predicate inspects precisely this shape; arbitrary corresponding
   declaration payloads must therefore not affect its answer. -/
inductive SameOptionShape : NativeType → Core038.Values.Ty → Prop where
  | boolean : SameOptionShape .BoolType .boolean
  | integer : SameOptionShape .Int .integer
  | decimal : SameOptionShape .Decimal .decimal
  | text : SameOptionShape .String .text
  | option {a b} (inner : SameOptionShape a b) : SameOptionShape (.Option a) (.option b)
  | enumeration (a : alloc.sync.Arc behavior_core.semantic.types.EnumInfo)
      (b : Core038.Values.EnumDecl) : SameOptionShape (.Enum a) (.enumeration b)
  | nominal (a : alloc.sync.Arc behavior_core.semantic.types.NominalInfo)
      (b : Core038.Values.NominalDecl) : SameOptionShape (.Nominal a) (.nominal b)
  | exact (a : behavior_core.semantic.types.QuantityUnit) (b : Core038.Values.QuantityUnit) :
      SameOptionShape (.Exact a) (.exact b)
  | identifier (a b : String) : SameOptionShape (.Id a) (.identifier b)
  | entity (a b : String) : SameOptionShape (.Entity a) (.entity b)

theorem check_type_matches_shape (native : NativeType) (ty : Core038.Values.Ty)
    (shape : SameOptionShape native ty) :
    behavior_core.semantic.types.check_type native = Aeneas.Std.Result.ok
      (if Core038.Values.wellFormed ty then Aeneas.Std.core.result.Result.Ok ()
       else Aeneas.Std.core.result.Result.Err behavior_core.semantic.types.TypeCode.NestedOption) := by
  cases shape with
  | option inner =>
    cases inner <;>
      simp [behavior_core.semantic.types.check_type, Core038.Values.wellFormed, Core038.Values.isOption]
  | _ =>
    simp [behavior_core.semantic.types.check_type, Core038.Values.wellFormed]

theorem nested_option_exact_error (inner : NativeType) :
    behavior_core.semantic.types.check_type (.Option (.Option inner)) =
      Aeneas.Std.Result.ok (Aeneas.Std.core.result.Result.Err behavior_core.semantic.types.TypeCode.NestedOption) := by
  simp [behavior_core.semantic.types.check_type]

end Core038.TypingCheck
