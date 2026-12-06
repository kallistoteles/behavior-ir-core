module
public import DecimalExactModes123
public import DecimalConstructor121

@[expose] public section

open Aeneas Aeneas.Std Result

namespace DecimalComposition123

open DecimalCoefficientModel117 (partsView)
open DecimalConstructor121 (flagValue normalizedSign)

/-- The modeled original parser and the extracted scanner supply the same
components to the checked original constructor path on admitted inputs. -/
theorem accepted_constructor (text : Str) (admitted : DecimalLegacy115.legacyGate text.val) :
    ∃ p d, decimal_coefficient.parse_coefficient text = ok (some p) ∧
      DecimalExactModes123.parseModes text.val = some (partsView p) ∧
      rust_decimal.str.handle_data p.negative true p.magnitude (UScalar.cast .U8 p.scale) =
        ok (core.result.Result.Ok d) ∧
      d.lo.val = p.magnitude.val % 2^32 ∧
      d.mid.val = (p.magnitude.val / 2^32) % 2^32 ∧
      d.hi.val = p.magnitude.val / 2^64 ∧
      d.flags.val = flagValue p.scale.val (normalizedSign p.magnitude.val p.negative) := by
  obtain ⟨r, hr, hm, _⟩ := DecimalPayload119.generated_source_parts text
  have observed := hm.mpr admitted
  cases r with
  | none => simp at observed
  | some p =>
    have view : partsView p = DecimalPayload119.sourceParts text.val := Option.some.inj observed
    obtain ⟨magnitudeBound, scaleBound⟩ := DecimalDecoderBounds122.source_bounds text.val admitted
    rw [← view] at magnitudeBound scaleBound
    have mag : p.magnitude.val < 2^96 := lt_trans magnitudeBound (by decide)
    have scale : (UScalar.cast .U8 p.scale).val = p.scale.val := by
      rw [UScalar.cast_val_eq]
      change p.scale.val % 256 = p.scale.val
      exact Nat.mod_eq_of_lt (by change p.scale.val ≤ 28 at scaleBound; omega)
    have originalScale : p.scale.val ≤ 28 := scaleBound
    have safeScale : (UScalar.cast .U8 p.scale).val ≤ 28 := scale.symm ▸ originalScale
    obtain ⟨d, hc, lo, mid, hi, flags⟩ :=
      DecimalConstructor121.handle_data_exact p.negative p.magnitude (UScalar.cast .U8 p.scale) mag safeScale
    refine ⟨p,d,hr,?_,hc,lo,mid,hi,?_⟩
    · rw [DecimalExactModes123.admitted_modes_exact text.val admitted, view]
    · simpa only [scale] using flags

#print axioms DecimalComposition123.accepted_constructor

end DecimalComposition123
