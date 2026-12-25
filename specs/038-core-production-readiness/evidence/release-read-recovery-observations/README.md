# Completed observation recheck

This packet checks the read-recovery preview at
`955b86227d2c04a648a508381511807786dc9631`.
The already-running isolated local reproduction completed with exit status 0.
All 81 archived files match the directory used for that reproduction.

- The exact packaged CLI generated all 150 original current envelopes byte for byte.
- It replayed 150 historical and 150 current envelopes, for 450 CLI calls including generation.
- Both linked native builds restored all 300 original envelopes and identities.
  Their complete output, including detached diagnostics, matched.
- Each build reproduced all 783 ordered comparison cases: 47 equal and 736 unequal.
- The prior model recheck passed 25 route claims and seven model statements.
  Its changed fallback and incorrect array-order controls were rejected.
- The current compiler checks cover 15 selected bodies and 27 normal-path claims.
  Four changed projections and an added graph edge were rejected.

These are scoped results with the compiler, library and representation premises
stated inside the packet. Complete P6 observation/delivery correspondence and
P7 whole-prefix correspondence remain open. Local reproduction is recorded
separately from the required independent final release acceptance.

[Machine-readable summary](summary.json) · [Checksums](SHA256SUMS) ·
[Packet, premises and reproduction script](observation-recheck.tar.xz)

Extract the packet into an empty working directory and follow its README.
It requires the pinned toolchains, exact release libraries, packaged CLI and
package-linked compiler capture. It does not rebuild Core or run deployment trials.
