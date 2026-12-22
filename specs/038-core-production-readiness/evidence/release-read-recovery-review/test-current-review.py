"""Check the current release review against the pinned published assets."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

COMMIT = "955b86227d2c04a648a508381511807786dc9631"


def run(review, *arguments):
    return subprocess.run([sys.executable, "-B", review, *arguments],
                          capture_output=True, timeout=100)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("review", "distribution", "earlier_distribution", "guest_resident", "guest_lifecycle", "guest_profile"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    current = run(args.review, "--dist", args.distribution)
    assert current.returncode == 2 and current.stdout, current.stderr.decode()
    result = json.loads(current.stdout)
    assert result["source"]["commit"] == COMMIT
    assert result["decision"] == "hold"
    assert result["canonical"]["quality_gates"] == 13
    assert result["canonical"]["packaging_checks"] == 4
    assert len(result["distribution_assets"]) == 4
    assert result["supplied_distribution_matches"] is True
    assert result["open_source_roots"] == [f"P{index}" for index in range(1, 9)]
    assert result["independent_final_acceptance"] == "pending"
    assert "deployment" not in result

    earlier = run(args.review, "--dist", args.earlier_distribution)
    assert earlier.returncode == 1 and not earlier.stdout
    assert b"supplied distribution differs" in earlier.stderr

    guest = run(args.review, "--deployment", args.guest_resident, args.guest_lifecycle, args.guest_profile)
    assert guest.returncode == 1 and not guest.stdout
    assert b"resident host profile or controller differs" in guest.stderr

    nonjoined = run(args.review, "--device-evidence", args.guest_resident)
    assert nonjoined.returncode == 1 and not nonjoined.stdout
    assert b"--device-evidence requires --deployment" in nonjoined.stderr
    print(json.dumps({"current_release_evidence_verified": True,
                      "prior_distribution_refused": True,
                      "diagnostic_guest_profile_refused": True,
                      "device_without_referenced_deployment_refused": True,
                      "production_qualified": False}, sort_keys=True))


if __name__ == "__main__":
    assert __debug__
    main()
