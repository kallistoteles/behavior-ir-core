namespace OwnedClaim

structure Claim (Content Identity : Type) where
  content : Content
  identity : Identity

structure MemoEntry (Content Identity : Type) where
  claim : Claim Content Identity
  preCodecContent : Option Content

def MemoEntry.key (entry : MemoEntry Content Identity) : Content :=
  entry.preCodecContent.getD entry.claim.content

def standalone (hash : Content → Identity) (content : Content) : Claim Content Identity :=
  ⟨content, hash content⟩

def owned (hash : Content → Identity) (content : Content) : MemoEntry Content Identity :=
  ⟨standalone hash content, none⟩

def fallback (original : Content) (claim : Claim Content Identity) : MemoEntry Content Identity :=
  ⟨claim, some original⟩

def budget (contentBytes : Content → Nat) (claimBytes : Claim Content Identity → Nat)
    (key : Content) (claim : Claim Content Identity) : Nat :=
  contentBytes key + claimBytes claim

theorem exact_owned {Content Identity Verdict : Type}
    (render : Content → Content) (hash : Content → Identity)
    (verify : Claim Content Identity → Verdict)
    (contentBytes : Content → Nat) (claimBytes : Claim Content Identity → Nat)
    (content : Content) (sameRendering : render content = content) :
    let entry := owned hash content
    let prior := standalone hash (render content)
    entry.claim = prior ∧ verify entry.claim = verify prior ∧ entry.key = content ∧
      budget contentBytes claimBytes entry.key entry.claim =
        budget contentBytes claimBytes content prior := by
  simp [sameRendering, owned, standalone, MemoEntry.key]

theorem fallback_keeps_original {Content Identity Verdict : Type}
    (verify : Claim Content Identity → Verdict)
    (contentBytes : Content → Nat) (claimBytes : Claim Content Identity → Nat)
    (original : Content) (claim : Claim Content Identity) :
    let entry := fallback original claim
    entry.claim = claim ∧ verify entry.claim = verify claim ∧ entry.key = original ∧
      budget contentBytes claimBytes entry.key entry.claim =
        budget contentBytes claimBytes original claim := by
  simp [fallback, MemoEntry.key]

end OwnedClaim
