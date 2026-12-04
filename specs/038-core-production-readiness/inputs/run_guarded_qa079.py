"""Keep the canonical QA configuration and use protected name-first accounting."""
import sys
from pathlib import Path
R=Path(__file__).absolute().parents[3]
sys.path[:0]=[str(R/'experiments/kernel037'),str(Path(__file__).parent)]
import runner
import recorder
from guarded_storage078 import footprints

if __name__=='__main__':
    recorder.v2_footprints=footprints
    from run import main
    main(qa075=True)
