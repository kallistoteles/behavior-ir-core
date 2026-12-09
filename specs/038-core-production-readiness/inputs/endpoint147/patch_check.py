from pathlib import Path
import difflib,hashlib,json
from edit import VERIFY,STORE,edit
w=Path(__file__).absolute().parent
original=w/'source-before'
candidate=w/'source-after'
parts=[]
sources=[]
for rel,root in ((VERIFY,'/dev/shm/behavior-core133-recovery-1000/sources'),(STORE,'/dev/shm/core038-transition139-integration/sources')):
 src=(Path(root)/rel).read_bytes()
 for folder,data in ((original,src),(candidate,edit(rel,src.decode()).encode())):
  dest=folder/rel
  dest.parent.mkdir(parents=True,exist_ok=True)
  dest.write_bytes(data)
 end=(candidate/rel).read_bytes()
 sources.append(dict(path=rel,origin=str(Path(root)/rel),before_sha256=hashlib.sha256(src).hexdigest(),
                     before_bytes=len(src),after_sha256=hashlib.sha256(end).hexdigest(),after_bytes=len(end)))
 parts.append(''.join(difflib.unified_diff(src.decode().splitlines(keepends=True),end.decode().splitlines(keepends=True),
                                         fromfile='a/'+rel,tofile='b/'+rel)))
(w/'candidate.patch').write_text(''.join(parts))
(w/'source.json').write_text(json.dumps(sources,indent=2)+'\n')
