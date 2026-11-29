import ModelLaws
open Aeneas Aeneas.Std
namespace Core037Proof
open core037_kernel

def ofChildren : List Child → Children
  | [] => .Nil | c::cs => .Cons c (ofChildren cs)
def ofViews : List (Id × U64) → Views
  | [] => .Nil | (p,n)::vs => .Cons p n (ofViews vs)
@[simp] theorem rawChildren_ofChildren (cs : List Child) : rawChildren (ofChildren cs) = cs := by
  induction cs with | nil => rfl | cons c cs ih => simp [ofChildren,rawChildren,ih]
@[simp] theorem rawViews_ofViews (vs : List (Id × U64)) : rawViews (ofViews vs) = vs := by
  induction vs with | nil => rfl | cons p vs ih => cases p; simp [ofViews,rawViews,ih]
def writeRow (c : Child) (id : Id) (revision next : U64) : Child :=
  if bytes c.id = bytes id then {c with phase := .Terminal,revision := revision,created_at := next} else c
 theorem update_children_exact (cs : Children) (id : Id) (revision next : U64) :
    update_children cs id revision next = Result.ok
      (ofChildren ((rawChildren cs).map (fun c => writeRow c id revision next))) := by
  induction cs with
  | Nil => rw [update_children.eq_def]; rfl
  | Cons c cs ih =>
    rw [update_children.eq_def]
    dsimp only
    rw [id_eq_exact]
    by_cases h : bytes c.id = bytes id <;> simp [h,ih,ofChildren,rawChildren,writeRow]
def down (n : U64) : U64 := match U64.checked_sub n 1#u64 with | none => 0#u64 | some m => m
 theorem down_val (n : U64) : (down n).val = n.val - 1 := by
  have hs := U64.checked_sub_bv_spec n 1#u64
  cases hn : U64.checked_sub n 1#u64 with
  | none => simp [hn] at hs; simp [down,hn]; omega
  | some m => simp [hn] at hs; simp [down,hn]; exact hs.2.1

def viewStep (p : Id × U64) (owner : Id) (changed : Bool) : Id × U64 :=
  (p.1, if changed = true ∧ bytes p.1 = bytes owner then down p.2 else p.2)
 theorem update_views_exact (vs : Views) (owner : Id) (changed : Bool) :
    update_views vs owner changed = Result.ok (ofViews ((rawViews vs).map (fun p => viewStep p owner changed))) := by
  induction vs with
  | Nil => rw [update_views.eq_def]; rfl
  | Cons p n vs ih =>
    rw [update_views.eq_def]
    dsimp only
    cases changed with
    | false => simp [ih,rawViews,ofViews,viewStep]
    | true =>
      rw [id_eq_exact]
      by_cases h : bytes p = bytes owner
      · cases hn : U64.checked_sub n 1#u64 <;> simp [h,ih,rawViews,ofViews,viewStep,down,lift,hn]
      · simp [h,ih,rawViews,ofViews,viewStep]
 theorem viewsModel_step (vs : List (Id × U64)) (owner : Id) (changed : Bool) :
    viewsModel (ofViews (vs.map (fun p => viewStep p owner changed))) =
      (vs.map (fun (p,n) => (bytes p,n.val))).map
        (fun (p,n) => (p,if changed = true ∧ p = bytes owner then n-1 else n)) := by
  simp only [viewsModel,rawViews_ofViews,List.map_map]
  apply List.map_congr_left
  intro p hp
  cases p with
  | mk p n =>
    by_cases h : changed = true ∧ bytes p = bytes owner <;> simp [viewStep,h,down_val]

 theorem find_parent_exact (ps : Parents) (id : Id) :
    find_parent ps id = Result.ok ((rawParents ps).find? (fun p => decide (bytes p.id = bytes id))) := by
  induction ps with
  | Nil => rw [find_parent.eq_def]; simp [rawParents]
  | Cons p ps ih =>
    rw [find_parent.eq_def]
    dsimp only
    rw [id_eq_exact]
    by_cases h : bytes p.id = bytes id <;> simp [h,ih,rawParents]
 theorem view_count_exact (vs : Views) (id : Id) :
    view_count vs id = Result.ok (((rawViews vs).find? (fun p => decide (bytes p.1 = bytes id))).map Prod.snd) := by
  induction vs with
  | Nil => rw [view_count.eq_def]; simp [rawViews]
  | Cons p n vs ih =>
    rw [view_count.eq_def]
    dsimp only
    rw [id_eq_exact]
    by_cases h : bytes p = bytes id <;> simp [h,ih,rawViews]
 theorem public_projections_exact (s : State) (id : Id) :
    child s id = Result.ok ((rawChildren s.children).find? (fun c => decide (bytes c.id = bytes id))) ∧
    parent s id = Result.ok ((rawParents s.parents).find? (fun p => decide (bytes p.id = bytes id))) ∧
    position s = Result.ok s.coordinate.position ∧ coordinate s = Result.ok s.coordinate ∧
    active_count s id = Result.ok (((rawViews s.views).find? (fun p => decide (bytes p.1 = bytes id))).map Prod.snd) := by
  simp [child,parent,position,coordinate,active_count,find_child_exact,find_parent_exact,view_count_exact]

def candidateData (s : State) (c : Child) (next revision : U64) (changed : Bool) : Candidate :=
  ⟨⟨s.parents,
    if changed then ofChildren ((rawChildren s.children).map (fun x => writeRow x c.id revision next)) else s.children,
    ofViews ((rawViews s.views).map (fun p => viewStep p c.owner changed)),
    {s.coordinate with position := next}⟩,changed⟩
 theorem candidate_exact (s : State) (c : Child) (next revision : U64) (changed : Bool) :
    candidate s c next revision changed = Result.ok (candidateData s c next revision changed) := by
  cases changed <;> simp [candidate,candidateData,update_children_exact,update_views_exact]
def prepData (s : State) (c : Child) : Preparation :=
  match U64.checked_add s.coordinate.position 1#u64 with
  | none => .HistoryPositionExhausted
  | some next =>
    if phase c.phase = .active then
      match U64.checked_add c.revision 1#u64 with
      | none => .EntityRevisionExhausted
      | some revision => .Ready (candidateData s c next revision true)
    else .Ready (candidateData s c next c.revision false)
 theorem prepare_exact (s : State) (c : Child) : prepare s c = Result.ok (prepData s c) := by
  unfold prepare prepData
  cases hp : U64.checked_add s.coordinate.position 1#u64 with
  | none => simp [lift,hp]
  | some next =>
    simp only [lift,hp,bind_ok]
    rw [active_exact]
    by_cases h : phase c.phase = .active
    · cases hr : U64.checked_add c.revision 1#u64 <;> simp [h,lift,hr,candidate_exact]
    · simp [h,candidate_exact]
end Core037Proof
