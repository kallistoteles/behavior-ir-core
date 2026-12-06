module
public import Aeneas
public import BehaviorCore.Types
@[expose] public section
open Aeneas Aeneas.Std Result Error

namespace AsciiHelpers101

/-- Rust str::is_char_boundary on the byte view. Native callers must supply
    a live valid UTF8 str; this predicate does not establish that premise. -/
def boundary (s : Str) (i : Nat) : Bool :=
  if i = 0 ∨ i = s.val.length then true
  else match s.val[i]? with
  | none => false
  | some b => decide (b.val < 128 ∨ 192 ≤ b.val)

/-- The callback state is consumed internally, exactly as FnMut passed by value.
    The returned iterator has consumed the found element. The counter is relative
    to the initial iterator, and each unsuccessful callback precedes checked +1. -/
def positionLoop {T P : Type _} (f : core.ops.function.FnMut P T Bool)
    (slice : Slice T) : List T → Nat → Usize → P →
      Result ((Option Usize) × core.slice.iter.Iter T)
  | [], i, _, _ => ok (none, { slice, i })
  | x :: xs, i, n, p => do
    let (b, p') ← f.call_mut p x
    if b then ok (some n, { slice, i := i + 1 })
    else
      let n' ← n + 1#usize
      positionLoop f slice xs (i + 1) n' p'

end AsciiHelpers101

def core.option.Option.Insts.CoreCmpPartialEqOption.eq
    {T : Type _} (inst : core.cmp.PartialEq T T) :
    Option T → Option T → Result Bool
  | none, none => ok true
  | some x, some y => inst.eq x y
  | _, _ => ok false

def core.slice.iter.Iter.Insts.CoreIterTraitsIteratorIteratorSharedAT.position
    {T P : Type _} (f : core.ops.function.FnMut P T Bool)
    (it : core.slice.iter.Iter T) (p : P) :
    Result ((Option Usize) × core.slice.iter.Iter T) :=
  AsciiHelpers101.positionLoop f it.slice (it.slice.val.drop it.i) it.i 0#usize p

def core.slice.Slice.first {T : Type _} (s : Slice T) : Result (Option T) :=
  ok s.val.head?

def core.str.Str.as_bytes (s : Str) : Result (Slice U8) := ok s

def Str.Insts.CoreOpsIndexIndex.index {I O : Type _}
    (inst : core.slice.index.SliceIndex I Str O) (s : Str) (i : I) : Result O :=
  inst.index i s

def core.ops.range.RangeToUsize.Insts.CoreSliceIndexSliceIndexStrStr.index
    (r : core.ops.range.RangeTo Usize) (s : Str) : Result Str :=
  if AsciiHelpers101.boundary s r.end.val then
    ok (.from (s.val.take r.end.val) (by
      have h := s.property
      simp only [List.length_take]
      omega))
  else fail .panic

def core.ops.range.RangeFromUsize.Insts.CoreSliceIndexSliceIndexStrStr.index
    (r : core.ops.range.RangeFrom Usize) (s : Str) : Result Str :=
  if AsciiHelpers101.boundary s r.start.val then ok (s.drop r.start)
  else fail .panic

/- Explicitly unsupported extension for ten fields present in the generated trait
   dictionaries. The two immutable helpers never select these fields. No claim
   is made about Rust get/get_mut/index_mut/raw-pointer APIs by these definitions.
   Their irrelevance must follow from the eventual complete helper laws. -/
def core.ops.range.RangeToUsize.Insts.CoreSliceIndexSliceIndexStrStr.get
    (_ : core.ops.range.RangeTo Usize) (_ : Str) : Result (Option Str) := fail .undef

def core.ops.range.RangeToUsize.Insts.CoreSliceIndexSliceIndexStrStr.get_mut
    (_ : core.ops.range.RangeTo Usize) (_ : Str) :
    Result ((Option Str) × (Option Str → Str)) := fail .undef

def core.ops.range.RangeToUsize.Insts.CoreSliceIndexSliceIndexStrStr.get_unchecked
    (_ : core.ops.range.RangeTo Usize) (_ : ConstRawPtr Str) :
    Result (ConstRawPtr Str) := fail .undef

def core.ops.range.RangeToUsize.Insts.CoreSliceIndexSliceIndexStrStr.get_unchecked_mut
    (_ : core.ops.range.RangeTo Usize) (_ : MutRawPtr Str) :
    Result (MutRawPtr Str) := fail .undef

def core.ops.range.RangeToUsize.Insts.CoreSliceIndexSliceIndexStrStr.index_mut
    (_ : core.ops.range.RangeTo Usize) (_ : Str) :
    Result (Str × (Str → Str)) := fail .undef

def core.ops.range.RangeFromUsize.Insts.CoreSliceIndexSliceIndexStrStr.get
    (_ : core.ops.range.RangeFrom Usize) (_ : Str) : Result (Option Str) := fail .undef

def core.ops.range.RangeFromUsize.Insts.CoreSliceIndexSliceIndexStrStr.get_mut
    (_ : core.ops.range.RangeFrom Usize) (_ : Str) :
    Result ((Option Str) × (Option Str → Str)) := fail .undef

def core.ops.range.RangeFromUsize.Insts.CoreSliceIndexSliceIndexStrStr.get_unchecked
    (_ : core.ops.range.RangeFrom Usize) (_ : ConstRawPtr Str) :
    Result (ConstRawPtr Str) := fail .undef

def core.ops.range.RangeFromUsize.Insts.CoreSliceIndexSliceIndexStrStr.get_unchecked_mut
    (_ : core.ops.range.RangeFrom Usize) (_ : MutRawPtr Str) :
    Result (MutRawPtr Str) := fail .undef

def core.ops.range.RangeFromUsize.Insts.CoreSliceIndexSliceIndexStrStr.index_mut
    (_ : core.ops.range.RangeFrom Usize) (_ : Str) :
    Result (Str × (Str → Str)) := fail .undef
