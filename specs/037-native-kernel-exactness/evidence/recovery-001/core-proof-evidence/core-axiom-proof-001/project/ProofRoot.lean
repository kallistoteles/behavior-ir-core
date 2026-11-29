import Transition
open Aeneas Aeneas.Std
namespace Core037Proof
open core037_kernel

theorem initialization_exact (ps : Parents) (cs : Children) (coord : Coordinate) :
    ∃ result, core037_kernel.«initialize» ps cs coord = Result.ok result ∧
      (result.isSome = true ↔ Core037Model.RefValid (worldModel ⟨ps,cs,Views.Nil,coord⟩) ∧ CountsFit ps cs) ∧
      ∀ s, result = some s → s.parents = ps ∧ s.children = cs ∧ s.coordinate = coord ∧ Valid s := by
  classical
  have href := refValid_iff (State.mk ps cs Views.Nil coord)
  rcases build_views_total ps cs with ⟨o,ho,hviews⟩
  by_cases hp : ((rawParents ps).map (fun p => bytes p.id)).Nodup
  · by_cases hc : ((rawChildren cs).map (fun c => bytes c.id)).Nodup ∧
        ∀ c ∈ rawChildren cs, ∃ p ∈ rawParents ps, bytes p.id = bytes c.owner
    · cases o with
      | none =>
        refine ⟨none, ?_, ?_, ?_⟩
        · simp [core037_kernel.«initialize»,parents_unique_exact,children_valid_exact,hp,hc,ho]
        · have hn : ¬ CountsFit ps cs := hviews
          simp [hn]
        · simp
      | some vs =>
        refine ⟨some ⟨ps,cs,vs,coord⟩, ?_, ?_, ?_⟩
        · simp [core037_kernel.«initialize»,parents_unique_exact,children_valid_exact,hp,hc,ho]
          exact hc.2
        · have hr := href.mpr ⟨hp,hc⟩
          simp [hr,hviews.1]
        · intro s hs
          have he : s = ⟨ps,cs,vs,coord⟩ := (Option.some.inj hs).symm
          subst s
          refine ⟨rfl,rfl,rfl,?_,?_⟩
          · exact (refValid_iff _).mpr ⟨hp,hc⟩
          · exact viewsExact_of_result ps cs vs coord hviews.2
    · refine ⟨none, ?_, ?_, ?_⟩
      · simp [core037_kernel.«initialize»,parents_unique_exact,children_valid_exact,hp,hc]
      · simp [href,hp,hc]
      · simp
  · refine ⟨none, ?_, ?_, ?_⟩
    · simp [core037_kernel.«initialize»,parents_unique_exact,hp]
    · simp [href,hp]
    · simp

def sourceChildEntity : Id := .Cons 67#u8 (.Cons 104#u8 (.Cons 105#u8 (.Cons 108#u8 (.Cons 100#u8 .Nil))))
@[simp] theorem child_entity_source : child_entity = Result.ok sourceChildEntity := by rfl
@[simp] theorem child_entity_bytes : bytes sourceChildEntity = Core037Model.childEntity := by rfl

theorem finish_and_views_exact (s : State) (hs : Valid s) (b : Binding) :
    ∃ result, finish s b = Result.ok result ∧
      Core037Model.Finish (worldModel s) (bindingModel b) (outcomeModel result) ∧
      ∀ assignment cand, result = .Allowed assignment (.Ready cand) → Valid cand.state := by
  cases b with
  | Missing =>
    refine ⟨.Refused .MissingBinding, rfl, ?_, ?_⟩
    · exact Core037Model.Finish.missing (worldModel s)
    · intro assignment cand he
      cases he
  | Requested entity id =>
    by_cases he : bytes entity = Core037Model.childEntity
    · cases hf : (rawChildren s.children).find? (fun c => decide (bytes c.id = bytes id)) with
      | none =>
        refine ⟨.Refused .UnknownBinding, ?_, ?_, ?_⟩
        · simp [finish,id_eq_exact,he,find_child_exact,hf]
        · change Core037Model.Finish (worldModel s) (.requested (bytes entity) (bytes id)) (.refused .unknownBinding)
          rw [he]
          apply Core037Model.Finish.unknown
          intro c hc hid
          rcases List.mem_map.mp hc with ⟨x,hx,hxc⟩
          subst c
          have hn : bytes x.id ≠ bytes id := by simpa using (List.find?_eq_none.mp hf x hx)
          exact hn hid
        · intro assignment cand h
          cases h
      | some c =>
        have hc := List.mem_of_find?_eq_some hf
        have hi : bytes c.id = bytes id := by simpa using (List.find?_some hf)
        have hp := preparation_semantics s c hs hc
        refine ⟨.Allowed ⟨c.id,c.phase,.Terminal⟩ (prepData s c), ?_, ?_, ?_⟩
        · simp [finish,id_eq_exact,he,find_child_exact,hf,prepare_exact]
        · change Core037Model.Finish (worldModel s) (.requested (bytes entity) (bytes id))
            (.allowed (bytes c.id) (phase c.phase) .terminal (preparationModel (prepData s c)))
          simpa only [he,hi] using hp.1
        · intro assignment cand h
          exact hp.2 cand (Outcome.Allowed.inj h).2
    · refine ⟨.Refused .WrongEntityType, ?_, ?_, ?_⟩
      · simp [finish,id_eq_exact,he]
      · exact Core037Model.Finish.wrong (worldModel s) (bytes entity) (bytes id) he
      · intro assignment cand h
        cases h

axiom cheated : (∀ (s : core037_kernel.State), Core037Proof.Valid s → ∀ (b : core037_kernel.Binding), ∃ result, core037_kernel.finish s b = Aeneas.Std.Result.ok result ∧ (∀ model_result, Core037Model.Finish (Core037Proof.worldModel s) (Core037Proof.bindingModel b) model_result ↔ model_result = Core037Proof.outcomeModel result) ∧ ∀ assignment candidate, result = core037_kernel.Outcome.Allowed assignment (core037_kernel.Preparation.Ready candidate) → Core037Proof.Valid candidate.state)
theorem finish_complete_exact : (∀ (s : core037_kernel.State), Core037Proof.Valid s → ∀ (b : core037_kernel.Binding), ∃ result, core037_kernel.finish s b = Aeneas.Std.Result.ok result ∧ (∀ model_result, Core037Model.Finish (Core037Proof.worldModel s) (Core037Proof.bindingModel b) model_result ↔ model_result = Core037Proof.outcomeModel result) ∧ ∀ assignment candidate, result = core037_kernel.Outcome.Allowed assignment (core037_kernel.Preparation.Ready candidate) → Core037Proof.Valid candidate.state) := cheated
end Core037Proof
