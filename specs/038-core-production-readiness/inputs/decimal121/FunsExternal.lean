module
public import Aeneas
public import Constructor.Types

@[expose] public section

open Aeneas Aeneas.Std Result

namespace ConstructorText121

/-- The borrowed UTF-8 bytes represented by the extracted Rust string. -/
def bytes (s : Str) : ByteArray :=
  (s.val.map (fun b => UInt8.ofNat b.val)).toByteArray

/-- Representation model for copying a valid Rust str into an owned string.
Physical allocation is outside the returned text representation. -/
def copy (s : Str) : Result String :=
  Result.ofOption (String.fromUTF8? (bytes s)) .assertionFailure

theorem copy_exact (s : Str) (text : String) (h : bytes s = text.toByteArray) :
    copy s = ok text := by
  rw [copy, h, String.fromUTF8?]
  rw [dite_eq_left text.isValidUTF8]
  cases text
  rfl

end ConstructorText121

@[rust_fun
  "alloc::string::{core::convert::From<alloc::string::String, &'0 str>}::from"]
def alloc.string.String.Insts.CoreConvertFromShared0Str.from : Str → Result String :=
  ConstructorText121.copy

#print axioms ConstructorText121.copy_exact
