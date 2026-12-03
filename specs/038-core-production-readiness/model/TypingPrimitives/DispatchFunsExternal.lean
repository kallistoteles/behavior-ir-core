module
public import BehaviorCore.Types
@[expose] public section
open Aeneas Aeneas.Std

/- Explicit immutable value view for the extracted Arc dereference. The pinned
   Rust body returns &self.inner().data. Native allocation/lifetime/heap and
   compiler correspondence remain separate obligations; no dispatch decision
   or application result is supplied by this primitive. -/
@[rust_fun
  "alloc::sync::{core::ops::deref::Deref<alloc::sync::Arc<@T>, @T>}::deref"]
def alloc.sync.Arc.Insts.CoreOpsDerefDeref.deref
    {T : Type _} (_A : Type _) (value : alloc.sync.Arc T) : Aeneas.Std.Result T :=
  .ok value.value
