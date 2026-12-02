"""Run unchanged full source inventory equality and discriminating controls."""
import json
from coverage_inventory import collect, compare, read_catalog, self_check, F
actual=collect()
compare(read_catalog(F/"coverage.json.gz"),actual)
self_check(actual)
print(json.dumps({"result":"pass","summary":actual["summary"],"scope":"Inventory equality and controls only; no semantic proof acceptance."},sort_keys=True))
