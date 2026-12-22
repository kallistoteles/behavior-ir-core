"""Exercise the public review command with retained native rehearsal cases."""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

SOURCE = {"commit": "955b86227d2c04a648a508381511807786dc9631",
          "tree": "ff8b5e69251ffc5ff1ff109e066347286261b53f"}
FIXTURES = ("action", "creation", "legacy-migration", "v2-migration")
CASES = (
    "action-absent", "action-accepted", "action-support-only",
    "creation-absent", "creation-accepted",
    "legacy-migration-absent", "legacy-migration-accepted", "legacy-migration-support-only",
    "v2-migration-absent", "v2-migration-accepted", "v2-migration-support-only",
)


def manifest(root, profile, names, scope):
    value = {"format": "core038.device-review.v1", "source": SOURCE, "scope": scope,
             "deployment": profile, "cases": list(names),
             "storage": {"configuration": "guest snapshots",
                         "cache": "normal guest filesystem cache",
                         "interruption_method": "quiesced snapshot rehearsal"}}
    (root / "device.json").write_text(json.dumps(value) + "\n")


def review(kit, root, profile):
    return subprocess.run([sys.executable, "-B", kit / "review-device-cases.py", root, profile],
                          capture_output=True, timeout=30)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("kit", "retained_cases", "expected_profile"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    deployment = json.loads(args.expected_profile.read_bytes())
    with TemporaryDirectory(prefix="core038-device-review-fixtures-") as directory:
        root = Path(directory)
        for name in CASES:
            shutil.copytree(args.retained_cases / name, root / name)
        manifest(root, deployment, CASES, "rehearsal")
        complete = review(args.kit, root, args.expected_profile)
        assert complete.returncode == 0, complete.stderr.decode()
        verified = json.loads(complete.stdout)
        assert verified["scope"] == "rehearsal"
        assert verified["case_kinds_complete"]
        assert verified["native_fixtures"] == list(FIXTURES)
        assert not verified["missing_native_fixtures"]
        for name, result in verified["cases"].items():
            saved = json.loads((root / name / "result.json").read_bytes())
            assert {key: result[key] for key in saved} == saved, name
        assert set(verified["cases"]) == set(CASES)
        selected = tuple(name for name in CASES if not name.startswith("legacy-migration-"))
        manifest(root, deployment, selected, "rehearsal")
        rehearsal = review(args.kit, root, args.expected_profile)
        assert rehearsal.returncode == 0, rehearsal.stderr.decode()
        partial = json.loads(rehearsal.stdout)
        assert partial["scope"] == "rehearsal"
        assert partial["missing_native_fixtures"] == ["legacy-migration"]

        # Negative review control only. These are rehearsal observations and
        # the request for physical review must stop before any verdict is emitted.
        manifest(root, deployment, selected, "physical-interruption")
        incomplete = review(args.kit, root, args.expected_profile)
        assert incomplete.returncode == 1 and not incomplete.stdout, "incomplete fixture coverage passed device review"
        assert b"missing native fixture coverage: legacy-migration" in incomplete.stderr

        # A collection can cover all four fixtures while still missing an
        # individual native receipt. Keep the saved snapshot in the input.
        (root / "creation-absent" / "capture.json").unlink()
        (root / "creation-absent" / "recovered-head.json").unlink()
        manifest(root, deployment, CASES, "physical-interruption")
        unmatched = review(args.kit, root, args.expected_profile)
        assert unmatched.returncode == 1 and not unmatched.stdout, "a missing per-case native receipt passed device review"
        assert b"creation-absent is missing its native capture" in unmatched.stderr
    print(json.dumps({"exact_native_rehearsal_cases": len(CASES),
                      "native_fixtures": list(FIXTURES),
                      "missing_legacy_migration_control_refused": True,
                      "missing_case_capture_control_refused": True,
                      "physical_interruption_performed": False}, sort_keys=True))


if __name__ == "__main__":
    assert __debug__
    main()
