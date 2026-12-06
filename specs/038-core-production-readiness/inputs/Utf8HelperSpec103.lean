module
public import BehaviorCore.Funs
public import AsciiStrings100
@[expose] public section
open Aeneas Aeneas.Std Result Error
namespace Utf8HelperSpec103

def byte (b : UInt8) : U8 := ⟨b.toBitVec⟩

def encoding (cs : List Char) : List U8 := (AsciiStrings100.bytes cs).map byte

def Represents (text : Str) (cs : List Char) : Prop := text.val = encoding cs

def unsignedChars (cs : List Char) : List Char :=
  if cs.head? = some '-' then cs.drop 1 else cs

def partsChars (cs : List Char) : List Char × Option (List Char) :=
  let k := cs.idxOf '.'
  if k < cs.length then (cs.take k, some (cs.drop (k + 1))) else (cs, none)

def FirstByteBoundary : Prop :=
  ∀ (b : UInt8), b.IsUTF8FirstByte → (byte b).val < 128 ∨ 192 ≤ (byte b).val

def PrefixBoundary : Prop :=
  ∀ (pre post : List Char) (text : Str), Represents text (pre ++ post) →
    AsciiHelpers101.boundary text (encoding pre).length = true

def Unsigned : Prop :=
  ∀ (cs : List Char) (text : Str), Represents text cs →
    ∃ (out : Str), behavior_core.decimal.ascii_decimal_unsigned text = ok out ∧
      Represents out (unsignedChars cs)

def Parts : Prop :=
  ∀ (cs : List Char) (text : Str), Represents text cs →
    (do
      let (p, q) ← behavior_core.decimal.ascii_decimal_parts text
      ok (p.val, q.map (fun s => s.val))) =
    ok (encoding (partsChars cs).1, (partsChars cs).2.map encoding)

end Utf8HelperSpec103
