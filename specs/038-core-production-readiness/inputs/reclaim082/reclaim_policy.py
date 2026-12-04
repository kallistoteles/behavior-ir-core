"""Admit only read/copy and qualified unlink, with Data writes deferred."""
def admit_readonly_reclaim(limits, usage, free, *, cache_growth, planned_reclaim,
                          post_reclaim_data_growth):
    numbers = [cache_growth, planned_reclaim, post_reclaim_data_growth]
    if any(type(n) is not int or n < 0 for n in numbers) or planned_reclaim == 0:
        raise ValueError('ReclaimProjection')
    for role, key, growth in [('cache', 'cache_bytes', cache_growth),
            ('temporary', 'temporary_bytes', 0),
            ('artifacts', 'evidence_bytes', post_reclaim_data_growth)]:
        if usage[role] + growth > limits[key]:
            raise ValueError('ReclaimPhysicalLimit:' + role)
    if sum(usage.values()) + cache_growth + post_reclaim_data_growth > limits['combined_bytes']:
        raise ValueError('ReclaimCombinedLimit')
    if free['root'] - cache_growth < limits['root_admission_bytes']:
        raise ValueError('ReclaimRootFloor')
    if free['data'] + planned_reclaim - post_reclaim_data_growth < limits['data_admission_bytes']:
        raise ValueError('ReclaimDoesNotRestoreDataFloor')
