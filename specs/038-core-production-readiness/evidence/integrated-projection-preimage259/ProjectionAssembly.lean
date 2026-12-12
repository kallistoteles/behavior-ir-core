import ProjectionEncoding

namespace Admission255

open Aeneas Aeneas.Std Result ControlFlow
open behavior_core.admit.hash

abbrev Item := behavior_core.semantic.module.Item
abbrev ItemIterator := core.slice.iter.Iter Item

def sourceBytes : ProjectionSource → Bytes
  | .Query hash => [0#u8] ++ hash.val
  | .Param label => [1#u8] ++ textBytes label

def headerBytes (over : ProjectionSource) (entity : Str) (count : Nat) : Bytes :=
  sourceBytes over ++ (textBytes entity ++ countBytes count)

def nameBytes (label : String) : Bytes :=
  countBytes label.toByteArray.size ++ projection_string_bytes label

def itemBytes : Item → Bytes
  | .Field label => [0#u8] ++ nameBytes label
  | .Derived label hash => [1#u8] ++ (nameBytes label ++ hash.val)

def itemsBytes (items : List Item) : Bytes := items.flatMap itemBytes

private theorem string_text (label : String) (supported : (projection_string_bytes label).length ≤ Usize.max) :
    textBytes (Slice.from (projection_string_bytes label) supported) = nameBytes label := by
  simp only [textBytes, nameBytes, Slice.from_val, projection_string_bytes, List.length_map, ByteArray.length_toList]


private theorem room_initial {initial a b : Bytes} (room : fits initial (a ++ b)) :
    fits initial a := by
  unfold fits at *
  simp only [List.length_append] at room
  omega

private theorem room_remaining {initial a b : Bytes} (room : fits initial (a ++ b)) :
    fits (initial ++ a) b := by
  simpa only [fits, List.length_append, Nat.add_assoc] using room

private theorem exact_header_end (enc : Encoder) (entity : Str) (count : Usize)
    (room : fits enc.val (textBytes entity ++ countBytes count.val)) :
    projection_finish_header enc entity count
      ⦃ output => output.val = enc.val ++ (textBytes entity ++ countBytes count.val) ⦄ := by
  unfold projection_finish_header
  apply WP.spec_bind (append_text enc entity (room_initial room))
  intro ⟨front, back⟩ appended
  have contents := appended.1
  have restore : back = id := appended.2
  subst back
  have roomTail : fits front.val (countBytes count.val) := by
    rw [contents]
    exact room_remaining room
  change (do
    let (result, restoreCount) ← Enc.u32 front count
    ok (restoreCount result)) ⦃ out => out.val = enc.val ++ (textBytes entity ++ countBytes count.val) ⦄
  apply WP.spec_bind (append_count front count roomTail)
  intro ⟨result, restoreCount⟩ last
  have countContents := last.1
  have lastRestore : restoreCount = id := last.2
  subst restoreCount
  apply (WP.spec_ok result).mpr
  rw [countContents, contents, List.append_assoc]

private theorem exact_query_header (hash : Array U8 32#usize) (entity : Str) (count : Usize)
    (room : fits [] (headerBytes (.Query hash) entity count.val)) :
    projection_query_header hash entity count
      ⦃ output => output.val = headerBytes (.Query hash) entity count.val ⦄ := by
  unfold projection_query_header Enc.Insts.CoreDefaultDefault.default
    alloc.vec.Vec.Insts.CoreDefaultDefault.default
  erw [Std.bind_ok, Std.bind_ok]
  let empty := alloc.vec.Vec.new U8
  have roomTag : fits empty.val [0#u8] := by
    change fits [] [0#u8]
    apply room_initial (b := hash.val ++ (textBytes entity ++ countBytes count.val))
    simpa only [headerBytes, sourceBytes, List.append_assoc] using room
  apply WP.spec_bind (append_tag empty 0#u8 roomTag)
  intro ⟨tagged, back⟩ first
  have tagBytes : tagged.val = [0#u8] := first.1
  have restore : back = id := first.2
  subst back
  have roomDigest : fits tagged.val hash.val := by
    rw [tagBytes]
    simpa only [List.nil_append] using
      room_initial (room_remaining (initial := []) (a := [0#u8])
        (b := hash.val ++ (textBytes entity ++ countBytes count.val)) (by
          simpa only [headerBytes, sourceBytes, List.append_assoc] using room))
  change (do
    let (next, restoreDigest) ← Enc.href tagged hash
    projection_finish_header (restoreDigest next) entity count)
      ⦃ output => output.val = headerBytes (.Query hash) entity count.val ⦄
  apply WP.spec_bind (append_digest tagged hash roomDigest)
  intro ⟨withDigest, backDigest⟩ second
  have digestBytes : withDigest.val = [0#u8] ++ hash.val := second.1.trans (by rw [tagBytes])
  have restoreDigest : backDigest = id := second.2
  subst backDigest
  have finishRoom : fits withDigest.val (textBytes entity ++ countBytes count.val) := by
    rw [digestBytes]
    simpa only [List.nil_append, sourceBytes] using room_remaining room
  apply WP.spec_mono (exact_header_end withDigest entity count finishRoom)
  intro out done
  simpa only [headerBytes, sourceBytes, digestBytes] using done

private theorem exact_param_header (label entity : Str) (count : Usize)
    (room : fits [] (headerBytes (.Param label) entity count.val)) :
    projection_param_header label entity count
      ⦃ output => output.val = headerBytes (.Param label) entity count.val ⦄ := by
  unfold projection_param_header Enc.Insts.CoreDefaultDefault.default
    alloc.vec.Vec.Insts.CoreDefaultDefault.default
  erw [Std.bind_ok, Std.bind_ok]
  let empty := alloc.vec.Vec.new U8
  have roomTag : fits empty.val [1#u8] := by
    change fits [] [1#u8]
    apply room_initial (b := textBytes label ++ (textBytes entity ++ countBytes count.val))
    simpa only [headerBytes, sourceBytes, List.append_assoc] using room
  apply WP.spec_bind (append_tag empty 1#u8 roomTag)
  intro ⟨tagged, back⟩ first
  have tagBytes : tagged.val = [1#u8] := first.1
  have restore : back = id := first.2
  subst back
  have roomName : fits tagged.val (textBytes label) := by
    rw [tagBytes]
    simpa only [List.nil_append] using
      room_initial (room_remaining (initial := []) (a := [1#u8])
        (b := textBytes label ++ (textBytes entity ++ countBytes count.val)) (by
          simpa only [headerBytes, sourceBytes, List.append_assoc] using room))
  change (do
    let (next, restoreName) ← Enc.str tagged label
    projection_finish_header (restoreName next) entity count)
      ⦃ output => output.val = headerBytes (.Param label) entity count.val ⦄
  apply WP.spec_bind (append_text tagged label roomName)
  intro ⟨withName, backName⟩ second
  have nameContents : withName.val = [1#u8] ++ textBytes label := second.1.trans (by rw [tagBytes])
  have restoreName : backName = id := second.2
  subst backName
  have finishRoom : fits withName.val (textBytes entity ++ countBytes count.val) := by
    rw [nameContents]
    simpa only [List.nil_append, sourceBytes] using room_remaining room
  apply WP.spec_mono (exact_header_end withName entity count finishRoom)
  intro out done
  simpa only [headerBytes, sourceBytes, nameContents] using done

theorem exact_projection_header (over : ProjectionSource) (entity : Str) (count : Usize)
    (room : fits [] (headerBytes over entity count.val)) :
    projection_header over entity count ⦃ output => output.val = headerBytes over entity count.val ⦄ := by
  cases over with
  | Query hash => exact exact_query_header hash entity count room
  | Param label => exact exact_param_header label entity count room

private theorem exact_field (enc : Encoder) (label : Str)
    (room : fits enc.val ([0#u8] ++ textBytes label)) :
    projection_field enc label ⦃ output => output.val = enc.val ++ ([0#u8] ++ textBytes label) ⦄ := by
  unfold projection_field
  apply WP.spec_bind (append_tag enc 0#u8 (room_initial room))
  intro ⟨tagged, back⟩ first
  have tagBytes := first.1
  have restore : back = id := first.2
  subst back
  have nameRoom : fits tagged.val (textBytes label) := by rw [tagBytes]; exact room_remaining room
  change (do let (result, restoreName) ← Enc.str tagged label; ok (restoreName result))
    ⦃ output => output.val = enc.val ++ ([0#u8] ++ textBytes label) ⦄
  apply WP.spec_bind (append_text tagged label nameRoom)
  intro ⟨encoded, backName⟩ last
  have encodedBytes := last.1
  have restoreName : backName = id := last.2
  subst backName
  apply (WP.spec_ok encoded).mpr
  rw [encodedBytes, tagBytes, List.append_assoc]

private theorem exact_derived (enc : Encoder) (label : Str) (hash : Array U8 32#usize)
    (room : fits enc.val ([1#u8] ++ (textBytes label ++ hash.val))) :
    projection_derived enc label hash ⦃ output => output.val = enc.val ++ ([1#u8] ++ (textBytes label ++ hash.val)) ⦄ := by
  unfold projection_derived
  apply WP.spec_bind (append_tag enc 1#u8 (room_initial room))
  intro ⟨tagged, back⟩ first
  have tagBytes := first.1
  have restore : back = id := first.2
  subst back
  have afterTag : fits tagged.val (textBytes label ++ hash.val) := by rw [tagBytes]; exact room_remaining room
  change (do
    let (next, backName) ← Enc.str tagged label
    let (output, backHash) ← Enc.href (backName next) hash
    ok (backHash output)) ⦃ output => output.val = enc.val ++ ([1#u8] ++ (textBytes label ++ hash.val)) ⦄
  apply WP.spec_bind (append_text tagged label (room_initial afterTag))
  intro ⟨encoded, backName⟩ second
  have encodedBytes := second.1
  have restoreName : backName = id := second.2
  subst backName
  have hashRoom : fits encoded.val hash.val := by rw [encodedBytes]; exact room_remaining afterTag
  change (do let (output, restoreHash) ← Enc.href encoded hash; ok (restoreHash output))
    ⦃ output => output.val = enc.val ++ ([1#u8] ++ (textBytes label ++ hash.val)) ⦄
  apply WP.spec_bind (append_digest encoded hash hashRoom)
  intro ⟨output, backHash⟩ last
  have outputBytes := last.1
  have restoreHash : backHash = id := last.2
  subst backHash
  apply (WP.spec_ok output).mpr
  rw [outputBytes, encodedBytes, tagBytes]
  simp only [List.append_assoc]

theorem exact_projection_item (enc : Encoder) (item : Item)
    (room : fits enc.val (itemBytes item)) :
    admitted_projection_item enc item ⦃ output => output.val = enc.val ++ itemBytes item ⦄ := by
  cases item with
  | Field label =>
    have within : (projection_string_bytes label).length ≤ Usize.max := by
      simp only [fits, itemBytes, nameBytes, List.length_append, List.length_cons, List.length_nil] at room
      omega
    have contents := string_text label within
    unfold admitted_projection_item alloc.string.String.as_str
    simp only [dite_eq_left within]
    erw [Std.bind_ok]
    simpa only [contents, itemBytes] using
      exact_field enc (Slice.from (projection_string_bytes label) within) (by simpa only [contents, itemBytes] using room)
  | Derived label target =>
    have within : (projection_string_bytes label).length ≤ Usize.max := by
      simp only [fits, itemBytes, nameBytes, List.length_append, List.length_cons, List.length_nil] at room
      omega
    have contents := string_text label within
    unfold admitted_projection_item alloc.string.String.as_str
    simp only [dite_eq_left within]
    erw [Std.bind_ok]
    simpa only [contents, itemBytes] using
      exact_derived enc (Slice.from (projection_string_bytes label) within) target (by simpa only [contents, itemBytes] using room)

end Admission255
