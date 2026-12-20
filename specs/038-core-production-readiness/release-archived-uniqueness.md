# Archived CommandIntents replay correction

The published v0.12.0 CLI emitted 150 historical decisions for valid-parent
uniqueness transitions. Core038's original candidate rejected 20 of them.
All 20 were CommandIntents decisions containing an internal query generated
during an archived uniqueness check.

A historical CommandIntents decision contains both the complete universe
and its query observations. Replay submitted those observations to the
ordinary query-input validator. The validator could check declared query
definitions and rejected internal per-key queries built during historical
execution.

The correction reconstructs those query observations from the complete
universe and compares the entire recreated decision with the archive.
Historical input refusals still replay from the submitted facts.

The regression failed before the correction and passed afterward.
All 101 tests in the six targeted suites passed. A separate CLI built
from the corrected tree reproduced every original decision in the 150-case
matrix and returned byte-identical fresh decisions against the original
candidate. The locked full release check passed, and the packaged CLI reproduced the same matrix. [Archived CommandIntents uniqueness replay](release-conformance.md#archived-commandintents-uniqueness-replay).

The correction is commit `5d4e3c5a577e9419ea7337163afbbe7a9889e3ef`
and tree `3071b6b162bee496eb075737a2b9c31be7c64d3d`.
The source archive has been restored to a clean checkout and its tree
verified. Extract it and run `python3 restore-source.py core-candidate`
to create a checkout of the exact correction.

[Replay comparison](evidence/release-archived-uniqueness/diagnostic-replays.json) ·
[Source patch](evidence/release-archived-uniqueness/archived-uniqueness.patch) ·
[Exact source checkout](evidence/release-archived-uniqueness/archived-uniqueness-source.tar.gz) ·
[v0.12.0 release](https://github.com/kallistoteles/behavior-ir-core/releases/tag/v0.12.0)
