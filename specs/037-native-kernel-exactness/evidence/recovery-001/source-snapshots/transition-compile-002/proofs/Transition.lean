import Execution
open Aeneas Aeneas.Std
namespace Core037Proof
open core037_kernel

 theorem child_member_model (s : State) (c : Child) (hc : c ∈ rawChildren s.children) :
    childModel c ∈ (worldModel s).children := List.mem_map.mpr ⟨c,hc,rfl⟩
 theorem write_models (s : State) (c : Child) (next revision : U64)
    (hs : Valid s) (hc : c ∈ rawChildren s.children) (ha : phase c.phase = .active)
    (hr : revision.val = c.revision.val+1) :
    ((rawChildren s.children).map (fun x => writeRow x c.id revision next)).map childModel =
      Core037Model.finishChildren (worldModel s).children (bytes c.id) next.val := by
  simp only [Core037Model.finishChildren,worldModel,List.map_map]
  apply List.map_congr_left
  intro x hx
  change childModel (writeRow x c.id revision next) = modelUpdate (childModel x) (bytes c.id) next.val
  by_cases he : bytes x.id = bytes c.id
  · have hm := model_member_id_unique (worldModel s).children (childModel x) (childModel c)
        hs.1.2.1 (child_member_model s x hx) (child_member_model s c hc) he
    have hrev : x.revision.val = c.revision.val := congrArg Core037Model.Child.revision hm
    have hph : phase x.phase = .active := (congrArg Core037Model.Child.phase hm).trans ha
    simp [writeRow,he,modelUpdate,childModel,hph,hrev,hr]
    rfl
  · simp [writeRow,he,modelUpdate,childModel]
 theorem candidate_world_changed (s : State) (c : Child) (next revision : U64)
    (hs : Valid s) (hc : c ∈ rawChildren s.children) (ha : phase c.phase = .active)
    (hr : revision.val = c.revision.val+1) :
    worldModel (candidateData s c next revision true).state =
      {worldModel s with children := Core037Model.finishChildren (worldModel s).children (bytes c.id) next.val, coordinate := {(worldModel s).coordinate with position := next.val}} := by
  rw [← write_models s c next revision hs hc ha hr]
  simp [worldModel,candidateData,coordinateModel]
 theorem candidate_world_unchanged (s : State) (c : Child) (next : U64)
    (hs : Valid s) (hc : c ∈ rawChildren s.children) (ht : phase c.phase = .terminal) :
    worldModel (candidateData s c next c.revision false).state =
      {worldModel s with children := Core037Model.finishChildren (worldModel s).children (bytes c.id) next.val, coordinate := {(worldModel s).coordinate with position := next.val}} := by
  have hu : Core037Model.finishChildren (worldModel s).children (bytes c.id) next.val = (worldModel s).children := by
    simpa only [childModel] using model_finish_terminal (worldModel s).children (childModel c) next.val hs.1.2.1 (child_member_model s c hc) ht
  rw [hu]
  rfl

 theorem candidate_views_model (s : State) (c : Child) (next revision : U64) (changed : Bool)
    (hs : Valid s) (hc : c ∈ rawChildren s.children) (hphase : changed = true ↔ phase c.phase = .active) :
    viewsModel (candidateData s c next revision changed).state.views =
      (worldModel s).parents.map (fun p => (p.id,
        Core037Model.activeCount (Core037Model.finishChildren (worldModel s).children (bytes c.id) next.val) p.id)) := by
  change viewsModel (ofViews ((rawViews s.views).map (fun p => viewStep p c.owner changed))) = _
  rw [viewsModel_step]
  change (viewsModel s.views).map (fun (p,n) => (p,if changed = true ∧ p = bytes c.owner then n-1 else n)) = _
  have hv : viewsModel s.views = (worldModel s).parents.map
      (fun p => (p.id,Core037Model.activeCount (worldModel s).children p.id)) := hs.2
  rw [hv,List.map_map]
  apply List.map_congr_left
  intro p hp
  have hcount := model_finish_count (worldModel s).children (childModel c) next.val p.id hs.1.2.1 (child_member_model s c hc)
  change (p.id,if changed = true ∧ p.id = bytes c.owner then
      Core037Model.activeCount (worldModel s).children p.id - 1 else Core037Model.activeCount (worldModel s).children p.id) = _
  apply congrArg (fun n => (p.id,n))
  cases changed with
  | false =>
    have hna : phase c.phase ≠ .active := by
      intro ha
      have hb := hphase.mpr ha
      cases hb
    simpa [childModel,hna] using hcount
  | true =>
    have ha := hphase.mp rfl
    by_cases he : p.id = bytes c.owner
    · simp only [he,and_self,ite_true]
      have hsum : Core037Model.activeCount (worldModel s).children p.id =
          Core037Model.activeCount (Core037Model.finishChildren (worldModel s).children (bytes c.id) next.val) p.id + 1 := by
        simpa [childModel,ha,he] using hcount
      omega
    · simpa [childModel,ha,he,Ne.symm he] using hcount
end Core037Proof
