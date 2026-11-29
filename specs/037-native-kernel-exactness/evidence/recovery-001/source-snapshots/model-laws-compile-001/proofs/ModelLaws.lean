import Representation
namespace Core037Proof
open Core037Model

def modelUpdate (c : Core037Model.Child) (id : Core037Model.Id) (next : Nat) : Core037Model.Child :=
  if c.id = id ∧ c.phase = .active then
    {c with phase := .terminal,revision := c.revision+1,createdAt := next} else c
@[simp] theorem model_finish_nil (id : Core037Model.Id) (next : Nat) :
    finishChildren [] id next = [] := by rfl
 theorem model_finish_cons (c : Core037Model.Child) (cs : List Core037Model.Child) (id : Core037Model.Id) (next : Nat) :
    finishChildren (c::cs) id next = modelUpdate c id next :: finishChildren cs id next := by rfl
 theorem model_count_cons (c : Core037Model.Child) (cs : List Core037Model.Child) (owner : Core037Model.Id) :
    activeCount (c::cs) owner = activeCount cs owner + (if c.phase = .active ∧ c.owner = owner then 1 else 0) := by
  cases h : c.phase <;> by_cases he : c.owner = owner <;> simp [activeCount,h,he,Nat.add_comm]
 theorem model_finish_no_id (cs : List Core037Model.Child) (id : Core037Model.Id) (next : Nat)
    (h : ∀ c ∈ cs, c.id ≠ id) : finishChildren cs id next = cs := by
  induction cs with
  | nil => rfl
  | cons c cs ih =>
    rw [model_finish_cons]
    have hh := h c (by simp)
    have ht : ∀ x ∈ cs, x.id ≠ id := fun x hx => h x (by simp [hx])
    rw [ih ht]
    simp [modelUpdate,hh]
 theorem model_finish_count (cs : List Core037Model.Child) (target : Core037Model.Child)
    (next : Nat) (owner : Core037Model.Id) (hn : (cs.map Core037Model.Child.id).Nodup) (hc : target ∈ cs) :
    activeCount cs owner = activeCount (finishChildren cs target.id next) owner +
      (if target.phase = .active ∧ target.owner = owner then 1 else 0) := by
  induction cs with
  | nil => simp at hc
  | cons c cs ih =>
    have hs := List.nodup_cons.mp hn
    rcases List.mem_cons.mp hc with he | ht
    · subst target
      have habsent : ∀ x ∈ cs, x.id ≠ c.id := by
        intro x hx heq
        apply hs.1
        exact List.mem_map.mpr ⟨x,hx,heq⟩
      rw [model_finish_cons,model_finish_no_id cs c.id next habsent,model_count_cons,model_count_cons]
      cases hp : c.phase <;> by_cases ho : c.owner = owner <;> simp [modelUpdate,hp,ho]
    · have hne : c.id ≠ target.id := by
        intro heq
        apply hs.1
        exact List.mem_map.mpr ⟨target,ht,heq.symm⟩
      have ihc := ih hs.2 ht
      rw [model_finish_cons,model_count_cons]
      have hrow : modelUpdate c target.id next = c := by simp [modelUpdate,hne]
      rw [hrow,model_count_cons]
      omega
 theorem model_update_id (c : Core037Model.Child) (id : Core037Model.Id) (next : Nat) :
    (modelUpdate c id next).id = c.id := by unfold modelUpdate; split <;> rfl
 theorem model_update_owner (c : Core037Model.Child) (id : Core037Model.Id) (next : Nat) :
    (modelUpdate c id next).owner = c.owner := by unfold modelUpdate; split <;> rfl
 theorem model_finish_ids (cs : List Core037Model.Child) (id : Core037Model.Id) (next : Nat) :
    (finishChildren cs id next).map Core037Model.Child.id = cs.map Core037Model.Child.id := by
  induction cs with
  | nil => rfl
  | cons c cs ih => simp [model_finish_cons,model_update_id,ih]
 theorem model_finish_ref_valid (w : Core037Model.World) (id : Core037Model.Id) (next : Nat)
    (h : RefValid w) : RefValid {w with children := finishChildren w.children id next,
      coordinate := {w.coordinate with position := next}} := by
  rcases h with ⟨hp,hc,href⟩
  refine ⟨hp,?_,?_⟩
  · simpa [model_finish_ids] using hc
  · intro c hc
    change c ∈ w.children.map (fun x => modelUpdate x id next) at hc
    rcases List.mem_map.mp hc with ⟨x,hx,heq⟩
    subst c
    rcases href x hx with ⟨p,hp,he⟩
    exact ⟨p,hp,(model_update_owner x id next) ▸ he⟩
end Core037Proof
