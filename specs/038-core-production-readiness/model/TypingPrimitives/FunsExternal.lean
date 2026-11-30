module
public import Aeneas
public import BehaviorCore.Types
@[expose] public section
open Aeneas Aeneas.Std Result ControlFlow Error
open behavior_core

/- Defined generic APIs, not free callbacks supplying a Core result. Native
   adequacy, resource/allocator premises, and exact reached instances must be
   admitted separately. Generated Core Types/Funs bodies are never edited. -/
def core.option.Option.Insts.CoreCmpPartialEqOption.eq
    {T : Type u} (comparison : core.cmp.PartialEq T T)
    (a b : Option T) : Result Bool :=
  match a, b with
  | some x, some y => comparison.eq x y
  | none, none => ok true
  | _, _ => ok false

def core.option.Option.Insts.CoreOpsTry_traitTry.branch
    {T : Type u} (value : Option T) :
    Result (core.ops.control_flow.ControlFlow (Option Never) T) :=
  match value with
  | some x => ok (.Continue x)
  | none => ok (.Break none)

def core.option.Option.Insts.CoreOpsTry_traitFromResidualOptionNever.from_residual
    (T : Type u) (value : Option Never) : Result (Option T) :=
  match value with
  | none => ok none
  | some impossible => nomatch impossible

def Box.Insts.CoreCmpPartialEqBox.ne
    {T : Type u} (_A : Type v) (comparison : core.cmp.PartialEq T T)
    (a b : T) : Result Bool := comparison.ne a b

def alloc.string.String.Insts.CoreCmpPartialEqString.eq
    (a b : String) : Result Bool := ok (decide (a = b))

def alloc.string.String.Insts.CoreCloneClone.clone
    (value : String) : Result String := ok value

def alloc.sync.Arc.Insts.CoreCloneClone.clone
    {T : Type u} {A : Type v} (_allocator : core.alloc.AllocatorClone A)
    (value : alloc.sync.Arc T) : Result (alloc.sync.Arc T) := ok value

def alloc.sync.Arc.Insts.CoreOpsDerefDeref.deref
    {T : Type u} (_A : Type v) (value : alloc.sync.Arc T) : Result T :=
  ok value.value

def alloc.sync.Arc.Insts.CoreCmpPartialEqArc.ne
    {T : Type u} (_A : Type v) (comparison : core.cmp.PartialEq T T)
    (a b : alloc.sync.Arc T) : Result Bool := comparison.ne a.value b.value

def alloc.sync.Arc.Insts.CoreCmpPartialEqArc.eq
    {T : Type u} (_A : Type v) (comparison : core.cmp.PartialEq T T)
    (a b : alloc.sync.Arc T) : Result Bool := comparison.eq a.value b.value
