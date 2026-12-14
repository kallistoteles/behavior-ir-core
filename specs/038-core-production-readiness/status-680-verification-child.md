# Ordered child traversal in runtime representation verification

The measured tree `f991097c41674442399c5141b2b660d536ddb47b` implements the child walk in `complete_facts` with a recursive iterator callback. The pinned extractor cannot translate the resulting mixed function and trait recursion. The detached trial `efe2bfcd169ecfbd61d65ebecdc11b186ab39a23` walks the same child vector in an explicit loop and calls the same recursive function for each element. Strict extraction and compilation succeed with the proved standard-loop monotonicity theorem.

The ordered-list theorem covers arbitrary input vectors, initial diagnostics and accumulated facts. Each child receives the previous child's diagnostic, and its facts are appended before the next recursive call. An empty input returns both incoming accumulators. The result equality preserves failure propagation because both sides use the same child analysis and checked vector append. Two roots replay in a fresh Lean kernel, and the substitution control rejects a wrong proof of the traversal theorem.

The exact detached Rust build passes 24 tests across the existing soundness regression, closure and command Safety suites. These exercise representation analysis through the native verifier, including failing intermediates below successful conversions and heterogeneous fold denominators.

The theorem takes the supplied child vector and recursive child operation as its boundary. The mapping from every source expression to that vector and the semantics of the complete parent transfer still require correspondence. The runtime qualification subject remains the measured tree. No task acceptance count changed. [Production readiness assessment](readiness.md)

[Evidence manifest](evidence/verification-child680/archive-index.json) · [Packet verifier](evidence/verification-child680/verify_packet.py)
