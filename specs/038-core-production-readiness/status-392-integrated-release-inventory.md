# Stage 392 — Inventory of the integrated release candidate

The source and schema inventory for the tracked families now binds to the same integrated candidate as the published quality, resident latency and recovery measurements, commit `ae316a7ae4d1e1a6d19cdbce369498aabdff9095` and tree `6380aa7156439f62404ac45faeab2ddeb52e4929`. The pinned Rust scanner checks all 15 tracked families, formats 0.4–0.8, 71 Rust source files, 19 schemas, 1,902 callable sites and 445 enum variants. The archive identifies each of the 145 release inputs and 35 research inputs by its Git object.

Eight release inputs differ from the previously catalogued Session candidate. They cover admission and hashing plus Journal, Memory, Store, initialization, Session and Journal integration tests. The linked Journal and recovery documents also advance independently. The schema inventory, numeric bounds, accepted formats and eight observation obligations match the prior contract.

The scanner rejects omission of a reviewed enum variant and omission of a schema field from the compared artifact. A separate control parses changed Rust and detects an additional field and enum variant. The first comparison accounted only for changes in the release tree. A second attempt selected an older research revision whose documents differ from the archived inputs. The final comparison binds the two research changes to the earlier published catalog and the current research Git objects. The archive retains both rejected scripts.

This refresh supplies the current release input ledger for FR-001 and T047. Full observable comparisons and applicable source correspondence remain required for every item. [Production-readiness matrix](readiness.md) · [Inventory and verifier](evidence/integrated-inventory392/)
