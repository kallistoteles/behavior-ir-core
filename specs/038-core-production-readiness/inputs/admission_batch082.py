"""Finite observation validation; successful testing grants no source theorem."""
import json

from admission_native081 import compare


def run_guarded(check_sources, action):
    check_sources()
    try:
        return action()
    finally:
        check_sources()


def checked_rows(raw, paths):
    rows = [json.loads(line) for line in raw.splitlines()]
    if len(rows) != len(paths) or len(set(paths)) != len(paths):
        raise ValueError('AdmissionBatchCoverage')
    for row, path in zip(rows, paths, strict=True):
        if (not isinstance(row, dict) or set(row) != {'path', 'text_admission', 'wire_admission'}
                or row['path'] != path):
            raise ValueError('AdmissionBatchPath')
        text = row['text_admission']
        if not isinstance(text, dict) or set(text) != {'report', 'module_debug'}:
            raise ValueError('AdmissionBatchShape')
        report = json.loads(text['report'])
        if not isinstance(report, dict) or type(report.get('ok')) is not bool:
            raise ValueError('AdmissionBatchReport')
        if report['ok']:
            if not isinstance(text['module_debug'], str):
                raise ValueError('AdmissionBatchTypedBody')
        elif text['module_debug'] is not None:
            raise ValueError('AdmissionBatchRefusedBody')
        wire = row['wire_admission']
        if not isinstance(wire, dict):
            raise ValueError('AdmissionBatchWireShape')
        if 'decode_error' in wire:
            if set(wire) != {'decode_error'} or not isinstance(wire['decode_error'], str) or report['ok']:
                raise ValueError('AdmissionBatchDecode')
        elif wire != text:
            raise ValueError('AdmissionBatchAPIDisagreement')
    return rows


def run_cases(execute, check_sources, paths, expected_mutant_path):
    check_sources()
    try:
        outputs = {label: execute(label) for label in ['baseline', 'candidate', 'mutant']}
        for value in outputs.values():
            compare(value, value)
        rows = {label: checked_rows(value[1], paths) for label, value in outputs.items()}
        compare(outputs['baseline'], outputs['candidate'])
        changed = [a['path'] for a, b in zip(rows['baseline'], rows['mutant'], strict=True) if a != b]
        if changed != [expected_mutant_path]:
            raise ValueError('AdmissionBatchMutationNotDiscriminating')
        admitted = sum(json.loads(row['text_admission']['report'])['ok'] for row in rows['baseline'])
        return dict(cases=len(paths), admitted=admitted, rejected=len(paths) - admitted,
                    changed_mutant_paths=changed)
    finally:
        check_sources()
