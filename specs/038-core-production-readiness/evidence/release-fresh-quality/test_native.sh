#!/usr/bin/env bash
set -euo pipefail
stage="$(cd "$(dirname "$0")" && pwd)"
tools=/nix/store/6w2dzfizkrgkjz3bgb9mm8y0fb4pmizq-rust-minimal-1.98.1/bin
linker=/nix/store/z4c6k0mrlkwl3s4w9ysxc8vq1wylm3ms-gcc-wrapper-15.3.0/bin/cc
python=/nix/store/15120b86w96z11g40jksih7vmr49pqzb-python3-3.13.15-env/bin
rg_bin=/nix/store/ma45yy5f1xg19xcxx55z16qlhl180dp3-ripgrep-16.0.0/bin
export PATH="$tools:$python:$rg_bin:/run/current-system/sw/bin"
export RUSTC="$tools/rustc" RUSTFLAGS="-C linker=$linker"
export CARGO_HOME="$stage/cargo" CARGO_TARGET_DIR="$stage/target-quality" TMPDIR="$stage/tmp"
export CARGO_NET_OFFLINE=true CARGO_INCREMENTAL=0 CARGO_BUILD_JOBS=2
export CARGO_PROFILE_DEV_DEBUG=0 CARGO_PROFILE_TEST_DEBUG=0
export CARGO_PROFILE_DEV_OPT_LEVEL=1 CARGO_PROFILE_TEST_OPT_LEVEL=1
export BEHAVIOR_Z3=/nix/store/h6856vgss5nkklab2vxx0z8fsmmk19yk-z3-4.16.0/bin/z3
export LC_ALL=C TZ=UTC GIT_NO_LAZY_FETCH=1 PYTHONDONTWRITEBYTECODE=1
ulimit -v 6291456
ulimit -t 2000
ulimit -c 0
cd "$stage/source"
case "$1" in
  canonical)
    export BEHAVIOR_BIN="$stage/target-quality/debug/behavior"
    export PATH="$stage/target-quality/debug:$PATH"
    expected=919aa091db78e3a2331f121c0ccd27f77c0e8010
    test "$(git write-tree)" = "$expected"
    test -z "$(git diff --name-only)"
    printf 'source tree %s\n' "$expected"
    locks="$(sha256sum Cargo.lock consumer/Cargo.lock scripts/gates.sh)"
    cargo metadata --offline --locked --format-version 1 >"$stage/receipts/final-workspace-metadata.json"
    cargo metadata --offline --locked --format-version 1 --manifest-path consumer/Cargo.toml \
      >"$stage/receipts/final-consumer-metadata.json"
    scripts/gates.sh
    test "$locks" = "$(sha256sum Cargo.lock consumer/Cargo.lock scripts/gates.sh)"
    test -z "$(git diff --name-only)"
    test "$(git write-tree)" = "$expected"
    ;;
  *) exit 2 ;;
esac
