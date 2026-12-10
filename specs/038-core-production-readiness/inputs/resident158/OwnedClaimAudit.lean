import OwnedClaim

open OwnedClaim

theorem expected_root {Content Identity Verdict : Type}
    (render : Content → Content) (hash : Content → Identity)
    (verify : Claim Content Identity → Verdict)
    (contentBytes : Content → Nat) (claimBytes : Claim Content Identity → Nat)
    (content : Content) (sameRendering : render content = content) :
    let entry := owned hash content
    let prior := standalone hash (render content)
    entry.claim = prior ∧ verify entry.claim = verify prior ∧ entry.key = content ∧
      budget contentBytes claimBytes entry.key entry.claim =
        budget contentBytes claimBytes content prior :=
  exact_owned render hash verify contentBytes claimBytes content sameRendering

theorem fallback_key_is_not_normalized_key :
    (fallback true (standalone (fun _ : Bool => 0) false)).key ≠ false :=
  by decide

theorem wrong_content_is_observable :
    (owned (fun _ : Bool => 0) true).claim.content ≠
      (owned (fun _ : Bool => 0) false).claim.content :=
  by decide

#print axioms expected_root
#print axioms fallback_keeps_original
#print axioms fallback_key_is_not_normalized_key
#print axioms wrong_content_is_observable
