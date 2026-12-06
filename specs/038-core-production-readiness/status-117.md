# Core038 status 117 — decimal coefficient in one pass

The new isolated decimal candidate accumulates the unsigned coefficient and
scale while checking the input. It constructs the decimal from those parts.
This lets it share one scan for lexical validation and numerical accumulation.
The previous Core integration in 116 still used `Decimal::from_str_exact`
after lexical validation. Production retains the original parser.

The numerical guard checks that the coefficient is less than `10^28`.
Lean proves that this is equivalent to at most 28 significant digits for
a sequence of decimal digits, even when it has leading zeroes. It also
checks arithmetic bounds and fit within the 96-bit constructor range.
[Arithmetic proof](inputs/decimal117/DecimalMagnitude117.lean).

The strict translation of the Rust scanner was elaborated in Lean. Its
complete result equals the separate natural-number scanning model, including
the rejected case and the exact coefficient, scale and sign on acceptance.
A fresh, source-bound build and default kernel checked three selected roots
and rejected a substituted proof term. This theorem concerns the generated
scanner. The relation between its accepted domain and the complete original
lexical rules, and the original library's universal decoder and constructor
equivalence, remain open for this new candidate.
[Rust scanner](inputs/decimal117/decimal_coefficient.rs) ·
[Generated model correspondence](inputs/decimal117/DecimalCoefficientModel117.lean) ·
[Kernel evidence](evidence/decimal-coefficient117-proof.json).

Both complete native decimal modules returned the same observed results in
1,957,473 text comparisons, 13 independent expectations and 12 JSON comparisons.
In addition to errors, exact coefficient, scale and formatted values, the
comparison checks all 16 bytes of the library's serialized Decimal, including
cases at 64-bit boundaries and signed zero. An actual source mutant that
admits the coefficient `10^28` was compiled and rejected by the comparison.

The first native linker run exceeded its file cap. A separately bounded
retry completed. The first generated Lean module failed to resolve the
Boolean type for the minus check. The Rust revision gave that comparison
a Boolean return type in a separate function. Its fresh input translated
and compiled with no manual IR or Lean output edits.
[Native comparisons and earlier failures](evidence/decimal-coefficient117-native.json).

Five named closed outputs were archived with complete decompression and
hash checks before removal of the raw copies, reclaiming 77,099,336 bytes
of apparent storage. Their original bytes and metadata can be restored.
[Custody and restoration ledger](evidence/decimal-custody117.json).

The coefficient candidate has yet to run through the Core integration trial.
Native source correspondence for the library decoder, the canonical production
gate, end-to-end performance and release validation remain open. No task
checkbox changed. There are 15 checked tasks and 37 open.
