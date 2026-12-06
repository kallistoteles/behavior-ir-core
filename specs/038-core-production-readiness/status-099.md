# Core038 status099 — native agreement, actual helper translation and scalar UTF-8 proof

2026-12-06 UTC. **Core is not production ready.** The full objective remains active:
15 tasks checked, 37 open. These counts are not a completion percentage.
Production Native954/quality022 is unchanged. The private099 candidate is not
integrated, and this work establishes no new product latency result.

## What changed

Relative to private098, two files replace three fixed ASCII character operations:
projection tests a dot byte; decimal parsing consumes one leading minus byte and
splits at the first dot byte. The complete candidate subject contains1,631 inputs,
SHA256 `48ffd881c6f3df0db5bcbab9de54424b89c4fd8b593a7da46683bb3e3317ec75`.
The inherited clone/consumer correspondence obligations remain open.

| Performed check | Actual result |
| --- | --- |
| Full original admission products, text and wire APIs | All202 cases agree;97 accepted/105 rejected;15,829,188-byte stream identical |
| Existing deterministic pretty / migration tests | 2 /9 passed |
| Original-versus-candidate scalar-context comparisons | 4,448,256 checks plus18 boundary strings, borrowed content/pointer checks,30 numeric cases with independent normalized/error expectations and complete baseline equality |
| Actual wrong-byte Rust source control | Rejected by the focused native tests |
| Strict complete admission graph acquisition | Passed;18 source files,710 local Structured bodies, no retained Pattern trait |
| Strict complete admission translation to Lean | Failed;87 primary diagnostics, zero generated files |
| Strict two-helper acquisition and translation | Passed; both actual roots retained; five generated files/34,247 bytes |
| Independently expected scalar UTF-8 laws | Three universal statements pass exact-type/axiom audit and fresh default-kernel replay over3,201 selected declarations |
| Wrong mathematical conclusion / corrupted exported proof | Both rejected with exit1 |

The full translation observed1,266/1,266 prepasses,126/669 globals and517/623
transparent functions before fatal failure. These counters do not prove complete
traversal. The87 primary diagnostics appear with174 wrapper records; twelve
message categories are not twelve established root causes or87 Core defects.

The helper translation is explicitly partial. It generates an external template
with **17 axiom declarations**, not an implemented external module. The20/20
progress counter is not the emitted declaration count. Whole-string first-match
and UTF-8 boundary preservation, concrete external-operation models, native
borrow/caller representation, projection/parser consumers and full Core
correspondence remain open. No absence from a failure roster establishes success.

## What the three mathematical statements establish

For every Lean Unicode scalar and every valid byte index in its actual UTF-8
encoding, a minus or dot byte must be at index0. A minus byte identifies exactly
`'-'`, and a dot byte identifies exactly `'.'`; each is a one-byte encoding.
These are universal scalar facts, not a proof of the complete Rust parser or a
complete string transition. The complete successful proof source is included below.

The three expectations were frozen before their proof implementation. A genuine
RED run rejected exactly the three unfinished proofs. An early environment setup
failure and an unavailable private SDK lemma remain failed attempts. A later
BVDecide experiment compiled but the unchanged axiom audit rejected six native
check axioms. The final source uses highest-bit equality and ordinary simplification.
Its only transitive axioms are `Classical.choice`, `Quot.sound` and `propext`.
A fresh default kernel rechecked the selected roots and their dependencies;
not every imported constant was independently rechecked in this increment.

Successful proof result SHA256:
`1e4a0d48b3cf30485f4253f58224eab6e3661e26abe04ea13a6899d8c6647c10`.
The actual wrong-conclusion control changes only the minus conclusion to plus;
Lean rejects the minus-typed witness at the frozen proof line. A separate invalid
exported-proof control is also rejected by the same default kernel.

The retained production endpoint cell with256 objects/history8 remains
p50=164.937ms / p95=197.334ms against50/100ms targets. These are previous
production-baseline measurements, not measurements of private099.

Next: connect these scalar facts to whole-string first-match/slicing and the
actual generated helpers, while continuing the failed full-source gate and every
language/action, Session/authority, observation/identity, durability/recovery,
lifecycle/performance and independent-release requirement.

