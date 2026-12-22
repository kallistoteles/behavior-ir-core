# Capture Core v0.17.0 device recovery

This kit runs the exact v0.17.0 preview's native Journal and Session
paths from source `955b86227d2c04a648a508381511807786dc9631`. It
writes before and after inventories, the head returned by recovery,
and the actual delivered response bytes. The attached reviewer binds the resulting case directories to the
independently captured deployment profile.

Use a dedicated ext4 test volume on the intended host. Keep the
reference, captured console, acknowledgements and recovery evidence
on independent storage. The kit checks for a separate filesystem.
Confirm that the reference and evidence will survive interruption
of the device under test. Quiesce other users of the test volume.
Run with Linux x86-64 and Python 3.11 or later.

## Prepare a reference, exercise the device and recover

Choose `creation`, `action`, `legacy-migration` or `v2-migration`.
Use a fresh Journal and a separate case directory for every attempt.
The example uses a v2 action.

```sh
evidence=/path/on/independent/storage
test_volume=/path/on/dedicated/ext4
python3 -B capture.py reference action "$evidence/action-reference"
mkdir -m 700 "$test_volume/journal-action-01"
python3 -B capture.py exercise action "$test_volume/journal-action-01"
```

Record the exercise console outside the device under test. The
`REFERENCE` line identifies the exact origin, parent, endpoint and
original result. Confirm it matches the separately retained
`reference.json`. The process waits for `ok` followed by a newline
at each marker.

- `MARK before-operation` means the fixture has prepared its original
  input and reached the point before the tested operation.
- Sending `ok` at that marker releases the native operation. Run the
  planned interruption for the storage stack being qualified.
- `MARK after-commit` is printed only after the actual create or
  commit returned successfully. Record whether the independent
  observer received that marker. If the run continues uninterrupted,
  the second `ok` lets the probe finish its native checks.

When the device is available again, remount it as required by the
qualified procedure. Keep the survived Journal intact. Select
`--acknowledged yes` when the external observer received the
successful operation marker and `no` when it did not.

```sh
mkdir -p "$evidence/device-cases"
python3 -B capture.py recover "$test_volume/journal-action-01" \
  "$evidence/action-reference" "$evidence/device-cases/action-01" \
  --acknowledged yes
```

Recovery saves the file snapshot before opening the Journal. It
derives the branch from the saved bytes, runs native recovery against
the Journal on the test volume and snapshots the resulting files. An
absent operation preserves the parent. Support alone permits one
exact publication on retry. An already accepted event preserves the
full Journal and delivers the original response again. The collector
reports failure if an acknowledged operation is absent or if the
returned head, delivered bytes or file inventory differs from the
reference. Preserve partial case directories for diagnosis.

## Review the saved cases

Save `device.json` in the directory containing the individual case folders.
Use the expected deployment profile that was captured before timing and
retained on independent storage. Its fields are copied into the report.

| Field | Value |
| --- | --- |
| `format` | `core038.device-review.v1` |
| `source` | An object with commit `955b86227d2c04a648a508381511807786dc9631` and tree `ff8b5e69251ffc5ff1ff109e066347286261b53f` in the `commit` and `tree` fields |
| `deployment` | The complete JSON object from the independently captured `expected-deployment.json` |
| `scope` | `physical-interruption` for performed tests on the device, or `rehearsal` for snapshots and other rehearsals |
| `storage` | An object with the actual `configuration`, `cache` and `interruption_method` as descriptive strings |
| `cases` | A list of the saved case directory names, one per reviewed attempt |

The physical review requires native cases for creation, action, legacy
migration and v2 migration. Every listed case must preserve its native
capture, returned head, complete result and recovery log alongside the
before and after snapshots. The reviewer reports the native fixtures
covered and identifies any missing fixtures. A rehearsal report remains
usable when its coverage is partial.

```sh
python3 -B review-device-cases.py "$evidence/device-cases"   "$evidence/expected-deployment.json" > "$evidence/device-review.json"
```

Keep the report, console records and acknowledgements with the timing
campaign for independent acceptance. The reviewer verifies the retained
recovery results. The operator supplies the independently recorded
interruption and storage evidence.

## Reproduce the kit

`build.sh` takes the preserved, release-checked build root containing
`target/`, the exact distribution binary `behavior-0.17.0-x86_64-linux-musl`,
and a fresh output directory. It links the fixture sources with the
same musl libraries and checks the distribution binary before
building. The archive includes the built static probes.

The rehearsal covers creation in the absent and accepted states,
and every allowed recovery state for a v2 action and both migration
profiles. It uses quiesced snapshots for absent and support-only
cases and actual uninterrupted operations for accepted cases.
The production host and its device still require qualification.
