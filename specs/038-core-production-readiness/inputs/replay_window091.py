"""Reject a cached artifact outside its recorded build interval."""
def require_build_window(stamp,start,finish):
 if any(type(n) is not int for n in [stamp,start,finish]) or not start<=stamp<=finish:
  raise ValueError('ReplayBuildWindow')
