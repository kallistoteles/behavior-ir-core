module
public import DecoderGuards.Funs
public import DecimalDecoderBounds122

@[expose] public section

open Aeneas Aeneas.Std Result rust_decimal

namespace DecimalGuards124

open DecimalDecoderBounds122 (wideThreshold)

private def narrowThreshold : U64 := U64.ofNatCore wideThreshold (by decide)

private def wideLimit : U128 := U128.ofNatCore (2^96) (by decide)

private theorem total {α : Type} (m : Result α) (post : α → Prop) (h : WP.spec m post) :
    ∃ r, m = ok r ∧ post r := by
  cases m using Result.cases with
  | ret x => exact ⟨x, rfl, (WP.spec_ok x).mp h⟩
  | vis e k => exact False.elim ((WP.spec_vis e k).mp h)
  | div => exact False.elim (WP.spec_div.mp h)

private theorem narrow_constant : constants.WILL_OVERFLOW_U64 = ok narrowThreshold := by
  obtain ⟨q,hq,hval⟩ := UScalar.div_spec core.num.U64.MAX (y := 10#u64) (by decide)
  let edge := UScalar.cast .U64 core.num.U8.MAX
  have hEdge : edge.val = 255 := rfl
  change q.val = (2^64 - 1) / 10 at hval
  have hs : edge.val ≤ q.val := by rw [hEdge,hval]; decide
  obtain ⟨z,hz,hzval,_⟩ := total _ _ (U64.sub_spec hs)
  have heq : z = narrowThreshold := by
    apply UScalar.eq_of_val_eq
    rw [hzval, hval, hEdge]
    exact (U64.ofNatCore_val_eq _).symm
  unfold constants.WILL_OVERFLOW_U64
  simp only [hq, Std.bind_ok, lift]
  exact hz.trans (congrArg ok heq)

private theorem wide_constant : constants.OVERFLOW_U96 = ok wideLimit := by
  unfold constants.OVERFLOW_U96
  rfl

/-- The actual narrow-library predicate selects the wide path exactly at the model threshold. -/
theorem narrow_guard (data : U64) :
    str.overflow_64 data = ok (decide (wideThreshold ≤ data.val)) := by
  unfold str.overflow_64
  rw [narrow_constant, Std.bind_ok]
  change ok (decide (narrowThreshold.val ≤ data.val)) = _
  rw [show narrowThreshold.val = wideThreshold from U64.ofNatCore_val_eq _]

/-- The actual wide-library predicate reports the 96-bit range boundary. -/
theorem wide_guard (data : U128) :
    str.overflow_128 data = ok (decide (2^96 ≤ data.val)) := by
  unfold str.overflow_128
  rw [wide_constant, Std.bind_ok]
  change ok (decide (wideLimit.val ≤ data.val)) = _
  rw [show wideLimit.val = 2^96 from U128.ofNatCore_val_eq _]

#print axioms DecimalGuards124.narrow_guard
#print axioms DecimalGuards124.wide_guard

end DecimalGuards124
