namespace ReplayHash

def compare [DecidableEq Digest] (expected actual : Digest) (error : Err) : Except Err Unit :=
  if expected = actual then .ok () else .error error

theorem verified_claim [DecidableEq Digest] (actual claimed : Digest) (error : Err) :
    compare actual claimed error = .ok () ↔ actual = claimed := by
  by_cases same : actual = claimed <;> simp [compare, same]

/-- Every intervening check still runs. Only a second call on the same
    immutable value and the same deterministic digest function is elided. -/
theorem reuse_exact_digest
    (value : Record) (digest : Record → Except Err Digest)
    (between : Digest → Except Err Unit)
    (finish : Digest → Except Err Result) :
    (do
      let first ← digest value
      between first
      let second ← digest value
      finish second) =
    (do
      let first ← digest value
      between first
      finish first) := by
  cases h : digest value with
  | error error => rfl
  | ok first => cases between first <;> rfl

/-- A successful exact computation and comparison justifies the
    transition-identity equality already checked inside the v2 bundle hash. -/
theorem successful_bundle_binds_candidate
    [DecidableEq Digest] (compute : Record → Except Err Digest)
    (record : Record) (claim : Digest) (error : Err)
    (success : (do
      let actual ← compute record
      compare actual claim error) = .ok ()) :
    compute record = .ok claim := by
  cases h : compute record with
  | error error => simp [h, Bind.bind, Except.bind] at success
  | ok actual =>
    have h₁ : compare actual claim error = .ok () := by
      simpa [h, Bind.bind, Except.bind] using success
    rw [(verified_claim actual claim error).mp h₁]

/-- A second provider result has its own check. It cannot inherit the
    digest of an earlier successful read. The results can differ. -/
theorem independent_reads_exist :
    (Except.ok 1 : Except String Nat) ≠ Except.ok 2 := by
  intro equality
  cases equality

#print axioms verified_claim
#print axioms reuse_exact_digest
#print axioms successful_bundle_binds_candidate
#print axioms independent_reads_exist

end ReplayHash
