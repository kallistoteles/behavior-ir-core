# Core038 status100 — whole-string UTF-8 facts

2026-12-06 UTC. **Core is not production ready.** The full objective remains active:
15 tasks checked,37 open. These counts are not a completion percentage.
Production Native954/quality022 and the private099 Rust candidate are unchanged.
No new product latency result or integration is established.

## Actual result

Nine independent expectations were frozen before their proof implementation.
A genuine RED run rejected exactly the nine unfinished proofs. Final002 compiles
the unchanged scalar099 parent and the new string module with empty compiler
stdout/stderr, then passes exact expected-type and axiom checks and fresh default-
kernel replay over4,035 selected declarations. The only transitive axioms are
Classical.choice,Quot.sound and propext. Not every imported constant was independently
rechecked in this increment. Both independent Spec and Standards reviews passed.

| Checked statement | Meaning |
| --- | --- |
| bytes_eq_actual_encoder | The character-list byte view equals the actual SDK UTF-8 encoder followed by toList |
| minus_membership | A minus byte occurs exactly when the minus character occurs |
| dot_membership | A dot byte occurs exactly when the dot character occurs |
| first_dot_index | The first dot byte is at the byte length of the character prefix before the first dot |
| first_dot_slices | Byte prefixes/suffixes equal the encodings of the corresponding character prefixes/suffixes |
| unsigned_exact | Remove exactly one leading minus, and preserve everything else |
| utf8_output_boundaries | The split views and unsigned result have valid UTF-8 String witnesses |
| first_dot_index_bound | When a dot exists and input length is bounded, index+1 remains within that bound |
| first_dot_option | A split exists in byte space exactly when it exists in character space, with the same contents |

The statements quantify over arbitrary Unicode scalar lists or Strings, including
empty input, absent/leading/trailing/repeated dots and repeated minus characters.
The index bound assumes only input-length bound and dot presence. Arithmetic is
logical Nat arithmetic here; actual native width/caller/span obligations remain.

A false conclusion adding1 to the checked first-dot index is rejected with a single
type mismatch at its frozen line. A separate corrupted exported proof is rejected
by the same default kernel. Attempt001 remains a failed proof run: it exposed a
missing ByteArray.toList/data relation and an index-rewrite ordering problem.
The final source proves the actual SDK bytearray loop invariant and fixes rewrite
order; it does not weaken the frozen statements or suppress warnings.

Source SHA256:
667239c6dc79192a4a1348eecdd9db5c658690818f46e0f36ae09b4dfc1dc26f

Result SHA256:
9a09e2f580ab2797257d7769f588cfcd66dd829a60695deca1b237408ac0564f

## Storage and remaining boundary

Two raw exports of the already completed/reviewed scalar005 proof were losslessly
archived. All27,134,684 raw bytes are preserved in4,556,495 gzip bytes, with complete
restoration metadata. Actual wrong-source and CRC-corruption controls reject;
archive roundtrips and durable custody precede either original's retirement.
The supervisor's initial-to-final cache reduction was20,295,992 bytes, including
retained controls/snapshots. Historical raw-only consumers must restore exact
bytes and metadata first. Protected parameter artifacts were not accessed.
All physical/per-run limits and original cumulative clocks remain unchanged.

These nine facts concern a logical view over the actual Lean encoder. Concrete
external-operation models, native borrowing/caller representation, the actual
generated Rust-helper correspondence and inherited clone/consumer obligations
remain open. The partial helper generation still has17 unfilled external template
declarations. The complete admission translation remains failed with87 primary
diagnostics; those are not87 established Core defects. No P1-P8 or whole-Core
acceptance follows from this increment.

The retained production endpoint cell with256 objects/history8 remains
p50=164.937ms / p95=197.334ms against50/100ms targets. These are previous
production-baseline measurements, not measurements of the proof work.

