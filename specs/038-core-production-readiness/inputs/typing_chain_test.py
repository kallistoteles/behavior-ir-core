"""Actual closed producer chain controls; never edit historical subjects."""
import copy
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
R = Path(__file__).absolute().parents[3]
sys.path.insert(0, str(R / "experiments/kernel037"))
from runner import read, guarded
sys.path.insert(0, str(Path(__file__).parent))
from typing_proof import validate_translation_chain, validate_source_inventory

P = Path("/var/tmp/behavior-ir-core036-v2/w039")

def main():
    plans = [
        {"producer_work":"model005","producer_run":"typing-model-elaborate005","candidate_work":"typingcandidate008","source_case":"baseline"},
        {"producer_work":"model012","producer_run":"typing-model-control012","candidate_work":"typingcandidate012","source_case":"wrong-conversion"},
        {"producer_work":"model011","producer_run":"typing-model-control011","candidate_work":"typingcandidate010","source_case":"benign-comment"},
        {"producer_work":"model013","producer_run":"typing-model-control013","candidate_work":"typingcandidate013","source_case":"ignore-nominal-scale"},
        {"producer_work":"model014","producer_run":"typing-model-control014","candidate_work":"typingcandidate014","source_case":"wrong-order-mask"},
        {"producer_work":"model015","producer_run":"typing-model-control015","candidate_work":"typingcandidate015","source_case":"wrong-integer-classifier"},
        {"producer_work":"model016","producer_run":"typing-model-control016","candidate_work":"typingcandidate016","source_case":"wrong-unary-arity"},
        {"producer_work":"model017","producer_run":"typing-model-control017","candidate_work":"typingcandidate017","source_case":"wrong-some-dispatch"},
    ]
    tested = []
    for plan in plans:
        subject = json.loads(read(guarded(P / "typing-models" / plan["producer_work"] / "subject.json")))
        validate_translation_chain(plan, subject)
        tested.append(plan["source_case"] + "-actual-chain")
    subject = json.loads(read(guarded(P / "typing-models/model012/subject.json")))
    for label, change in [
        ("wrong-candidate", lambda s: s["translation"].update(input_work="typingcandidate008")),
        ("wrong-producer", lambda s: s["translation"].update(producer="typing-candidate-extract009")),
        ("wrong-generated-body", lambda s: s["translation"]["files"][1].update(sha256="0"*64)),
        ("missing-generated-body", lambda s: s["translation"].update(files=s["translation"]["files"][:-1])),
    ]:
        altered = copy.deepcopy(subject)
        change(altered)
        try:
            validate_translation_chain(plans[1], altered)
        except ValueError as error:
            if not str(error).startswith("TypingChain"): raise
            tested.append(label + "-rejected")
        else:
            raise AssertionError(label)
    actual = json.loads(read(guarded(P / "typing-extractions/typingcandidate012/subject.json")))
    expected = [item["path"] for item in actual["projection"]["files"]]
    validate_source_inventory(actual["source_bindings"], expected)
    for label, refs in [
        ("omitted-source", actual["source_bindings"][:-1]),
        ("duplicate-source", actual["source_bindings"] + actual["source_bindings"][:1]),
        ("empty-source-closure", []),
    ]:
        try: validate_source_inventory(refs, expected)
        except ValueError as error:
            if str(error) != "TypingChainSourceInventory": raise
            tested.append(label + "-rejected")
        else: raise AssertionError(label)
    print(json.dumps({"format":"core038.typing-chain-controls.v1","passed":tested,"count":len(tested)}))

if __name__ == "__main__": main()
