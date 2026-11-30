module
public import Aeneas
@[expose] public section

/- Generic value abstractions for the private typing candidate only. These
   definitions are not an admission of their native/runtime correspondence.
   MaybeUninit is retained for the extracted dependency catalog; no read or
   initialization API is modeled here. Arc is used only for immutable complete
   nominal/enum declarations, never arbitrary shared mutable user objects. -/
inductive core.mem.maybe_uninit.MaybeUninit (T : Type u) where
  | uninitialized
  | initialized (value : T)

structure alloc.sync.Arc (T : Type u) where
  value : T
