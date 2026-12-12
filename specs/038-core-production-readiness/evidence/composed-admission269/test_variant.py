"""Run the complete Rust Core crate suite on the staged source."""

import json

from run_variant_native import build, ROOT, read


def main():
    variant = read(ROOT / "composition.json")
    build.ROOT = ROOT
    environment = build.env(ROOT / "native-target")
    python = "/nix/store/15120b86w96z11g40jksih7vmr49pqzb-python3-3.13.15-env/bin"
    environment["PATH"] = python + ":" + environment["PATH"]
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    arguments = [build.TOOLS / "cargo", "test", "--release", "--offline", "--locked", "--jobs", "2", "-p", "behavior-core"]
    result = build.run_bounded(arguments, ROOT / "source", environment, ROOT / "all-core-tests.log", timeout=900)
    (ROOT / "all-core-tests.json").write_text(json.dumps({"tree": variant["tree"], "receipt": result}, indent=2) + "\n")
    assert result["exit"] == 0, result


if __name__ == "__main__":
    main()
