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
    · simp [he]
      have hsum : Core037Model.activeCount (worldModel s).children p.id =
          Core037Model.activeCount (Core037Model.finishChildren (worldModel s).children (bytes c.id) next.val) p.id + 1 := by
        simpa [childModel,ha,he] using hcount
      rw [he] at hsum
      omega
    · simpa [childModel,ha,he,Ne.symm he] using hcount

 theorem candidate_changed_valid (s : State) (c : Child) (next revision : U64)
    (hs : Valid s) (hc : c ∈ rawChildren s.children) (ha : phase c.phase = .active)
    (hr : revision.val = c.revision.val+1) : Valid (candidateData s c next revision true).state := by
  have hw := candidate_world_changed s c next revision hs hc ha hr
  constructor
  · rw [hw]
    exact model_finish_ref_valid (worldModel s) (bytes c.id) next.val hs.1
  · unfold Core037Model.ViewsExact
    rw [hw]
    exact candidate_views_model s c next revision true hs hc (by simp [ha])
 theorem candidate_unchanged_valid (s : State) (c : Child) (next : U64)
    (hs : Valid s) (hc : c ∈ rawChildren s.children) (ht : phase c.phase = .terminal) :
    Valid (candidateData s c next c.revision false).state := by
  have hw := candidate_world_unchanged s c next hs hc ht
  constructor
  · rw [hw]
    exact model_finish_ref_valid (worldModel s) (bytes c.id) next.val hs.1
  · unfold Core037Model.ViewsExact
    rw [hw]
    exact candidate_views_model s c next c.revision false hs hc (by simp [ht])
 theorem checked_succ_none (n : U64) (h : U64.checked_add n 1#u64 = none) : n.val = Core037Model.maxCounter := by
  have hs := U64.checked_add_bv_spec n 1#u64
  have hb := u64_bound n
  simp [h,U64.max_eq] at hs
  unfold Core037Model.maxCounter at hb ⊢
  omega
 theorem checked_succ_some (n next : U64) (h : U64.checked_add n 1#u64 = some next) :
    n.val < Core037Model.maxCounter ∧ next.val = n.val+1 := by
  have hs := U64.checked_add_bv_spec n 1#u64
  simp [h,U64.max_eq] at hs
  constructor
  · unfold Core037Model.maxCounter
    omega
  · exact hs.2.1

 theorem preparation_semantics (s : State) (c : Child) (hs : Valid s) (hc : c ∈ rawChildren s.children) :
    Core037Model.Finish (worldModel s) (.requested Core037Model.childEntity (bytes c.id))
      (.allowed (bytes c.id) (phase c.phase) .terminal (preparationModel (prepData s c))) ∧
    ∀ cand, prepData s c = .Ready cand → Valid cand.state := by
  have hcm := child_member_model s c hc
  unfold prepData
  cases hp : U64.checked_add s.coordinate.position 1#u64 with
  | none =>
    constructor
    · exact Core037Model.Finish.history (worldModel s) (childModel c) hcm (checked_succ_none _ hp)
    · intro cand he
      cases he
  | some next =>
    have hnext := checked_succ_some _ next hp
    have hnp : next.val = (worldModel s).coordinate.position+1 := hnext.2
    by_cases ha : phase c.phase = .active
    · simp only [if_pos ha]
      cases hr : U64.checked_add c.revision 1#u64 with
      | none =>
        constructor
        · exact Core037Model.Finish.revision (worldModel s) (childModel c) hcm hnext.1 ha (checked_succ_none _ hr)
        · intro cand he
          cases he
      | some revision =>
        have hrev := checked_succ_some _ revision hr
        constructor
        · change Core037Model.Finish (worldModel s) (.requested Core037Model.childEntity (bytes c.id))
            (.allowed (bytes c.id) (phase c.phase) .terminal
              (.ready (worldModel (candidateData s c next revision true).state) true))
          rw [candidate_world_changed s c next revision hs hc ha hrev.2,hnp]
          have hba : (Core037Model.Phase.active == Core037Model.Phase.active) = true := by decide
          simpa only [childModel,ha,hba] using
            Core037Model.Finish.ready (worldModel s) (childModel c) hcm hnext.1 (Or.inr hrev.1)
        · intro cand he
          have heq : cand = candidateData s c next revision true := (Preparation.Ready.inj he).symm
          subst cand
          exact candidate_changed_valid s c next revision hs hc ha hrev.2
    · have ht : phase c.phase = .terminal := by
        cases hpc : c.phase <;> simp [phase,hpc] at ha ⊢
      simp only [if_neg ha]
      constructor
      · change Core037Model.Finish (worldModel s) (.requested Core037Model.childEntity (bytes c.id))
          (.allowed (bytes c.id) (phase c.phase) .terminal
            (.ready (worldModel (candidateData s c next c.revision false).state) false))
        rw [candidate_world_unchanged s c next hs hc ht,hnp]
        have hba : (Core037Model.Phase.terminal == Core037Model.Phase.active) = false := by decide
        simpa only [childModel,ht,hba] using
          Core037Model.Finish.ready (worldModel s) (childModel c) hcm hnext.1 (Or.inl ht)
      · intro cand he
        have heq : cand = candidateData s c next c.revision false := (Preparation.Ready.inj he).symm
        subst cand
        exact candidate_unchanged_valid s c next hs hc ht
end Core037Proof
