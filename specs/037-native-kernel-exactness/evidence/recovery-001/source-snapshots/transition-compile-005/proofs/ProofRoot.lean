import Representation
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
end Core037Proof
