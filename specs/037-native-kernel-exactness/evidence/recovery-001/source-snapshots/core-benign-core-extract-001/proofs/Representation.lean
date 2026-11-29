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
    · simp only [hp,decide_true,bind_ok,ite_true]
      rw [child_exists_exact]
      by_cases hc : ∃ d ∈ rawChildren cs, bytes d.id = bytes c.id
      · simp [hc,rawChildren,List.mem_map]
      · simp [hc,ih,rawChildren,List.mem_map,hp]
    · simp [hp,rawChildren]

def countNat (cs : Children) (owner : Id) : Nat :=
  Core037Model.activeCount ((rawChildren cs).map childModel) (bytes owner)
def CountResult (n : Nat) (o : Option U64) : Prop :=
  match o with | none => Core037Model.maxCounter < n | some v => v.val = n
@[simp] theorem active_exact (p : Phase) : active p = Result.ok (decide (phase p = .active)) := by cases p <;> rfl
@[simp] theorem countNat_nil (owner : Id) : countNat .Nil owner = 0 := by rfl
 theorem countNat_cons (c : Child) (cs : Children) (owner : Id) :
    countNat (.Cons c cs) owner =
      if bytes c.owner = bytes owner ∧ phase c.phase = .active then countNat cs owner + 1 else countNat cs owner := by
  cases h : c.phase <;> by_cases he : bytes c.owner = bytes owner <;> simp [countNat,Core037Model.activeCount,rawChildren,childModel,phase,h,Nat.add_comm,he]
 theorem count_children_total (cs : Children) (owner : Id) :
    ∃ o, count_children cs owner = Result.ok o ∧ CountResult (countNat cs owner) o := by
  induction cs with
  | Nil => refine ⟨some 0#u64, ?_, ?_⟩; rw [count_children.eq_def]; rfl
  | Cons c cs ih =>
    rcases ih with ⟨o,ho,h⟩
    rw [count_children.eq_def]
    dsimp only
    rw [ho]
    cases o with
    | none =>
      refine ⟨none, by simp, ?_⟩
      simp only [CountResult] at h ⊢
      rw [countNat_cons]
      split <;> omega
    | some n =>
      dsimp only [CountResult] at h
      simp only [bind_ok]
      rw [id_eq_exact]
      by_cases he : bytes c.owner = bytes owner
      · simp only [he,decide_true,bind_ok,ite_true]
        rw [active_exact]
        by_cases ha : phase c.phase = .active
        · simp only [ha,decide_true,bind_ok,ite_true]
          have hs := U64.checked_add_bv_spec n 1#u64
          cases hn : U64.checked_add n 1#u64 with
          | none =>
            refine ⟨none, by simp, ?_⟩
            simp [hn] at hs
            simp [CountResult,countNat_cons,he,ha,Core037Model.maxCounter] 
            simpa [U64.max_eq,h] using hs
          | some v =>
            refine ⟨some v, by simp, ?_⟩
            simp [hn] at hs
            simp [CountResult,countNat_cons,he,ha]
            simpa [U64.max_eq,h] using hs.2.1
        · refine ⟨some n, ?_, ?_⟩
          · simp [ha]
          · simpa [CountResult,countNat_cons,he,ha] using h
      · refine ⟨some n, ?_, ?_⟩
        · simp [he]
        · simpa [CountResult,countNat_cons,he] using h

 theorem u64_bound (n : U64) : n.val ≤ Core037Model.maxCounter := by
  have h : n.val < 18446744073709551616 := n.hBounds
  unfold Core037Model.maxCounter
  omega
@[simp] theorem countsFit_nil (cs : Children) : CountsFit .Nil cs := by simp [CountsFit,rawParents]
@[simp] theorem countsFit_cons (p : Parent) (ps : Parents) (cs : Children) :
    CountsFit (.Cons p ps) cs ↔ countNat cs p.id ≤ Core037Model.maxCounter ∧ CountsFit ps cs := by
  simp [CountsFit,rawParents,countNat]
def ViewResult (ps : Parents) (cs : Children) (o : Option Views) : Prop :=
  match o with
  | none => ¬ CountsFit ps cs
  | some vs => CountsFit ps cs ∧ viewsModel vs = (rawParents ps).map (fun p => (bytes p.id,countNat cs p.id))
 theorem build_views_total (ps : Parents) (cs : Children) :
    ∃ o, build_views ps cs = Result.ok o ∧ ViewResult ps cs o := by
  induction ps with
  | Nil =>
    refine ⟨some .Nil, ?_, ?_⟩
    · rw [build_views.eq_def]
    · simp [ViewResult,viewsModel,rawViews,rawParents]
  | Cons p ps ih =>
    rcases count_children_total cs p.id with ⟨n,hn,hcount⟩
    rcases ih with ⟨v,hv,hviews⟩
    rw [build_views.eq_def]
    dsimp only
    rw [hn]
    simp only [bind_ok]
    rw [hv]
    cases n with
    | none =>
      refine ⟨none, by simp, ?_⟩
      simp only [CountResult] at hcount
      simp [ViewResult]
      omega
    | some n =>
      dsimp only [CountResult] at hcount
      cases v with
      | none =>
        refine ⟨none, by simp, ?_⟩
        dsimp only [ViewResult] at hviews
        simp [ViewResult,hviews]
      | some vs =>
        refine ⟨some (.Cons p.id n vs), by simp, ?_⟩
        dsimp only [ViewResult] at hviews ⊢
        constructor
        · exact (countsFit_cons p ps cs).mpr ⟨hcount ▸ u64_bound n,hviews.1⟩
        · change (bytes p.id,n.val) :: viewsModel vs =
            (bytes p.id,countNat cs p.id) :: (rawParents ps).map (fun q => (bytes q.id,countNat cs q.id))
          rw [hcount,hviews.2]

 theorem refValid_iff (s : State) :
    Core037Model.RefValid (worldModel s) ↔
    ((rawParents s.parents).map (fun p => bytes p.id)).Nodup ∧
    ((rawChildren s.children).map (fun c => bytes c.id)).Nodup ∧
    ∀ c ∈ rawChildren s.children, ∃ p ∈ rawParents s.parents, bytes p.id = bytes c.owner := by
  simp [Core037Model.RefValid,worldModel,parentModel,childModel,List.map_map,Function.comp_def]
 theorem viewsExact_of_result (ps : Parents) (cs : Children) (vs : Views) (coord : Coordinate)
    (h : viewsModel vs = (rawParents ps).map (fun p => (bytes p.id,countNat cs p.id))) :
    Core037Model.ViewsExact (worldModel ⟨ps,cs,vs,coord⟩) (viewsModel vs) := by
  simpa [Core037Model.ViewsExact,worldModel,parentModel,countNat,List.map_map,Function.comp_def] using h
end Core037Proof
