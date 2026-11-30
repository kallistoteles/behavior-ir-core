"""Discriminate an actual compiled wrong error, rather than any failed run."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
R = Path(__file__).absolute().parents[3]
sys.path.insert(0, str(R / "experiments/kernel037"))
from runner import guarded, read
F = R / "specs/038-core-production-readiness"
P = Path("/var/tmp/behavior-ir-core036-v2/w039")

def main():
    name = sys.argv[1]
    if not name.isalnum(): raise ValueError("TypingControlName")
    work = guarded(P / "typing-controls" / name)
    work.mkdir(parents=True, exist_ok=False)
    guarded(work / "controller.py").write_bytes(read(Path(__file__)))
    baseline = guarded(P / "typingcandidate004/crates/behavior-core/src/semantic/types.rs")
    previous = json.loads(read(guarded(P / "typing-comparisons/compare005/result.json")))
    data = read(baseline)
    if hashlib.sha256(data).hexdigest() != previous["candidate_sha256"]:
        raise ValueError("WrongTypingControlBaseline")
    anchor = b"return Err(EmptyIn);"
    if data.count(anchor) != 1: raise ValueError("WrongTypingControlAnchor")
    changed = data.replace(anchor, b"return Err(TypeMismatch);", 1)
    target = guarded(work / "types.rs"); target.write_bytes(changed)
    subject = {"format":"core038.typing-wrong-error-subject.v1",
        "baseline_sha256":hashlib.sha256(data).hexdigest(),
        "mutant_sha256":hashlib.sha256(changed).hexdigest(),
        "change":"Return TypeMismatch rather than EmptyIn; both refuse, but the observable error is wrong.",
        "expected_runtime_marker":"CORRESPONDENCE_MISMATCH unary [0, 13, 0]"}
    guarded(work / "subject.json").write_text(json.dumps(subject, sort_keys=True)+"\n")
    module_spec = importlib.util.spec_from_file_location("typing_compare", F / "inputs/typing_compare.py")
    module = importlib.util.module_from_spec(module_spec); module_spec.loader.exec_module(module)
    sys.argv = [str(F / "inputs/typing_compare.py"), name, str(target)]
    try:
        module.main()
    except ValueError as error:
        if str(error) != "TypingComparisonFailed:compare": raise
    else:
        raise ValueError("WrongTypingErrorEscaped")
    compared = guarded(P / "typing-comparisons" / name)
    stderr = read(guarded(compared / "compare.stderr.txt")).decode()
    if not all(marker in stderr for marker in [subject["expected_runtime_marker"],
            "left: \"Err(EmptyIn)\"", "right: \"Err(TypeMismatch)\""]):
        raise ValueError("WrongTypingErrorNotDiscriminated")
    if hashlib.sha256(read(target)).hexdigest() != subject["mutant_sha256"]:
        raise ValueError("WrongTypingErrorSourceAfter")
    result = {"format":"core038.typing-wrong-error-control.v1",
        "outcome":"rejected_exact_wrong_error_at_runtime", "subject":subject,
        "comparison_directory":str(compared), "stderr_sha256":hashlib.sha256(stderr.encode()).hexdigest(),
        "native_correspondence":"unestablished"}
    guarded(work / "result.json").write_text(json.dumps(result, sort_keys=True)+"\n")
    print(json.dumps(result, sort_keys=True))

if __name__ == "__main__": main()
