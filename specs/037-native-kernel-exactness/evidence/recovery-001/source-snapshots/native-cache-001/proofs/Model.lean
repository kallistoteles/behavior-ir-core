import Aeneas
namespace Core037Model
abbrev Id := List Nat
inductive ParentPhase where | open | gone | abandoned deriving DecidableEq
inductive Phase where | active | terminal deriving DecidableEq
structure Parent where
  id : Id
  phase : ParentPhase
  revision : Nat
  createdAt : Nat
  frame : Nat
structure Child where
  id : Id
  owner : Id
  phase : Phase
  revision : Nat
  createdAt : Nat
  frame : Nat
structure Coordinate where
  lineage : List Nat
  record : List Nat
  state : List Nat
  position : Nat
structure World where
  parents : List Parent
  children : List Child
  coordinate : Coordinate
def maxCounter : Nat := 18446744073709551615
def RefValid (w : World) : Prop :=
  (w.parents.map Parent.id).Nodup ∧ (w.children.map Child.id).Nodup ∧
  ∀ c ∈ w.children, ∃ p ∈ w.parents, p.id = c.owner
def activeCount (cs : List Child) (owner : Id) : Nat :=
  (cs.filter (fun c => c.owner == owner && c.phase == .active)).length
def ViewsExact (w : World) (views : List (Id × Nat)) : Prop :=
  views = w.parents.map (fun p => (p.id, activeCount w.children p.id))
def finishChildren (cs : List Child) (target : Id) (next : Nat) : List Child :=
  cs.map (fun c => if c.id = target ∧ c.phase = .active then
    { c with phase := .terminal, revision := c.revision + 1, createdAt := next } else c)
inductive Binding where | missing | requested (entity id : Id)
inductive Refusal where | missingBinding | wrongEntityType | unknownBinding
inductive Preparation where
  | historyPositionExhausted | entityRevisionExhausted
  | ready (world : World) (versionChanged : Bool)
inductive Outcome where
  | refused (why : Refusal)
  | allowed (target : Id) (old : Phase) (new : Phase) (preparation : Preparation)
def childEntity : Id := [67,104,105,108,100]
-- Independent list/map meaning: no generated/native functions occur here.
inductive Finish : World → Binding → Outcome → Prop where
  | missing (w) : Finish w .missing (.refused .missingBinding)
  | wrong (w e i) (h : e ≠ childEntity) : Finish w (.requested e i) (.refused .wrongEntityType)
  | unknown (w i) (h : ∀ c ∈ w.children, c.id ≠ i) :
      Finish w (.requested childEntity i) (.refused .unknownBinding)
  | history (w c) (hc : c ∈ w.children) (h : w.coordinate.position = maxCounter) :
      Finish w (.requested childEntity c.id)
        (.allowed c.id c.phase .terminal .historyPositionExhausted)
  | revision (w c) (hc : c ∈ w.children) (hp : w.coordinate.position < maxCounter)
      (ha : c.phase = .active) (hr : c.revision = maxCounter) :
      Finish w (.requested childEntity c.id)
        (.allowed c.id c.phase .terminal .entityRevisionExhausted)
  | ready (w c) (hc : c ∈ w.children) (hp : w.coordinate.position < maxCounter)
      (hr : c.phase = .terminal ∨ c.revision < maxCounter) :
      Finish w (.requested childEntity c.id)
        (.allowed c.id c.phase .terminal (.ready
          { w with children := finishChildren w.children c.id (w.coordinate.position+1),
                   coordinate := { w.coordinate with position := w.coordinate.position+1 } }
          (c.phase == .active)))
end Core037Model
