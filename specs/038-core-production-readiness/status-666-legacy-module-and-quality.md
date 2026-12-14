# Legacy module identity and canonical qualification

The formatted Rust candidate `f991097c41674442399c5141b2b660d536ddb47b` passed all 13 repository quality gates with locked, offline inputs. The workspace passed 1,797 tests, with 29 existing ignores. The external consumer passed all 143 tests. The canonical run took 2,575 seconds within its 3,000-second bound. The resident latency and Journal recovery runs are tracked separately on the same source.

The actual Rust Legacy digest encoder now has a checked byte correspondence on the same source. The encoded count saturates at the unsigned 32-bit maximum. Each row contributes its original one-byte kind, its length-prefixed UTF-8 name and its original 32-byte digest. The proof preserves input order and repeats and derives the zero-delimited `behavior.module.v1` domain. It covers the encoder under explicit ordered-iterator, allocation-capacity, string-view and SHA-256 premises. Connecting those concrete iterator premises to public module construction remains open.

The isolated proof emitter adds the exact Rust `ExactSizeIterator::len` trait field. It translates the same Charon input that the earlier emitter refused. The command-format control re-emits the earlier four Lean artifacts byte for byte after the package name is normalized. Thirteen proof roots replay in a fresh Lean kernel, which also refuses the substituted preimage proof. The first cold emitter build reached its wall limit, and the bounded resumption completed against the checked input sources. The runtime Rust source was used unchanged.

[Evidence index](evidence/legacy-module-qualification666/archive-index.json) · [Receipt verifier](evidence/legacy-module-qualification666/verify_packet.py)
