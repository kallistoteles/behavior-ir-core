module
public import BehaviorCore.Funs
@[expose] public section
open Aeneas Aeneas.Std Result Error
namespace AsciiHelpers101

def dot : core.ops.function.FnMut Unit U8 Bool := {
  FnOnceInst := { call_once := fun _ x => ok (x = 46#u8) }
  call_mut := fun _ x => ok (x = 46#u8, ())
}

def stateful : core.ops.function.FnMut Bool U8 Bool := {
  FnOnceInst := { call_once := fun b _ => ok b }
  call_mut := fun b _ => ok (b, true)
}

def crashing : core.ops.function.FnMut Unit U8 Bool := {
  FnOnceInst := { call_once := fun _ _ => fail .panic }
  call_mut := fun _ _ => fail .panic
}

theorem unsigned_0 :
    behavior_core.decimal.ascii_decimal_unsigned (toStr "") = ok (toStr "") := by
  rfl

theorem unsigned_1 :
    behavior_core.decimal.ascii_decimal_unsigned (toStr "-") = ok (toStr "") := by
  rfl

theorem unsigned_2 :
    behavior_core.decimal.ascii_decimal_unsigned (toStr "--1") = ok (toStr "-1") := by
  rfl

theorem unsigned_3 :
    behavior_core.decimal.ascii_decimal_unsigned (toStr "-é.2") = ok (toStr "é.2") := by
  rfl

theorem unsigned_4 :
    behavior_core.decimal.ascii_decimal_unsigned (toStr "é.2") = ok (toStr "é.2") := by
  rfl

theorem unsigned_5 :
    behavior_core.decimal.ascii_decimal_unsigned (toStr "1.2") = ok (toStr "1.2") := by
  rfl

theorem unsigned_6 :
    behavior_core.decimal.ascii_decimal_unsigned (toStr "--") = ok (toStr "-") := by
  rfl

theorem unsigned_7 :
    behavior_core.decimal.ascii_decimal_unsigned (toStr "-.1") = ok (toStr ".1") := by
  rfl

theorem parts_0 :
    behavior_core.decimal.ascii_decimal_parts (toStr "") = ok (toStr "", none) := by
  rfl

theorem parts_1 :
    behavior_core.decimal.ascii_decimal_parts (toStr ".") = ok (toStr "", some (toStr "")) := by
  rfl

theorem parts_2 :
    behavior_core.decimal.ascii_decimal_parts (toStr "..") = ok (toStr "", some (toStr ".")) := by
  rfl

theorem parts_3 :
    behavior_core.decimal.ascii_decimal_parts (toStr "1") = ok (toStr "1", none) := by
  rfl

theorem parts_4 :
    behavior_core.decimal.ascii_decimal_parts (toStr "1.2.3") = ok (toStr "1", some (toStr "2.3")) := by
  rfl

theorem parts_5 :
    behavior_core.decimal.ascii_decimal_parts (toStr "é.λ") = ok (toStr "é", some (toStr "λ")) := by
  rfl

theorem parts_6 :
    behavior_core.decimal.ascii_decimal_parts (toStr "😀.å") = ok (toStr "😀", some (toStr "å")) := by
  rfl

theorem parts_7 :
    behavior_core.decimal.ascii_decimal_parts (toStr "é") = ok (toStr "é", none) := by
  rfl

theorem first_empty :
    core.slice.Slice.first (toStr "") = ok none := by
  rfl

theorem first_some :
    core.slice.Slice.first (toStr "é") = ok (some 195#u8) := by
  rfl

theorem option_none :
    core.option.Option.Insts.CoreCmpPartialEqOption.eq core.cmp.PartialEqU8 none none = ok true := by
  rfl

theorem option_unequal :
    core.option.Option.Insts.CoreCmpPartialEqOption.eq core.cmp.PartialEqU8 (some 4#u8) (some 5#u8) = ok false := by
  rfl

theorem from_boundary :
    core.ops.range.RangeFromUsize.Insts.CoreSliceIndexSliceIndexStrStr.index { start := 1#usize } (toStr "é") = fail .panic := by
  rfl

theorem from_bounds :
    core.ops.range.RangeFromUsize.Insts.CoreSliceIndexSliceIndexStrStr.index { start := 3#usize } (toStr "é") = fail .panic := by
  rfl

theorem to_boundary :
    core.ops.range.RangeToUsize.Insts.CoreSliceIndexSliceIndexStrStr.index { «end» := 1#usize } (toStr "é") = fail .panic := by
  rfl

theorem position_relative :
    core.slice.iter.Iter.Insts.CoreIterTraitsIteratorIteratorSharedAT.position dot { slice := toStr ".a.", i := 1 } () = ok (some 1#usize, { slice := toStr ".a.", i := 3 }) := by
  rfl

theorem position_stateful :
    core.slice.iter.Iter.Insts.CoreIterTraitsIteratorIteratorSharedAT.position stateful { slice := toStr "abc", i := 0 } false = ok (some 1#usize, { slice := toStr "abc", i := 2 }) := by
  rfl

theorem position_error :
    core.slice.iter.Iter.Insts.CoreIterTraitsIteratorIteratorSharedAT.position crashing { slice := toStr "a", i := 0 } () = fail .panic := by
  rfl

theorem position_empty :
    core.slice.iter.Iter.Insts.CoreIterTraitsIteratorIteratorSharedAT.position crashing { slice := toStr "", i := 0 } () = ok (none, { slice := toStr "", i := 0 }) := by
  rfl

def alwaysTrue : core.cmp.PartialEq U8 U8 := {
  eq := fun _ _ => ok true
}

def brokenEq : core.cmp.PartialEq U8 U8 := {
  eq := fun _ _ => fail .panic
}

theorem option_uses_comparator :
    core.option.Option.Insts.CoreCmpPartialEqOption.eq alwaysTrue (some 4#u8) (some 5#u8) = ok true := by
  rfl

theorem option_comparator_error :
    core.option.Option.Insts.CoreCmpPartialEqOption.eq brokenEq (some 4#u8) (some 5#u8) = fail .panic := by
  rfl

theorem option_absent_skips_comparator :
    core.option.Option.Insts.CoreCmpPartialEqOption.eq brokenEq none none = ok true := by
  rfl

end AsciiHelpers101
