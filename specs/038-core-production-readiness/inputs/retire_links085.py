"""Validate the complete path set before mutations change shared inode link counts."""
def retire_checked(rows, check, remove):
    rows = list(rows)
    if len(set(rows)) != len(rows):
        raise ValueError('DuplicateRetirementPath')
    for row in rows:
        check(row)
    for row in rows:
        remove(row)
