module
public import Stdmap091.Funs
@[expose] public section
open Aeneas Aeneas.Std Result

namespace StdMapStep091

abbrev State (I F : Type) := core.iter.adapters.map.Map I F

/-- Independent component-step contract. The input state contains both the
    iterator and callback state. Absence of an item preserves the callback state;
    presence sequences the callback after the iterator. Component failure or
    divergence is preserved by the same effectful bind, without an output oracle. -/
def expected {I F A B : Type}
    (advance : I → Result (Option A × I))
    (apply : F → A → Result (B × F)) (state : State I F) :
    Result (Option B × State I F) :=
  Aeneas.Std.bind (advance state.iter) fun pair =>
    Option.elim pair.1
      (Result.ok (none, ⟨pair.2, state.f⟩))
      (fun item => Aeneas.Std.bind (apply state.f item) fun result =>
        Result.ok (some result.1, ⟨pair.2, result.2⟩))

/-- The actual standard-library method emitted from the pinned Rust body. -/
theorem method_exact {I F A B : Type}
    (it : core.iter.traits.iterator.Iterator I A)
    (callback : core.ops.function.FnMut F A B) (state : State I F) :
    stdmap091.core.iter.adapters.map.Map.Insts.CoreIterTraitsIteratorIterator.next
      it callback state = expected it.next callback.call_mut state := by
  unfold stdmap091.core.iter.adapters.map.Map.Insts.CoreIterTraitsIteratorIterator.next expected
  apply congrArg (Aeneas.Std.bind (it.next state.iter))
  funext pair
  rcases pair with ⟨item, nextState⟩
  cases item with
  | none => rfl
  | some value =>
    apply congrArg (Aeneas.Std.bind (callback.call_mut state.f value))
    funext output
    rcases output with ⟨mapped, nextCallback⟩
    rfl

/-- The actual caller must return the method's exact result and updated state. -/
theorem wrapper_exact {I F A B : Type}
    (it : core.iter.traits.iterator.Iterator I A)
    (callback : core.ops.function.FnMut F A B) (state : State I F) :
    stdmap091.map_step it callback state = expected it.next callback.call_mut state := by
  simpa [stdmap091.map_step] using method_exact it callback state

theorem none_preserves_callback {I F A B : Type}
    (it : core.iter.traits.iterator.Iterator I A)
    (callback : core.ops.function.FnMut F A B) (state : State I F) (nextState : I)
    (hnext : it.next state.iter = Result.ok (none, nextState)) :
    stdmap091.map_step it callback state = Result.ok (none, ⟨nextState, state.f⟩) := by
  simpa [expected, hnext] using wrapper_exact it callback state

theorem some_updates_both {I F A B : Type}
    (it : core.iter.traits.iterator.Iterator I A)
    (callback : core.ops.function.FnMut F A B) (state : State I F)
    (item : A) (nextState : I) (value : B) (nextCallback : F)
    (hnext : it.next state.iter = Result.ok (some item, nextState))
    (hcallback : callback.call_mut state.f item = Result.ok (value, nextCallback)) :
    stdmap091.map_step it callback state = Result.ok (some value, ⟨nextState, nextCallback⟩) := by
  simpa [expected, hnext, hcallback] using wrapper_exact it callback state

theorem iterator_failure {I F A B : Type}
    (it : core.iter.traits.iterator.Iterator I A)
    (callback : core.ops.function.FnMut F A B) (state : State I F) (error : Error)
    (hnext : it.next state.iter = Result.fail error) :
    stdmap091.map_step it callback state = Result.fail error := by
  simpa [expected, hnext] using wrapper_exact it callback state

theorem callback_failure {I F A B : Type}
    (it : core.iter.traits.iterator.Iterator I A)
    (callback : core.ops.function.FnMut F A B) (state : State I F)
    (item : A) (nextState : I) (error : Error)
    (hnext : it.next state.iter = Result.ok (some item, nextState))
    (hcallback : callback.call_mut state.f item = Result.fail error) :
    stdmap091.map_step it callback state = Result.fail error := by
  simpa [expected, hnext, hcallback] using wrapper_exact it callback state

theorem iterator_divergence {I F A B : Type}
    (it : core.iter.traits.iterator.Iterator I A)
    (callback : core.ops.function.FnMut F A B) (state : State I F)
    (hnext : it.next state.iter = Result.div) :
    stdmap091.map_step it callback state = Result.div := by
  simpa [expected, hnext] using wrapper_exact it callback state

theorem none_independent_of_callback {I F A B : Type}
    (it : core.iter.traits.iterator.Iterator I A)
    (first second : core.ops.function.FnMut F A B) (state : State I F) (nextState : I)
    (hnext : it.next state.iter = Result.ok (none, nextState)) :
    stdmap091.map_step it first state = stdmap091.map_step it second state := by
  rw [none_preserves_callback it first state nextState hnext,
      none_preserves_callback it second state nextState hnext]

end StdMapStep091