This progress document includes the exact new proof source. Its scalar parent is
provided in [status099](https://github.com/kallistoteles/behavior-ir-core/blob/cd0ae06bfcd420e7b9bcb17b68982f3af273e576/specs/038-core-production-readiness/status-099.md).
Complete source/tool/evidence packets and an independently reproducible production
release remain required. This is not a release or a readiness claim.

## Exact successful string proof source

```lean
module
public import AsciiUtf8099
public import Init.Data.List.Find
public import Init.Data.List.TakeDrop
public import Init.Data.ByteArray.Lemmas
public import Init.Omega
@[expose] public section
namespace AsciiStrings100

def bytes (cs : List Char) : List UInt8 := cs.flatMap String.utf8EncodeChar

private theorem bytes_nil : bytes [] = [] := rfl
private theorem bytes_cons (c : Char) (cs : List Char) :
    bytes (c :: cs) = String.utf8EncodeChar c ++ bytes cs := rfl
private theorem encoded_dot : String.utf8EncodeChar '.' = [(46 : UInt8)] := by decide
private theorem encoded_minus : String.utf8EncodeChar '-' = [(45 : UInt8)] := by decide

private theorem take_prefix (xs ys : List UInt8) (n : Nat) :
    (xs ++ ys).take (xs.length + n) = xs ++ ys.take n := by
  induction xs with
  | nil => simp
  | cons a xs ih => simpa [Nat.succ_add] using congrArg (List.cons a) ih

private theorem drop_prefix (xs ys : List UInt8) (n : Nat) :
    (xs ++ ys).drop (xs.length + n) = ys.drop n := by
  induction xs with
  | nil => simp
  | cons a xs ih => simp [Nat.succ_add, ih]

private theorem byte_get_in_bounds (b : ByteArray) (i : Nat) (h : i < b.size) :
    b.get! i = b.data.toList[i]'(by simpa [← ByteArray.size_data] using h) := by
  cases b with
  | mk data =>
    change i < data.size at h
    simp [ByteArray.get!, getElem!_pos, h]

private theorem toList_data (b : ByteArray) : b.toList = b.data.toList := by
  have loop_exact : ∀ (i : Nat) (r : List UInt8), i ≤ b.size →
      ByteArray.toList.loop b i r = r.reverse ++ b.data.toList.drop i := by
    intro i r hi
    fun_induction ByteArray.toList.loop b i r with
    | case1 i r h ih =>
      have hi' : i + 1 ≤ b.size := by omega
      have hd : i < b.data.toList.length := by simpa [← ByteArray.size_data] using h
      rw [ih hi', List.reverse_cons, List.append_assoc, List.drop_eq_getElem_cons hd]
      simp only [List.singleton_append]
      rw [byte_get_in_bounds b i h]
    | case2 i r h =>
      have hd : b.data.toList.length ≤ i := by
        have : b.size ≤ i := by omega
        simpa [← ByteArray.size_data] using this
      simp [List.drop_of_length_le hd]
  unfold ByteArray.toList
  rw [loop_exact 0 [] (Nat.zero_le _)]
  simp

theorem bytes_eq_actual_encoder :
    ∀ (cs : List Char), bytes cs = cs.utf8Encode.toList := by
  intro cs
  simp [bytes, List.utf8Encode, toList_data]

theorem minus_membership :
    ∀ (cs : List Char), (45 : UInt8) ∈ bytes cs ↔ '-' ∈ cs := by
  intro cs
  constructor
  · intro h
    obtain ⟨c, hc, hb⟩ := List.mem_flatMap.mp h
    obtain ⟨i, hi, he⟩ := List.getElem_of_mem hb
    have exactChar := AsciiUtf8099.minus_scalar_exact c i hi he
    simpa [exactChar.1] using hc
  · intro h
    exact List.mem_flatMap.mpr ⟨'-', h, by decide⟩

theorem dot_membership :
    ∀ (cs : List Char), (46 : UInt8) ∈ bytes cs ↔ '.' ∈ cs := by
  intro cs
  constructor
  · intro h
    obtain ⟨c, hc, hb⟩ := List.mem_flatMap.mp h
    obtain ⟨i, hi, he⟩ := List.getElem_of_mem hb
    have exactChar := AsciiUtf8099.dot_scalar_exact c i hi he
    simpa [exactChar.1] using hc
  · intro h
    exact List.mem_flatMap.mpr ⟨'.', h, by decide⟩

private theorem not_dot_encoded (c : Char) (h : c ≠ '.') :
    (46 : UInt8) ∉ String.utf8EncodeChar c := by
  intro hb
  obtain ⟨i, hi, he⟩ := List.getElem_of_mem hb
  exact h (AsciiUtf8099.dot_scalar_exact c i hi he).1

private theorem byte_idx_non_dot (c : Char) (cs : List Char) (h : c ≠ '.') :
    (bytes (c :: cs)).idxOf (46 : UInt8) =
      (String.utf8EncodeChar c).length + (bytes cs).idxOf (46 : UInt8) := by
  rw [bytes_cons, List.idxOf_append]
  simp [not_dot_encoded c h, Nat.add_comm]

private theorem char_idx_non_dot (c : Char) (cs : List Char) (h : c ≠ '.') :
    (c :: cs).idxOf '.' = cs.idxOf '.' + 1 := by
  simp [List.idxOf_cons, h]

theorem first_dot_index :
    ∀ (cs : List Char), (bytes cs).idxOf (46 : UInt8) =
      (bytes (cs.take (cs.idxOf '.'))).length := by
  intro cs
  induction cs with
  | nil => simp [bytes]
  | cons c cs ih =>
    by_cases h : c = '.'
    · subst c
      simp [bytes_cons, encoded_dot, bytes_nil]
    · rw [byte_idx_non_dot c cs h, char_idx_non_dot c cs h,
          List.take_succ_cons, bytes_cons, List.length_append]
      exact congrArg (Nat.add (String.utf8EncodeChar c).length) ih

theorem first_dot_slices :
    ∀ (cs : List Char), let k := cs.idxOf '.'; let i := (bytes cs).idxOf (46 : UInt8);
      (bytes cs).take i = bytes (cs.take k) ∧
      (bytes cs).drop (i + 1) = bytes (cs.drop (k + 1)) := by
  intro cs
  induction cs with
  | nil => simp [bytes]
  | cons c cs ih =>
    by_cases h : c = '.'
    · subst c
      simp [bytes_cons, encoded_dot, bytes_nil]
    · dsimp only at ih ⊢
      simp only [byte_idx_non_dot c cs h, char_idx_non_dot c cs h]
      simpa only [bytes_cons,
        List.take_succ_cons, List.drop_succ_cons, Nat.add_assoc, take_prefix,
        drop_prefix] using
        And.intro (congrArg (fun xs => String.utf8EncodeChar c ++ xs) ih.1) ih.2

theorem unsigned_exact :
    ∀ (cs : List Char),
      (if (bytes cs).head? = some (45 : UInt8) then (bytes cs).drop 1 else bytes cs) =
      bytes (if cs.head? = some '-' then cs.drop 1 else cs) := by
  intro cs
  cases cs with
  | nil => simp [bytes]
  | cons c cs =>
    by_cases h : c = '-'
    · subst c
      simp [bytes_cons, encoded_minus]
    · cases he : String.utf8EncodeChar c with
      | nil =>
        have hs := String.length_utf8EncodeChar c
        have hp := c.utf8Size_pos
        simp [he] at hs
        omega
      | cons b bs =>
        have hb : b ≠ (45 : UInt8) := by
          intro hbyte
          have hi : 0 < (String.utf8EncodeChar c).length := by simp [he]
          have heq : (String.utf8EncodeChar c)[0] = (45 : UInt8) := by
            simpa [he] using hbyte
          exact h (AsciiUtf8099.minus_scalar_exact c 0 hi heq).1
        simp [bytes_cons, he, hb, h]

theorem utf8_output_boundaries :
    ∀ (s : String), let cs := s.toList; let i := (bytes cs).idxOf (46 : UInt8);
      ∃ (p q u : String),
        p.toByteArray.toList = (bytes cs).take i ∧
        q.toByteArray.toList = (bytes cs).drop (i + 1) ∧
        u.toByteArray.toList =
          (if (bytes cs).head? = some (45 : UInt8) then (bytes cs).drop 1 else bytes cs) := by
  intro s
  let cs := s.toList
  let k := cs.idxOf '.'
  refine ⟨String.ofList (cs.take k), String.ofList (cs.drop (k + 1)),
    String.ofList (if cs.head? = some '-' then cs.drop 1 else cs), ?_, ?_, ?_⟩
  · simpa only [String.toByteArray_ofList, ← bytes_eq_actual_encoder] using
      (first_dot_slices cs).1.symm
  · simpa only [String.toByteArray_ofList, ← bytes_eq_actual_encoder] using
      (first_dot_slices cs).2.symm
  · simpa only [String.toByteArray_ofList, ← bytes_eq_actual_encoder] using
      (unsigned_exact cs).symm

theorem first_dot_index_bound :
    ∀ (cs : List Char) (max : Nat), (bytes cs).length ≤ max → '.' ∈ cs →
      (bytes cs).idxOf (46 : UInt8) + 1 ≤ max := by
  intro cs max hlen hdot
  have hb := List.idxOf_lt_length_of_mem ((dot_membership cs).mpr hdot)
  omega

theorem first_dot_option :
    ∀ (cs : List Char), let k := cs.idxOf '.'; let i := (bytes cs).idxOf (46 : UInt8);
      (if i < (bytes cs).length then
        some ((bytes cs).take i, (bytes cs).drop (i + 1)) else none) =
      (if k < cs.length then
        some (bytes (cs.take k), bytes (cs.drop (k + 1))) else none) := by
  intro cs
  dsimp only
  have hp := first_dot_slices cs
  simp only [List.idxOf_lt_length_iff, dot_membership, hp.1, hp.2]

end AsciiStrings100

```
