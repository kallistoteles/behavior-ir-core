module
public import BehaviorCore.Funs
public import Init.Data.List.Find
@[expose] public section
open Aeneas Aeneas.Std Result Error
namespace AsciiHelpers102

abbrev dot :=
  behavior_core.decimal.ascii_decimal_parts.closure.Insts.CoreOpsFunctionFnMutTupleShared0U8Bool

theorem position_loop_exact :
    ∀ (slice : Slice U8) (xs : List U8) (i : Nat) (n : Usize),
      n.val + xs.length ≤ Usize.max →
      ∃ (o : Option Usize) (it : core.slice.iter.Iter U8),
        AsciiHelpers101.positionLoop dot slice xs i n () = ok (o, it) ∧
        o.map (fun v => v.val) =
          (if xs.idxOf (46#u8) < xs.length then some (n.val + xs.idxOf (46#u8)) else none) ∧
        it.slice = slice ∧ it.i = i + min (xs.idxOf (46#u8) + 1) xs.length := by
  rfl

theorem position_exact :
    ∀ (it : core.slice.iter.Iter U8),
      ∃ (o : Option Usize) (next : core.slice.iter.Iter U8),
        core.slice.iter.Iter.Insts.CoreIterTraitsIteratorIteratorSharedAT.position dot it () =
          ok (o, next) ∧
        o.map (fun v => v.val) =
          (if (it.slice.val.drop it.i).idxOf (46#u8) < (it.slice.val.drop it.i).length
           then some ((it.slice.val.drop it.i).idxOf (46#u8)) else none) ∧
        next.slice = it.slice ∧
        next.i = it.i + min ((it.slice.val.drop it.i).idxOf (46#u8) + 1)
          (it.slice.val.drop it.i).length := by
  rfl

theorem unsigned_branch :
    ∀ (text : Str), behavior_core.decimal.ascii_decimal_unsigned text =
      (if text.val.head? = some (45#u8) then
        if AsciiHelpers101.boundary text 1 then ok (text.drop (1#usize)) else fail .panic
       else ok text) := by
  rfl

theorem parts_bytes :
    ∀ (text : Str),
      (do
        let (p, q) ← behavior_core.decimal.ascii_decimal_parts text
        ok (p.val, q.map (fun s => s.val))) =
      (let j := text.val.idxOf (46#u8)
       if j < text.val.length then
         if AsciiHelpers101.boundary text (j + 1) then
           ok (text.val.take j, some (text.val.drop (j + 1)))
         else fail .panic
       else ok (text.val, none)) := by
  rfl

end AsciiHelpers102
