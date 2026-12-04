"""Use explicit name-first filesystem/process guards and source-bound hooks."""
import sys
from pathlib import Path
R=Path(__file__).absolute().parents[3]
sys.path[:0]=[str(R/'experiments/kernel037'),str(Path(__file__).parent)]
from supervisor_capture079 import capture

if __name__=='__main__':
    frame=capture(Path(__file__),sys.argv)
    import recorder
    from guarded_storage078 import footprints
    from guarded_process079 import proc_rows
    recorder.v2_footprints=footprints
    recorder._proc_rows=proc_rows
    from run import main
    main(qa075=False,supervisor_frame=frame)
