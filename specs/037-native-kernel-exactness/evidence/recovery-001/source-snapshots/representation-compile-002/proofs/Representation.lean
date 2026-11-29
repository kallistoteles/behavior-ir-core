import Equality
import Model
open Aeneas Aeneas.Std
namespace Core037Proof
open core037_kernel

def rawParents : Parents → List Parent
  | .Nil => []
  | .Cons p ps => p :: rawParents ps
def rawChildren : Children → List Child
  | .Nil => []
  | .Cons c cs => c :: rawChildren cs
def rawViews : Views → List (Id × U64)
  | .Nil => []
  | .Cons p n vs => (p,n) :: rawViews vs

def parentPhase : ParentPhase → Core037Model.ParentPhase
  | .Open => .open | .Gone => .gone | .Abandoned => .abandoned
def phase : Phase → Core037Model.Phase
  | .Active => .active | .Terminal => .terminal
def parentModel (p : Parent) : Core037Model.Parent :=
  ⟨bytes p.id, parentPhase p.phase, p.revision.val, p.created_at.val, p.frame.val⟩
def childModel (c : Child) : Core037Model.Child :=
  ⟨bytes c.id, bytes c.owner, phase c.phase, c.revision.val, c.created_at.val, c.frame.val⟩
def digestModel (d : Digest) : List Nat := [d.a.val,d.b.val,d.c.val,d.d.val]
def coordinateModel (c : Coordinate) : Core037Model.Coordinate :=
  ⟨digestModel c.lineage, digestModel c.record, digestModel c.state,c.position.val⟩
def worldModel (s : State) : Core037Model.World :=
  ⟨(rawParents s.parents).map parentModel,(rawChildren s.children).map childModel,coordinateModel s.coordinate⟩
def viewsModel (vs : Views) : List (Core037Model.Id × Nat) :=
  (rawViews vs).map (fun (p,n) => (bytes p,n.val))
def Valid (s : State) : Prop := Core037Model.RefValid (worldModel s) ∧
  Core037Model.ViewsExact (worldModel s) (viewsModel s.views)
def CountsFit (ps : Parents) (cs : Children) : Prop :=
  ∀ p ∈ rawParents ps, Core037Model.activeCount ((rawChildren cs).map childModel) (bytes p.id) ≤ Core037Model.maxCounter
def bindingModel : Binding → Core037Model.Binding
  | .Missing => .missing | .Requested e i => .requested (bytes e) (bytes i)
def refusalModel : Refusal → Core037Model.Refusal
  | .MissingBinding => .missingBinding | .WrongEntityType => .wrongEntityType | .UnknownBinding => .unknownBinding
def preparationModel : Preparation → Core037Model.Preparation
  | .HistoryPositionExhausted => .historyPositionExhausted
  | .EntityRevisionExhausted => .entityRevisionExhausted
  | .Ready c => .ready (worldModel c.state) c.version_changed
def outcomeModel : Outcome → Core037Model.Outcome
  | .Refused r => .refused (refusalModel r)
  | .Allowed a p => .allowed (bytes a.id) (phase a.old) (phase a.new) (preparationModel p)

@[simp] theorem copy_id_exact (a : Id) : copy_id a = Result.ok a := by
  induction a with
  | Nil => rw [copy_id.eq_def]
  | Cons x xs ih => rw [copy_id.eq_def]; simp [ih]
@[simp] theorem copy_phase_exact (p : Phase) : copy_phase p = Result.ok p := by cases p <;> rfl
@[simp] theorem copy_parent_phase_exact (p : ParentPhase) : copy_parent_phase p = Result.ok p := by cases p <;> rfl
@[simp] theorem copy_parent_exact (p : Parent) : copy_parent p = Result.ok p := by simp [copy_parent]
@[simp] theorem copy_child_exact (c : Child) : copy_child c = Result.ok c := by simp [copy_child]
@[simp] theorem copy_digest_exact (d : Digest) : copy_digest d = Result.ok d := by rfl
@[simp] theorem copy_parents_exact (ps : Parents) : copy_parents ps = Result.ok ps := by
  induction ps with
  | Nil => rw [copy_parents.eq_def]
  | Cons p ps ih => rw [copy_parents.eq_def]; simp [ih]
@[simp] theorem copy_children_exact (cs : Children) : copy_children cs = Result.ok cs := by
  induction cs with
  | Nil => rw [copy_children.eq_def]
  | Cons c cs ih => rw [copy_children.eq_def]; simp [ih]

 theorem parent_exists_exact (ps : Parents) (id : Id) :
    parent_exists ps id = Result.ok (decide (∃ p ∈ rawParents ps, bytes p.id = bytes id)) := by
  induction ps with
  | Nil => rw [parent_exists.eq_def]; simp [rawParents]
  | Cons p ps ih =>
    rw [parent_exists.eq_def]
    dsimp only
    rw [id_eq_exact]
    by_cases h : bytes p.id = bytes id <;> simp [h,ih,rawParents]
 theorem child_exists_exact (cs : Children) (id : Id) :
    child_exists cs id = Result.ok (decide (∃ c ∈ rawChildren cs, bytes c.id = bytes id)) := by
  induction cs with
  | Nil => rw [child_exists.eq_def]; simp [rawChildren]
  | Cons c cs ih =>
    rw [child_exists.eq_def]
    dsimp only
    rw [id_eq_exact]
    by_cases h : bytes c.id = bytes id <;> simp [h,ih,rawChildren]
 theorem find_child_exact (cs : Children) (id : Id) :
    find_child cs id = Result.ok ((rawChildren cs).find? (fun c => decide (bytes c.id = bytes id))) := by
  induction cs with
  | Nil => rw [find_child.eq_def]; simp [rawChildren]
  | Cons c cs ih =>
    rw [find_child.eq_def]
    dsimp only
    rw [id_eq_exact]
    by_cases h : bytes c.id = bytes id <;> simp [h,ih,rawChildren]
 theorem parents_unique_exact (ps : Parents) :
    parents_unique ps = Result.ok (decide (((rawParents ps).map (fun p => bytes p.id)).Nodup)) := by
  induction ps with
  | Nil => rw [parents_unique.eq_def]; simp [rawParents]
  | Cons p ps ih =>
    rw [parents_unique.eq_def]
    dsimp only
    rw [parent_exists_exact]
    by_cases h : ∃ q ∈ rawParents ps, bytes q.id = bytes p.id
    · simp [h,rawParents,List.mem_map]
    · simp [h,ih,rawParents,List.mem_map]
 theorem children_valid_exact (cs : Children) (ps : Parents) :
    children_valid cs ps = Result.ok (decide
      (((rawChildren cs).map (fun c => bytes c.id)).Nodup ∧
       ∀ c ∈ rawChildren cs, ∃ p ∈ rawParents ps, bytes p.id = bytes c.owner)) := by
  induction cs with
  | Nil => rw [children_valid.eq_def]; simp [rawChildren]
  | Cons c cs ih =>
    rw [children_valid.eq_def]
    dsimp only
    rw [parent_exists_exact]
    by_cases hp : ∃ p ∈ rawParents ps, bytes p.id = bytes c.owner
    · simp only [hp,decide_true,Result.bind_ok,ite_true]
      rw [child_exists_exact]
      by_cases hc : ∃ d ∈ rawChildren cs, bytes d.id = bytes c.id
      · simp [hc,rawChildren,List.mem_map]
      · simp [hc,ih,rawChildren,List.mem_map,hp]
    · simp [hp,rawChildren]
end Core037Proof
