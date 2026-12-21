#!/usr/bin/env bash
# Tests of scripts/check-boundary.sh (feature 011, FR-005): core files never refer to the
# ecosystem, and the core's own `examples/` and `skills/` paths are not mistaken for it.
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
failures=0

# case <name> <expected exit> <file path> <content>
case_() {
  local name="$1" want="$2" path="$3" content="$4" dir="$tmp/$1"
  mkdir -p "$dir/$(dirname "$path")"
  printf '%s\n' "$content" >"$dir/$path"
  local rc=0
  printf '%s\n' "$path" | "$here/check-boundary.sh" --root "$dir" --files-from - --no-metadata \
    >"$tmp/out" 2>&1 || rc=$?
  if [ "$rc" -ne "$want" ]; then
    echo "FAIL $name: exit $rc, expected $want: $(cat "$tmp/out")"
    failures=$((failures + 1))
  elif [ "$want" -ne 0 ] && ! grep -q "$path" "$tmp/out"; then
    echo "FAIL $name: the offending file is not named: $(cat "$tmp/out")"
    failures=$((failures + 1))
  fi
}

case_ store_example 0 crates/behavior-store/examples/history.rs '// cargo run -q -p behavior-store --example history'
case_ example_run_line 0 scripts/check.sh 'cargo run -q -p behavior-store --example lifecycle_history'
case_ engine_skill 0 README.md 'see .claude/skills/behavior-engine-development/SKILL.md'
case_ python_package 1 docs/x.md 'the binding lives in python/behavior/module.py'
case_ native_module 1 crates/a/src/lib.rs 'import behavior._engine'
case_ binding_crate 1 Cargo.toml 'members = ["crates/behavior-py"]'
case_ consumer_skill 1 docs/y.md 'read skills/behavior-authoring/SKILL.md'
case_ example_module 1 scripts/z.sh 'python3 -m examples.invoice.run'
case_ example_dir 1 docs/z.md 'see examples/lab_reads/model.py'
case_ allow_listed 0 specs/011-core-ecosystem-split/plan.md 'python/behavior stays in the ecosystem'

# A control traps *before* the shell can stat a protected artifact. These are
# only manifest entries: no protected fixture file is created or accessed.
mkdir -p "$tmp/protected/crates/a/src"
printf '%s\n' '// harmless core source' >"$tmp/protected/crates/a/src/lib.rs"
cat >"$tmp/access-guard" <<'GUARD'
set -T
trap 'case "/${f-}/" in
  */parameters.bin/*|*/compression_prover_key.bin/*)
    case "$BASH_COMMAND" in
      "[ -f "*|grep*) echo "protected artifact access attempted" >&2; exit 97 ;;
    esac ;;
esac' DEBUG
GUARD
printf '%s\n' 'experiments/archive/parameters.bin' \
  'experiments/archive/compression_prover_key.bin' \
  'experiments/parameters.bin/child.txt' 'crates/a/src/lib.rs' >"$tmp/protected-files"
rc=0
BASH_ENV="$tmp/access-guard" "$here/check-boundary.sh" --root "$tmp/protected" \
  --files-from "$tmp/protected-files" --no-metadata >"$tmp/out" 2>&1 || rc=$?
if [ "$rc" -ne 0 ]; then
  echo "FAIL protected_artifact_preaccess: exit $rc: $(cat "$tmp/out")"
  failures=$((failures + 1))
fi
# A similar-looking source name must still be checked.
case_ artifact_named_source 1 crates/a/src/parameters.bin.rs 'import behavior._engine'

# A tool/read error is not evidence that no forbidden reference exists.
mkdir -p "$tmp/grep-bin"
cat >"$tmp/grep-bin/grep" <<'WRAPPER'
#!/usr/bin/env bash
case "${CORE_BOUNDARY_GREP_FAILURE:?}:$1" in
  selection:-vE|content:-nIE) exit 2 ;;
esac
exec "${CORE_BOUNDARY_REAL_GREP:?}" "$@"
WRAPPER
chmod +x "$tmp/grep-bin/grep"
real_grep="$(command -v grep)"
for mode in selection content; do
  rc=0
  printf '%s\n' 'crates/a/src/lib.rs' | \
    PATH="$tmp/grep-bin:$PATH" CORE_BOUNDARY_REAL_GREP="$real_grep" \
    CORE_BOUNDARY_GREP_FAILURE="$mode" "$here/check-boundary.sh" \
    --root "$tmp/protected" --files-from - --no-metadata >"$tmp/out" 2>&1 || rc=$?
  if [ "$rc" -ne 2 ]; then
    echo "FAIL grep_${mode}_error: exit $rc, expected 2: $(cat "$tmp/out")"
    failures=$((failures + 1))
  fi
done

if [ "$failures" -ne 0 ]; then echo "test_check_boundary: $failures failed"; exit 1; fi
echo "test_check_boundary: OK"
