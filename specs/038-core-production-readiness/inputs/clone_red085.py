"""A red compiler check must fail only at the three intended missing workers."""
import re

def require_missing_workers(status, stderr):
    if type(status) is not int or status != 1 or not isinstance(stderr, bytes):
        raise ValueError('CloneRedStatus')
    names = re.findall(rb'^error\[E0425\]: cannot find function `([^`]+)`', stderr, re.M)
    if (set(names) != {b'clone_expr', b'clone_query', b'clone_wexpr'} or len(names) != 3
            or len(re.findall(rb'^error\[', stderr, re.M)) != 3
            or b'error: aborting due to 3 previous errors' not in stderr):
        raise ValueError('CloneRedUnrelatedFailure')
