module
public import Aeneas.Std.Core.Iter
@[expose] public section
open Aeneas Aeneas.Std Result
namespace StdMapModel092

def dispatch {I A F B : Type}
    (it : core.iter.traits.iterator.Iterator I A)
    (callback : core.ops.function.FnMut F A B) (iter : I) (f : F) :
    Result (core.iter.adapters.map.Map I F) :=
  it.map callback iter f

theorem default_stores_fields {I F : Type} (iter : I) (f : F) :
    core.iter.traits.iterator.Iterator.map.default iter f =
      Result.ok (core.iter.adapters.map.Map.mk iter f) := by rfl

theorem default_instance_preserves_input {I A F B : Type}
    (next : I → Result (Option A × I))
    (callback : core.ops.function.FnMut F A B) (iter : I) (f : F) :
    dispatch ({next := next} : core.iter.traits.iterator.Iterator I A)
      callback iter f = Result.ok (core.iter.adapters.map.Map.mk iter f) := by rfl

theorem override_is_respected {I A F B : Type}
    (next : I → Result (Option A × I))
    (callback : core.ops.function.FnMut F A B) (iter : I) (f : F) :
    dispatch ({next := next, map := fun {_ _} _ _ _ => Result.fail .panic} :
        core.iter.traits.iterator.Iterator I A) callback iter f =
      Result.fail .panic := by rfl

end StdMapModel092
