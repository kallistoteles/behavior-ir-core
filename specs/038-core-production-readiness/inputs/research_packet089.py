"""Deterministic complete content bundles; no semantic authority is assigned."""
import io,tarfile
from pathlib import PurePosixPath
MAX_BYTES=4*1024**2
PROTECTED={'parameters.bin','compression_prover_key.bin','feature-before038.json','core.mir'}
def members(rows):
 if not isinstance(rows,list) or len(rows)>32:raise ValueError('PacketMembers')
 result={}
 for name,raw in rows:
  if not isinstance(name,str) or not name or not isinstance(raw,bytes):raise ValueError('PacketMemberType')
  path=PurePosixPath(name)
  if path.is_absolute() or path.as_posix()!=name or '..' in path.parts or PROTECTED.intersection(path.parts) or name in result:raise ValueError('PacketMemberDomain')
  result[name]=raw
 if sum(len(raw) for raw in result.values())>MAX_BYTES:raise ValueError('PacketContentBound')
 return result

def bundle(rows):
 expected=members(rows);output=io.BytesIO()
 with tarfile.open(fileobj=output,mode='w:xz',format=tarfile.PAX_FORMAT) as archive:
  for name,raw in expected.items():
   info=tarfile.TarInfo(name);info.size=len(raw);info.mode=0o644;info.mtime=0
   archive.addfile(info,io.BytesIO(raw))
 encoded=output.getvalue()
 if len(encoded)>MAX_BYTES:raise ValueError('PacketTransportBound')
 verify_bundle(encoded,rows)
 return encoded

def verify_bundle(encoded,rows):
 if not isinstance(encoded,bytes) or len(encoded)>MAX_BYTES:raise ValueError('PacketTransportBound')
 expected=members(rows);seen=set()
 try:
  with tarfile.open(fileobj=io.BytesIO(encoded),mode='r:xz') as archive:
   for item in archive:
    if item.name not in expected or item.name in seen or not item.isfile() or item.size!=len(expected[item.name]):raise ValueError('PacketDomainOrSize')
    stream=archive.extractfile(item)
    if stream is None or stream.read(MAX_BYTES+1)!=expected[item.name]:raise ValueError('PacketMemberBytes')
    seen.add(item.name)
 except (tarfile.TarError,EOFError,OSError) as exc:raise ValueError('PacketTransport') from exc
 if seen!=set(expected):raise ValueError('PacketMissingMember')
 return len(seen)