This document is a research progress publication, with the exact scalar proof
source below. Complete097/098/099 source, tool and evidence packets remain local;
this is not publication of those packets, a release or a readiness claim.

## Exact successful scalar proof source

Source SHA256 `e50c777eafdd698041f8f5e6825f3ee39cb148cf968148e54708a86d08fc9ca9`.

```lean
module
public import Init.Data.String.Basic
public import Init.Omega
public import Init.Data.UInt.Bitwise
public import Init.Data.BitVec.Lemmas
@[expose] public section
namespace AsciiUtf8099

private theorem scalar_size_one (c : Char)
    (hi : 0 < (String.utf8EncodeChar c).length)
    (hb : (String.utf8EncodeChar c)[0] = (45 : UInt8) ∨
          (String.utf8EncodeChar c)[0] = (46 : UInt8)) : c.utf8Size = 1 := by
  rcases c.utf8Size_eq with hs | hs | hs | hs
  · exact hs
  · simp only [String.utf8EncodeChar_eq_cons_cons hs, List.getElem_cons_zero] at hb
    rcases hb with hb | hb
    all_goals
      have h := congrArg (fun b : UInt8 => b.toBitVec.getLsbD 7) hb
      simp at h
  · simp only [String.utf8EncodeChar_eq_cons_cons_cons hs, List.getElem_cons_zero] at hb
    rcases hb with hb | hb
    all_goals
      have h := congrArg (fun b : UInt8 => b.toBitVec.getLsbD 7) hb
      simp at h
  · simp only [String.utf8EncodeChar_eq_cons_cons_cons_cons hs, List.getElem_cons_zero] at hb
    rcases hb with hb | hb
    all_goals
      have h := congrArg (fun b : UInt8 => b.toBitVec.getLsbD 7) hb
      simp at h

theorem delimiter_not_inside_scalar :
    ∀ (c : Char) (i : Nat) (hi : i < (String.utf8EncodeChar c).length),
      (String.utf8EncodeChar c)[i] = (45 : UInt8) ∨
      (String.utf8EncodeChar c)[i] = (46 : UInt8) → i = 0 := by
  intro c i hi hb
  apply (UInt8.isUTF8FirstByte_getElem_utf8EncodeChar (hi := hi)).mp
  rcases hb with hb | hb
  · rw [hb]
    decide
  · rw [hb]
    decide

theorem minus_scalar_exact :
    ∀ (c : Char) (i : Nat) (hi : i < (String.utf8EncodeChar c).length),
      (String.utf8EncodeChar c)[i] = (45 : UInt8) →
      c = '-' ∧ i = 0 ∧ c.utf8Size = 1 := by
  intro c i hi hb
  have hi0 := delimiter_not_inside_scalar c i hi (Or.inl hb)
  subst i
  have hs : c.utf8Size = 1 := scalar_size_one c hi (Or.inl hb)
  have hl : (String.utf8EncodeChar c).length = 1 := by simp [hs]
  have he : String.utf8EncodeChar c = [45] := by
    simpa [hb] using List.eq_getElem_of_length_eq_one (String.utf8EncodeChar c) hl
  have hc : c = '-' := String.utf8EncodeChar_inj (he.trans (by decide))
  exact ⟨hc, rfl, hs⟩

theorem dot_scalar_exact :
    ∀ (c : Char) (i : Nat) (hi : i < (String.utf8EncodeChar c).length),
      (String.utf8EncodeChar c)[i] = (46 : UInt8) →
      c = '.' ∧ i = 0 ∧ c.utf8Size = 1 := by
  intro c i hi hb
  have hi0 := delimiter_not_inside_scalar c i hi (Or.inr hb)
  subst i
  have hs : c.utf8Size = 1 := scalar_size_one c hi (Or.inr hb)
  have hl : (String.utf8EncodeChar c).length = 1 := by simp [hs]
  have he : String.utf8EncodeChar c = [46] := by
    simpa [hb] using List.eq_getElem_of_length_eq_one (String.utf8EncodeChar c) hl
  have hc : c = '.' := String.utf8EncodeChar_inj (he.trans (by decide))
  exact ⟨hc, rfl, hs⟩

end AsciiUtf8099

```
