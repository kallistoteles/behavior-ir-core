module
public import BehaviorCore.Funs
public import AsciiHelpers101Support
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
  simp_all [behavior_core.decimal.ascii_decimal_unsigned,
    core.str.Str.as_bytes,
    core.slice.Slice.first,
    core.option.Option.Insts.CoreCmpPartialEqOption.eq,
    toStr]

theorem unsigned_1 :
    behavior_core.decimal.ascii_decimal_unsigned (toStr "-") = ok (toStr "") := by
  have bytes0 : "-".toByteArray.toList = ([45] : List UInt8) := by decide +kernel
  have scalar45 : (⟨(45 : UInt8).toBitVec⟩ : U8) = 45#u8 := by decide +kernel
  simp_all [behavior_core.decimal.ascii_decimal_unsigned,
    core.str.Str.as_bytes,
    core.slice.Slice.first,
    core.option.Option.Insts.CoreCmpPartialEqOption.eq,
    toStr,
    Str.Insts.CoreOpsIndexIndex.index,
    core.ops.range.RangeFromUsize.Insts.CoreSliceIndexSliceIndexStrStr.index,
    AsciiHelpers101.boundary,
    Slice.drop]

theorem unsigned_2 :
    behavior_core.decimal.ascii_decimal_unsigned (toStr "--1") = ok (toStr "-1") := by
  have bytes0 : "--1".toByteArray.toList = ([45, 45, 49] : List UInt8) := by decide +kernel
  have bytes1 : "-1".toByteArray.toList = ([45, 49] : List UInt8) := by decide +kernel
  have scalar45 : (⟨(45 : UInt8).toBitVec⟩ : U8) = 45#u8 := by decide +kernel
  have scalar49 : (⟨(49 : UInt8).toBitVec⟩ : U8) = 49#u8 := by decide +kernel
  simp_all [behavior_core.decimal.ascii_decimal_unsigned,
    core.str.Str.as_bytes,
    core.slice.Slice.first,
    core.option.Option.Insts.CoreCmpPartialEqOption.eq,
    toStr,
    Str.Insts.CoreOpsIndexIndex.index,
    core.ops.range.RangeFromUsize.Insts.CoreSliceIndexSliceIndexStrStr.index,
    AsciiHelpers101.boundary,
    Slice.drop]

theorem unsigned_3 :
    behavior_core.decimal.ascii_decimal_unsigned (toStr "-é.2") = ok (toStr "é.2") := by
  have bytes0 : "-é.2".toByteArray.toList = ([45, 195, 169, 46, 50] : List UInt8) := by decide +kernel
  have bytes1 : "é.2".toByteArray.toList = ([195, 169, 46, 50] : List UInt8) := by decide +kernel
  have scalar45 : (⟨(45 : UInt8).toBitVec⟩ : U8) = 45#u8 := by decide +kernel
  have scalar46 : (⟨(46 : UInt8).toBitVec⟩ : U8) = 46#u8 := by decide +kernel
  have scalar50 : (⟨(50 : UInt8).toBitVec⟩ : U8) = 50#u8 := by decide +kernel
  have scalar169 : (⟨(169 : UInt8).toBitVec⟩ : U8) = 169#u8 := by decide +kernel
  have scalar195 : (⟨(195 : UInt8).toBitVec⟩ : U8) = 195#u8 := by decide +kernel
  simp_all [behavior_core.decimal.ascii_decimal_unsigned,
    core.str.Str.as_bytes,
    core.slice.Slice.first,
    core.option.Option.Insts.CoreCmpPartialEqOption.eq,
    toStr,
    Str.Insts.CoreOpsIndexIndex.index,
    core.ops.range.RangeFromUsize.Insts.CoreSliceIndexSliceIndexStrStr.index,
    AsciiHelpers101.boundary,
    Slice.drop]

