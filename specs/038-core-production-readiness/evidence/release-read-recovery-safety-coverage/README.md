# Bounded Safety transition coverage on Core 0.17.0

Behavior `5b71b57fa0a4e1c56ed6dbe8f430d3f27abc40f5` ran its Rust finite lifecycle campaign against
Core `955b86227d2c04a648a508381511807786dc9631`. The actual Core was used
for every attempted transition. The report covers the finite state
bounds listed in `coverage.json`. All 30,218 committed transitions
preserved the checked property.

The report matched the archived Behavior coverage file byte for byte,
including the counts for all twelve actions. The standalone checks
derive the totals from the authored lifecycle rules and independently
compare the actual report against those expectations.

```bash
sha256sum --check SHA256SUMS
python3 verify-coverage.py coverage.json
python3 verify-actions.py coverage.json
```

This covers the specified finite campaign and its typed states. Full
source correspondence and deployment acceptance remain open.
