"""Bind persistence barriers to measured writes and later audit reads."""

from pathlib import Path


def partition(rows, root, samples, initial_history):
    relevant = [row for row in rows if row['role'] != 'other']
    if len(relevant) != 8 * len(samples):
        raise ValueError('TraceOperationCoverage')
    result = []
    for index, sample in enumerate(samples):
        if sample['index'] != index or sample['position'] != initial_history + index + 1:
            raise ValueError('TraceOperationIdentity')
        journal = root / 'journal'
        responses = root / 'responses'
        transition = journal / f'journal-{sample["position"]:020d}.json'
        stages = (
            ('recovery_support', 'commit_support',
             journal / f'operation-operation-{index:04d}.json', True),
            ('transition_publication', 'commit_transition', transition, True),
            ('response_delivery', 'delivery', responses / f'response-{index:04d}.json', False),
            ('post_delivery_journal_read', 'commit_transition', transition, False),
        )
        groups = {}
        for stage, (name, role, target, renamed) in enumerate(stages):
            offset = 8 * index + 2 * stage
            file, directory = relevant[offset:offset + 2]
            if (file['role'], directory['role'], file['kind'], directory['kind']) != (
                    role, role, 'file', 'directory'):
                raise ValueError('TraceBarrierOrder')
            if Path(directory['path']) != target.parent:
                raise ValueError('TraceDirectoryIdentity')
            if renamed:
                if Path(file.get('published_path', '.')) != target:
                    raise ValueError('TracePublicationIdentity')
            elif 'published_path' in file or Path(file['path']) != target:
                raise ValueError('TraceReadOrResponseIdentity')
            groups[name] = dict(file_ns=file['wall_ns'], directory_ns=directory['wall_ns'],
                                reported_wall_ns=file['wall_ns'] + directory['wall_ns'])
        commit_barriers = sum(groups[key]['reported_wall_ns'] for key in
                              ('recovery_support', 'transition_publication'))
        response_barriers = groups['response_delivery']['reported_wall_ns']
        if commit_barriers > sample['commit_with_recovery_ns'] or response_barriers > sample['delivery_ns']:
            raise ValueError('TraceWallInterval')
        result.append(dict(index=index, position=sample['position'], action=sample['action'],
                           barriers=groups, commit_barriers_ns=commit_barriers,
                           response_barriers_ns=response_barriers,
                           complete_ns=sample['complete_ns'],
                           complete_minus_traced_product_barriers_ns=(
                               sample['complete_ns'] - commit_barriers - response_barriers)))
    return result


def negative_controls(rows, root, samples, initial_history):
    relevant = [index for index, row in enumerate(rows) if row['role'] != 'other']
    wrong_read = [dict(row) for row in rows]
    wrong_read[relevant[6]]['published_path'] = wrong_read[relevant[6]]['path']
    cases = (
        ('missing_final_barrier', rows[:relevant[-1]] + rows[relevant[-1]+1:], 'TraceOperationCoverage'),
        ('journal_reread_as_second_publication', wrong_read, 'TraceReadOrResponseIdentity'),
    )
    outcomes = {}
    for label, altered, expected in cases:
        try:
            partition(altered, root, samples, initial_history)
        except ValueError as exc:
            if str(exc) != expected:
                raise
            outcomes[label] = str(exc)
        else:
            raise ValueError('TraceControlAccepted')
    return outcomes