theorem unsigned_4 :
    behavior_core.decimal.ascii_decimal_unsigned (toStr "é.2") = ok (toStr "é.2") := by
  have bytes0 : "é.2".toByteArray.toList = ([195, 169, 46, 50] : List UInt8) := by decide +kernel
  have scalar46 : (⟨(46 : UInt8).toBitVec⟩ : U8) = 46#u8 := by decide +kernel
  have scalar50 : (⟨(50 : UInt8).toBitVec⟩ : U8) = 50#u8 := by decide +kernel
  have scalar169 : (⟨(169 : UInt8).toBitVec⟩ : U8) = 169#u8 := by decide +kernel
  have scalar195 : (⟨(195 : UInt8).toBitVec⟩ : U8) = 195#u8 := by decide +kernel
  simp_all [behavior_core.decimal.ascii_decimal_unsigned,
    core.str.Str.as_bytes,
    core.slice.Slice.first,
    core.option.Option.Insts.CoreCmpPartialEqOption.eq,
    toStr,
    Str.Insts.CoreOpsIndexIndex.index,
    core.ops.range.RangeFromUsize.Insts.CoreSliceIndexSliceIndexStrStr.index,
    AsciiHelpers101.boundary]

theorem unsigned_5 :
    behavior_core.decimal.ascii_decimal_unsigned (toStr "1.2") = ok (toStr "1.2") := by
  have bytes0 : "1.2".toByteArray.toList = ([49, 46, 50] : List UInt8) := by decide +kernel
  have scalar46 : (⟨(46 : UInt8).toBitVec⟩ : U8) = 46#u8 := by decide +kernel
  have scalar49 : (⟨(49 : UInt8).toBitVec⟩ : U8) = 49#u8 := by decide +kernel
  have scalar50 : (⟨(50 : UInt8).toBitVec⟩ : U8) = 50#u8 := by decide +kernel
  simp_all [behavior_core.decimal.ascii_decimal_unsigned,
    core.str.Str.as_bytes,
    core.slice.Slice.first,
    core.option.Option.Insts.CoreCmpPartialEqOption.eq,
    toStr,
    Str.Insts.CoreOpsIndexIndex.index,
    core.ops.range.RangeFromUsize.Insts.CoreSliceIndexSliceIndexStrStr.index,
    AsciiHelpers101.boundary,
    Slice.drop]

theorem unsigned_6 :
    behavior_core.decimal.ascii_decimal_unsigned (toStr "--") = ok (toStr "-") := by
  have bytes0 : "--".toByteArray.toList = ([45, 45] : List UInt8) := by decide +kernel
  have bytes1 : "-".toByteArray.toList = ([45] : List UInt8) := by decide +kernel
  have scalar45 : (⟨(45 : UInt8).toBitVec⟩ : U8) = 45#u8 := by decide +kernel
  simp_all [behavior_core.decimal.ascii_decimal_unsigned,
    core.str.Str.as_bytes,
    core.slice.Slice.first,
    core.option.Option.Insts.CoreCmpPartialEqOption.eq,
    toStr,
    Str.Insts.CoreOpsIndexIndex.index,
    core.ops.range.RangeFromUsize.Insts.CoreSliceIndexSliceIndexStrStr.index,
    AsciiHelpers101.boundary,
    Slice.drop]

theorem unsigned_7 :
    behavior_core.decimal.ascii_decimal_unsigned (toStr "-.1") = ok (toStr ".1") := by
  have bytes0 : "-.1".toByteArray.toList = ([45, 46, 49] : List UInt8) := by decide +kernel
  have bytes1 : ".1".toByteArray.toList = ([46, 49] : List UInt8) := by decide +kernel
  have scalar45 : (⟨(45 : UInt8).toBitVec⟩ : U8) = 45#u8 := by decide +kernel
  have scalar46 : (⟨(46 : UInt8).toBitVec⟩ : U8) = 46#u8 := by decide +kernel
  have scalar49 : (⟨(49 : UInt8).toBitVec⟩ : U8) = 49#u8 := by decide +kernel
  simp_all [behavior_core.decimal.ascii_decimal_unsigned,
    core.str.Str.as_bytes,
    core.slice.Slice.first,
    core.option.Option.Insts.CoreCmpPartialEqOption.eq,
    toStr,
    Str.Insts.CoreOpsIndexIndex.index,
    core.ops.range.RangeFromUsize.Insts.CoreSliceIndexSliceIndexStrStr.index,
    AsciiHelpers101.boundary,
    Slice.drop]

