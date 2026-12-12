# Stage 220 — Release build of the guarded Journal candidate

The exact Journal candidate `ebc8b1256d3907aafe90f78db8ee03a8472f75da` passes all 13 repository quality stages. These include 1,797 workspace tests and all 143 independent external consumer tests. Both dependency graphs resolve from their lockfiles with Cargo offline. [Audit](evidence/guarded-journal-release220/audit.json) · [Raw receipts](evidence/guarded-journal-release220/archive-index.json)

The ordinary Core 0.16.0 package passes its static x86-64 musl CLI smoke and all ten packaged conformance cases. Each resulting record digest matches the previous candidate. The package produced by a second exact checkout with separate Cargo targets and Zig caches matches byte for byte. [Release manifest](evidence/guarded-journal-release220/release-manifest.json)

The initial quality run reached its time limit during workspace tests. The completed run uses the same source with a prospectively declared longer limit. The initial package attempt inherited sparse checkouts and stopped before the build. Both independent checkouts were expanded and rechecked against the exact tree before the successful package runs. The archive retains both original outcomes.

The candidate separately passed 188 reconstructed ext4 recovery images with ten byte-identical products and ten refusal controls. The intended storage's physical qualification, the p95 limit of 65 ms per frozen workload, and complete actual-source P1–P8 remain open. [Native recovery](status-219-guarded-journal-disk-recovery.md)