theorem parts_0 :
    behavior_core.decimal.ascii_decimal_parts (toStr "") = ok (toStr "", none) := by
  simp_all [behavior_core.decimal.ascii_decimal_parts,
    core.str.Str.as_bytes,
    core.slice.Slice.iter,
    core.slice.iter.Iter.Insts.CoreIterTraitsIteratorIteratorSharedAT.position,
    AsciiHelpers101.positionLoop,
    toStr]

theorem parts_1 :
    behavior_core.decimal.ascii_decimal_parts (toStr ".") = ok (toStr "", some (toStr "")) := by
  have bytes0 : ".".toByteArray.toList = ([46] : List UInt8) := by decide +kernel
  have scalar46 : (⟨(46 : UInt8).toBitVec⟩ : U8) = 46#u8 := by decide +kernel
  have add0 : (0#usize + 1#usize) = ok 1#usize :=
    by exact AsciiHelpers101.add_exact 0#usize 1#usize 1#usize (by scalar_tac) (by simp)
  simp_all [behavior_core.decimal.ascii_decimal_parts,
    core.str.Str.as_bytes,
    core.slice.Slice.iter,
    core.slice.iter.Iter.Insts.CoreIterTraitsIteratorIteratorSharedAT.position,
    AsciiHelpers101.positionLoop,
    toStr,
    behavior_core.decimal.ascii_decimal_parts.closure.Insts.CoreOpsFunctionFnMutTupleShared0U8Bool.call_mut,
    Str.Insts.CoreOpsIndexIndex.index,
    core.ops.range.RangeToUsize.Insts.CoreSliceIndexSliceIndexStrStr.index,
    core.ops.range.RangeFromUsize.Insts.CoreSliceIndexSliceIndexStrStr.index,
    AsciiHelpers101.boundary,
    Slice.drop,
    Aeneas.Std.bind_ok]
  erw [Aeneas.Std.bind_ok (α := Str) (β := Str × Option Str),
      Aeneas.Std.bind_ok (α := Str) (β := Str × Option Str)]

theorem parts_2 :
    behavior_core.decimal.ascii_decimal_parts (toStr "..") = ok (toStr "", some (toStr ".")) := by
  have bytes0 : "..".toByteArray.toList = ([46, 46] : List UInt8) := by decide +kernel
  have bytes2 : ".".toByteArray.toList = ([46] : List UInt8) := by decide +kernel
  have scalar46 : (⟨(46 : UInt8).toBitVec⟩ : U8) = 46#u8 := by decide +kernel
  have add0 : (0#usize + 1#usize) = ok 1#usize :=
    by exact AsciiHelpers101.add_exact 0#usize 1#usize 1#usize (by scalar_tac) (by simp)
  have add1 : (1#usize + 1#usize) = ok 2#usize :=
    by exact AsciiHelpers101.add_exact 1#usize 1#usize 2#usize (by scalar_tac) (by simp)
  simp_all [behavior_core.decimal.ascii_decimal_parts,
    core.str.Str.as_bytes,
    core.slice.Slice.iter,
    core.slice.iter.Iter.Insts.CoreIterTraitsIteratorIteratorSharedAT.position,
    AsciiHelpers101.positionLoop,
    toStr,
    behavior_core.decimal.ascii_decimal_parts.closure.Insts.CoreOpsFunctionFnMutTupleShared0U8Bool.call_mut,
    Str.Insts.CoreOpsIndexIndex.index,
    core.ops.range.RangeToUsize.Insts.CoreSliceIndexSliceIndexStrStr.index,
    core.ops.range.RangeFromUsize.Insts.CoreSliceIndexSliceIndexStrStr.index,
    AsciiHelpers101.boundary,
    Slice.drop,
    Aeneas.Std.bind_ok]
  erw [Aeneas.Std.bind_ok (α := Str) (β := Str × Option Str),
      Aeneas.Std.bind_ok (α := Str) (β := Str × Option Str)]

theorem parts_3 :
    behavior_core.decimal.ascii_decimal_parts (toStr "1") = ok (toStr "1", none) := by
  have bytes0 : "1".toByteArray.toList = ([49] : List UInt8) := by decide +kernel
  have scalar49 : (⟨(49 : UInt8).toBitVec⟩ : U8) = 49#u8 := by decide +kernel
  have add0 : (0#usize + 1#usize) = ok 1#usize :=
    by exact AsciiHelpers101.add_exact 0#usize 1#usize 1#usize (by scalar_tac) (by simp)
  simp_all [behavior_core.decimal.ascii_decimal_parts,
    core.str.Str.as_bytes,
    core.slice.Slice.iter,
    core.slice.iter.Iter.Insts.CoreIterTraitsIteratorIteratorSharedAT.position,
    AsciiHelpers101.positionLoop,
    toStr,
    behavior_core.decimal.ascii_decimal_parts.closure.Insts.CoreOpsFunctionFnMutTupleShared0U8Bool.call_mut]

theorem parts_4 :
    behavior_core.decimal.ascii_decimal_parts (toStr "1.2.3") = ok (toStr "1", some (toStr "2.3")) := by
  have bytes0 : "1.2.3".toByteArray.toList = ([49, 46, 50, 46, 51] : List UInt8) := by decide +kernel
  have bytes1 : "1".toByteArray.toList = ([49] : List UInt8) := by decide +kernel
  have bytes2 : "2.3".toByteArray.toList = ([50, 46, 51] : List UInt8) := by decide +kernel
  have scalar46 : (⟨(46 : UInt8).toBitVec⟩ : U8) = 46#u8 := by decide +kernel
  have scalar49 : (⟨(49 : UInt8).toBitVec⟩ : U8) = 49#u8 := by decide +kernel
  have scalar50 : (⟨(50 : UInt8).toBitVec⟩ : U8) = 50#u8 := by decide +kernel
  have scalar51 : (⟨(51 : UInt8).toBitVec⟩ : U8) = 51#u8 := by decide +kernel
  have add0 : (0#usize + 1#usize) = ok 1#usize :=
    by exact AsciiHelpers101.add_exact 0#usize 1#usize 1#usize (by scalar_tac) (by simp)
  have add1 : (1#usize + 1#usize) = ok 2#usize :=
    by exact AsciiHelpers101.add_exact 1#usize 1#usize 2#usize (by scalar_tac) (by simp)
  have add2 : (2#usize + 1#usize) = ok 3#usize :=
    by exact AsciiHelpers101.add_exact 2#usize 1#usize 3#usize (by scalar_tac) (by simp)
  have add3 : (3#usize + 1#usize) = ok 4#usize :=
    by exact AsciiHelpers101.add_exact 3#usize 1#usize 4#usize (by scalar_tac) (by simp)
  have add4 : (4#usize + 1#usize) = ok 5#usize :=
    by exact AsciiHelpers101.add_exact 4#usize 1#usize 5#usize (by scalar_tac) (by simp)
  simp_all [behavior_core.decimal.ascii_decimal_parts,
    core.str.Str.as_bytes,
    core.slice.Slice.iter,
    core.slice.iter.Iter.Insts.CoreIterTraitsIteratorIteratorSharedAT.position,
    AsciiHelpers101.positionLoop,
    toStr,
    behavior_core.decimal.ascii_decimal_parts.closure.Insts.CoreOpsFunctionFnMutTupleShared0U8Bool.call_mut,
    Str.Insts.CoreOpsIndexIndex.index,
    core.ops.range.RangeToUsize.Insts.CoreSliceIndexSliceIndexStrStr.index,
    core.ops.range.RangeFromUsize.Insts.CoreSliceIndexSliceIndexStrStr.index,
    AsciiHelpers101.boundary,
    Slice.drop,
    Aeneas.Std.bind_ok]
  erw [Aeneas.Std.bind_ok (α := Str) (β := Str × Option Str),
      Aeneas.Std.bind_ok (α := Str) (β := Str × Option Str)]

theorem parts_5 :
    behavior_core.decimal.ascii_decimal_parts (toStr "é.λ") = ok (toStr "é", some (toStr "λ")) := by
  have bytes0 : "é.λ".toByteArray.toList = ([195, 169, 46, 206, 187] : List UInt8) := by decide +kernel
  have bytes1 : "é".toByteArray.toList = ([195, 169] : List UInt8) := by decide +kernel
  have bytes2 : "λ".toByteArray.toList = ([206, 187] : List UInt8) := by decide +kernel
  have scalar46 : (⟨(46 : UInt8).toBitVec⟩ : U8) = 46#u8 := by decide +kernel
  have scalar169 : (⟨(169 : UInt8).toBitVec⟩ : U8) = 169#u8 := by decide +kernel
  have scalar187 : (⟨(187 : UInt8).toBitVec⟩ : U8) = 187#u8 := by decide +kernel
  have scalar195 : (⟨(195 : UInt8).toBitVec⟩ : U8) = 195#u8 := by decide +kernel
  have scalar206 : (⟨(206 : UInt8).toBitVec⟩ : U8) = 206#u8 := by decide +kernel
  have add0 : (0#usize + 1#usize) = ok 1#usize :=
    by exact AsciiHelpers101.add_exact 0#usize 1#usize 1#usize (by scalar_tac) (by simp)
  have add1 : (1#usize + 1#usize) = ok 2#usize :=
    by exact AsciiHelpers101.add_exact 1#usize 1#usize 2#usize (by scalar_tac) (by simp)
  have add2 : (2#usize + 1#usize) = ok 3#usize :=
    by exact AsciiHelpers101.add_exact 2#usize 1#usize 3#usize (by scalar_tac) (by simp)
  have add3 : (3#usize + 1#usize) = ok 4#usize :=
    by exact AsciiHelpers101.add_exact 3#usize 1#usize 4#usize (by scalar_tac) (by simp)
  have add4 : (4#usize + 1#usize) = ok 5#usize :=
    by exact AsciiHelpers101.add_exact 4#usize 1#usize 5#usize (by scalar_tac) (by simp)
  simp_all [behavior_core.decimal.ascii_decimal_parts,
    core.str.Str.as_bytes,
    core.slice.Slice.iter,
    core.slice.iter.Iter.Insts.CoreIterTraitsIteratorIteratorSharedAT.position,
    AsciiHelpers101.positionLoop,
    toStr,
    behavior_core.decimal.ascii_decimal_parts.closure.Insts.CoreOpsFunctionFnMutTupleShared0U8Bool.call_mut,
    Str.Insts.CoreOpsIndexIndex.index,
    core.ops.range.RangeToUsize.Insts.CoreSliceIndexSliceIndexStrStr.index,
    core.ops.range.RangeFromUsize.Insts.CoreSliceIndexSliceIndexStrStr.index,
    AsciiHelpers101.boundary,
    Slice.drop,
    Aeneas.Std.bind_ok]
  erw [Aeneas.Std.bind_ok (α := Str) (β := Str × Option Str),
      Aeneas.Std.bind_ok (α := Str) (β := Str × Option Str)]

theorem parts_6 :
    behavior_core.decimal.ascii_decimal_parts (toStr "😀.å") = ok (toStr "😀", some (toStr "å")) := by
  have bytes0 : "😀.å".toByteArray.toList = ([240, 159, 152, 128, 46, 195, 165] : List UInt8) := by decide +kernel
  have bytes1 : "😀".toByteArray.toList = ([240, 159, 152, 128] : List UInt8) := by decide +kernel
  have bytes2 : "å".toByteArray.toList = ([195, 165] : List UInt8) := by decide +kernel
  have scalar46 : (⟨(46 : UInt8).toBitVec⟩ : U8) = 46#u8 := by decide +kernel
  have scalar128 : (⟨(128 : UInt8).toBitVec⟩ : U8) = 128#u8 := by decide +kernel
  have scalar152 : (⟨(152 : UInt8).toBitVec⟩ : U8) = 152#u8 := by decide +kernel
  have scalar159 : (⟨(159 : UInt8).toBitVec⟩ : U8) = 159#u8 := by decide +kernel
  have scalar165 : (⟨(165 : UInt8).toBitVec⟩ : U8) = 165#u8 := by decide +kernel
  have scalar195 : (⟨(195 : UInt8).toBitVec⟩ : U8) = 195#u8 := by decide +kernel
  have scalar240 : (⟨(240 : UInt8).toBitVec⟩ : U8) = 240#u8 := by decide +kernel
  have add0 : (0#usize + 1#usize) = ok 1#usize :=
    by exact AsciiHelpers101.add_exact 0#usize 1#usize 1#usize (by scalar_tac) (by simp)
  have add1 : (1#usize + 1#usize) = ok 2#usize :=
    by exact AsciiHelpers101.add_exact 1#usize 1#usize 2#usize (by scalar_tac) (by simp)
  have add2 : (2#usize + 1#usize) = ok 3#usize :=
    by exact AsciiHelpers101.add_exact 2#usize 1#usize 3#usize (by scalar_tac) (by simp)
  have add3 : (3#usize + 1#usize) = ok 4#usize :=
    by exact AsciiHelpers101.add_exact 3#usize 1#usize 4#usize (by scalar_tac) (by simp)
  have add4 : (4#usize + 1#usize) = ok 5#usize :=
    by exact AsciiHelpers101.add_exact 4#usize 1#usize 5#usize (by scalar_tac) (by simp)
  have add5 : (5#usize + 1#usize) = ok 6#usize :=
    by exact AsciiHelpers101.add_exact 5#usize 1#usize 6#usize (by scalar_tac) (by simp)
  have add6 : (6#usize + 1#usize) = ok 7#usize :=
    by exact AsciiHelpers101.add_exact 6#usize 1#usize 7#usize (by scalar_tac) (by simp)
  simp_all [behavior_core.decimal.ascii_decimal_parts,
    core.str.Str.as_bytes,
    core.slice.Slice.iter,
    core.slice.iter.Iter.Insts.CoreIterTraitsIteratorIteratorSharedAT.position,
    AsciiHelpers101.positionLoop,
    toStr,
    behavior_core.decimal.ascii_decimal_parts.closure.Insts.CoreOpsFunctionFnMutTupleShared0U8Bool.call_mut,
    Str.Insts.CoreOpsIndexIndex.index,
    core.ops.range.RangeToUsize.Insts.CoreSliceIndexSliceIndexStrStr.index,
    core.ops.range.RangeFromUsize.Insts.CoreSliceIndexSliceIndexStrStr.index,
    AsciiHelpers101.boundary,
    Slice.drop,
    Aeneas.Std.bind_ok]
  erw [Aeneas.Std.bind_ok (α := Str) (β := Str × Option Str),
      Aeneas.Std.bind_ok (α := Str) (β := Str × Option Str)]

theorem parts_7 :
    behavior_core.decimal.ascii_decimal_parts (toStr "é") = ok (toStr "é", none) := by
  have bytes0 : "é".toByteArray.toList = ([195, 169] : List UInt8) := by decide +kernel
  have scalar169 : (⟨(169 : UInt8).toBitVec⟩ : U8) = 169#u8 := by decide +kernel
  have scalar195 : (⟨(195 : UInt8).toBitVec⟩ : U8) = 195#u8 := by decide +kernel
  have add0 : (0#usize + 1#usize) = ok 1#usize :=
    by exact AsciiHelpers101.add_exact 0#usize 1#usize 1#usize (by scalar_tac) (by simp)
  have add1 : (1#usize + 1#usize) = ok 2#usize :=
    by exact AsciiHelpers101.add_exact 1#usize 1#usize 2#usize (by scalar_tac) (by simp)
  simp_all [behavior_core.decimal.ascii_decimal_parts,
    core.str.Str.as_bytes,
    core.slice.Slice.iter,
    core.slice.iter.Iter.Insts.CoreIterTraitsIteratorIteratorSharedAT.position,
    AsciiHelpers101.positionLoop,
    toStr,
    behavior_core.decimal.ascii_decimal_parts.closure.Insts.CoreOpsFunctionFnMutTupleShared0U8Bool.call_mut]

theorem first_empty :
    core.slice.Slice.first (toStr "") = ok none := by
  simp_all [core.slice.Slice.first,
    toStr]

theorem first_some :
    core.slice.Slice.first (toStr "é") = ok (some 195#u8) := by
  have bytes0 : "é".toByteArray.toList = ([195, 169] : List UInt8) := by decide +kernel
  have scalar169 : (⟨(169 : UInt8).toBitVec⟩ : U8) = 169#u8 := by decide +kernel
  have scalar195 : (⟨(195 : UInt8).toBitVec⟩ : U8) = 195#u8 := by decide +kernel
  simp_all [core.slice.Slice.first,
    toStr]

theorem option_none :
    core.option.Option.Insts.CoreCmpPartialEqOption.eq core.cmp.PartialEqU8 none none = ok true := by
  simp_all [core.option.Option.Insts.CoreCmpPartialEqOption.eq]

theorem option_unequal :
    core.option.Option.Insts.CoreCmpPartialEqOption.eq core.cmp.PartialEqU8 (some 4#u8) (some 5#u8) = ok false := by
  simp_all [core.option.Option.Insts.CoreCmpPartialEqOption.eq]

theorem from_boundary :
    core.ops.range.RangeFromUsize.Insts.CoreSliceIndexSliceIndexStrStr.index { start := 1#usize } (toStr "é") = fail .panic := by
  have bytes0 : "é".toByteArray.toList = ([195, 169] : List UInt8) := by decide +kernel
  have scalar169 : (⟨(169 : UInt8).toBitVec⟩ : U8) = 169#u8 := by decide +kernel
  have scalar195 : (⟨(195 : UInt8).toBitVec⟩ : U8) = 195#u8 := by decide +kernel
  simp_all [core.ops.range.RangeFromUsize.Insts.CoreSliceIndexSliceIndexStrStr.index,
    AsciiHelpers101.boundary,
    toStr]

theorem from_bounds :
    core.ops.range.RangeFromUsize.Insts.CoreSliceIndexSliceIndexStrStr.index { start := 3#usize } (toStr "é") = fail .panic := by
  have bytes0 : "é".toByteArray.toList = ([195, 169] : List UInt8) := by decide +kernel
  simp_all [core.ops.range.RangeFromUsize.Insts.CoreSliceIndexSliceIndexStrStr.index,
    AsciiHelpers101.boundary,
    toStr]

theorem to_boundary :
    core.ops.range.RangeToUsize.Insts.CoreSliceIndexSliceIndexStrStr.index { «end» := 1#usize } (toStr "é") = fail .panic := by
  have bytes0 : "é".toByteArray.toList = ([195, 169] : List UInt8) := by decide +kernel
  have scalar169 : (⟨(169 : UInt8).toBitVec⟩ : U8) = 169#u8 := by decide +kernel
  have scalar195 : (⟨(195 : UInt8).toBitVec⟩ : U8) = 195#u8 := by decide +kernel
  simp_all [core.ops.range.RangeToUsize.Insts.CoreSliceIndexSliceIndexStrStr.index,
    AsciiHelpers101.boundary,
    toStr]

theorem position_relative :
    core.slice.iter.Iter.Insts.CoreIterTraitsIteratorIteratorSharedAT.position dot { slice := toStr ".a.", i := 1 } () = ok (some 1#usize, { slice := toStr ".a.", i := 3 }) := by
  have bytes0 : ".a.".toByteArray.toList = ([46, 97, 46] : List UInt8) := by decide +kernel
  have scalar46 : (⟨(46 : UInt8).toBitVec⟩ : U8) = 46#u8 := by decide +kernel
  have scalar97 : (⟨(97 : UInt8).toBitVec⟩ : U8) = 97#u8 := by decide +kernel
  have add0 : (0#usize + 1#usize) = ok 1#usize :=
    by exact AsciiHelpers101.add_exact 0#usize 1#usize 1#usize (by scalar_tac) (by simp)
  have add1 : (1#usize + 1#usize) = ok 2#usize :=
    by exact AsciiHelpers101.add_exact 1#usize 1#usize 2#usize (by scalar_tac) (by simp)
  have add2 : (2#usize + 1#usize) = ok 3#usize :=
    by exact AsciiHelpers101.add_exact 2#usize 1#usize 3#usize (by scalar_tac) (by simp)
  simp_all [core.slice.iter.Iter.Insts.CoreIterTraitsIteratorIteratorSharedAT.position,
    AsciiHelpers101.positionLoop,
    toStr,
    dot]

theorem position_stateful :
    core.slice.iter.Iter.Insts.CoreIterTraitsIteratorIteratorSharedAT.position stateful { slice := toStr "abc", i := 0 } false = ok (some 1#usize, { slice := toStr "abc", i := 2 }) := by
  have bytes0 : "abc".toByteArray.toList = ([97, 98, 99] : List UInt8) := by decide +kernel
  have add0 : (0#usize + 1#usize) = ok 1#usize :=
    by exact AsciiHelpers101.add_exact 0#usize 1#usize 1#usize (by scalar_tac) (by simp)
  have add1 : (1#usize + 1#usize) = ok 2#usize :=
    by exact AsciiHelpers101.add_exact 1#usize 1#usize 2#usize (by scalar_tac) (by simp)
  have add2 : (2#usize + 1#usize) = ok 3#usize :=
    by exact AsciiHelpers101.add_exact 2#usize 1#usize 3#usize (by scalar_tac) (by simp)
  simp_all [core.slice.iter.Iter.Insts.CoreIterTraitsIteratorIteratorSharedAT.position,
    AsciiHelpers101.positionLoop,
    toStr,
    stateful]

theorem position_error :
    core.slice.iter.Iter.Insts.CoreIterTraitsIteratorIteratorSharedAT.position crashing { slice := toStr "a", i := 0 } () = fail .panic := by
  have bytes0 : "a".toByteArray.toList = ([97] : List UInt8) := by decide +kernel
  simp_all [core.slice.iter.Iter.Insts.CoreIterTraitsIteratorIteratorSharedAT.position,
    AsciiHelpers101.positionLoop,
    toStr,
    crashing]

theorem position_empty :
    core.slice.iter.Iter.Insts.CoreIterTraitsIteratorIteratorSharedAT.position crashing { slice := toStr "", i := 0 } () = ok (none, { slice := toStr "", i := 0 }) := by
  simp_all [core.slice.iter.Iter.Insts.CoreIterTraitsIteratorIteratorSharedAT.position,
    AsciiHelpers101.positionLoop,
    toStr,
    crashing]

def alwaysTrue : core.cmp.PartialEq U8 U8 := {
  eq := fun _ _ => ok true
}

def brokenEq : core.cmp.PartialEq U8 U8 := {
  eq := fun _ _ => fail .panic
}

theorem option_uses_comparator :
    core.option.Option.Insts.CoreCmpPartialEqOption.eq alwaysTrue (some 4#u8) (some 5#u8) = ok true := by
  simp_all [core.option.Option.Insts.CoreCmpPartialEqOption.eq,
    alwaysTrue]

theorem option_comparator_error :
    core.option.Option.Insts.CoreCmpPartialEqOption.eq brokenEq (some 4#u8) (some 5#u8) = fail .panic := by
  simp_all [core.option.Option.Insts.CoreCmpPartialEqOption.eq,
    brokenEq]

theorem option_absent_skips_comparator :
    core.option.Option.Insts.CoreCmpPartialEqOption.eq brokenEq none none = ok true := by
  simp_all [core.option.Option.Insts.CoreCmpPartialEqOption.eq]

end AsciiHelpers101
