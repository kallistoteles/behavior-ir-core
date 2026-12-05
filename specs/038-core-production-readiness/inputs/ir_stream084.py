"""Bounded full-byte compressed transport; no semantic or proof authority."""
import gzip
import hashlib
import io
import re

FORMAT='core038.compressed-ir084.v1'
RAW_MAX=256*1024**2
COMPRESSED_MAX=32*1024**2


def bounds(raw_limit,compressed_limit):
    if (type(raw_limit) is not int or not 0<raw_limit<=RAW_MAX
            or type(compressed_limit) is not int or not 0<compressed_limit<=COMPRESSED_MAX):
        raise ValueError('IRTransportBounds')


class CountedWriter:
    def __init__(self,output,limit):
        self.output,self.limit=output,limit
        self.total,self.digest=0,hashlib.sha256()
    def write(self,raw):
        if self.total+len(raw)>self.limit:
            raise ValueError('IRTransportOutputBound')
        written=self.output.write(raw)
        if type(written) is not int or written!=len(raw):
            raise OSError('IRTransportShortWrite')
        self.total+=written;self.digest.update(raw)
        return written
    def flush(self):
        self.output.flush()


def compress_ir(source,output,*,raw_limit,compressed_limit):
    bounds(raw_limit,compressed_limit)
    counted=CountedWriter(output,compressed_limit)
    total,digest=0,hashlib.sha256()
    with gzip.GzipFile(fileobj=counted,mode='wb',compresslevel=1,mtime=0) as encoded:
        for block in iter(lambda:source.read(65536),b''):
            if not isinstance(block,bytes) or total+len(block)>raw_limit:
                raise ValueError('IRTransportRawBound')
            total+=len(block);digest.update(block);encoded.write(block)
    counted.flush()
    return dict(format=FORMAT,raw_max_bytes=raw_limit,compressed_max_bytes=compressed_limit,
        raw_bytes=total,raw_sha256=digest.hexdigest(),compressed_bytes=counted.total,
        compressed_sha256=counted.digest.hexdigest())


def checked_reference(reference):
    keys={'format','raw_max_bytes','compressed_max_bytes','raw_bytes','raw_sha256','compressed_bytes','compressed_sha256'}
    if not isinstance(reference,dict) or set(reference)!=keys or reference['format']!=FORMAT:
        raise ValueError('IRTransportReference')
    bounds(reference['raw_max_bytes'],reference['compressed_max_bytes'])
    for key,limit in [('raw_bytes',reference['raw_max_bytes']),('compressed_bytes',reference['compressed_max_bytes'])]:
        if type(reference[key]) is not int or not 0<=reference[key]<=limit:
            raise ValueError('IRTransportReferenceSize')
    for key in ['raw_sha256','compressed_sha256']:
        if not isinstance(reference[key],str) or not re.fullmatch('[0-9a-f]{64}',reference[key]):
            raise ValueError('IRTransportReferenceDigest')


def decompress_ir(transport,output,reference):
    checked_reference(reference)
    encoded=bytearray()
    for block in iter(lambda:transport.read(65536),b''):
        if not isinstance(block,bytes) or len(encoded)+len(block)>reference['compressed_max_bytes']:
            raise ValueError('IRTransportCompressedBound')
        encoded.extend(block)
    if (len(encoded),hashlib.sha256(encoded).hexdigest())!=(reference['compressed_bytes'],reference['compressed_sha256']):
        raise ValueError('IRTransportCompressedIdentity')
    counted=CountedWriter(output,reference['raw_max_bytes'])
    with gzip.GzipFile(fileobj=io.BytesIO(encoded),mode='rb') as decoded:
        for block in iter(lambda:decoded.read(65536),b''):
            counted.write(block)
    counted.flush()
    if (counted.total,counted.digest.hexdigest())!=(reference['raw_bytes'],reference['raw_sha256']):
        raise ValueError('IRTransportRawIdentity')


def cli():
    import json,os,resource,stat,sys
    from pathlib import Path
    R=Path('/data/repos/behavior-ir-core-033')
    sys.path[:0]=[str(R/'experiments/kernel037')]
    from runner import guarded,read
    root=Path('/var/tmp/behavior-ir-core036-v2/w039/typing-extractions')
    if len(sys.argv)!=5 or sys.argv[1] not in ['encode','decode']:
        raise ValueError('IRTransportArguments')
    paths=[]
    for value in sys.argv[2:]:
        path=Path(value)
        if ({'parameters.bin','compression_prover_key.bin','core.mir','feature-before038.json'} & set(path.parts)
                or '..' in path.parts or not path.is_absolute() or not path.is_relative_to(root)):
            raise ValueError('IRTransportPath')
        paths.append(guarded(path))
    fifo,compressed,metadata=paths
    info=fifo.lstat()
    if not stat.S_ISFIFO(info.st_mode) or info.st_uid!=os.getuid():
        raise ValueError('IRTransportEndpoint')
    resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,)*2)
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    resource.setrlimit(resource.RLIMIT_FSIZE,(COMPRESSED_MAX,)*2)
    flags=os.O_RDONLY if sys.argv[1]=='encode' else os.O_WRONLY
    descriptor=os.open(fifo,flags|os.O_NOFOLLOW)
    opened=os.fstat(descriptor)
    if (not stat.S_ISFIFO(opened.st_mode) or opened.st_uid!=os.getuid()
            or (opened.st_dev,opened.st_ino)!=(info.st_dev,info.st_ino)):
        os.close(descriptor);raise ValueError('IRTransportEndpointChanged')
    if sys.argv[1]=='encode':
        with os.fdopen(descriptor,'rb') as source,compressed.open('xb') as output:
            reference=compress_ir(source,output,raw_limit=RAW_MAX,compressed_limit=COMPRESSED_MAX)
            output.flush();os.fsync(output.fileno())
        with metadata.open('x') as output:
            json.dump(reference,output);output.write('\n');output.flush();os.fsync(output.fileno())
        print(json.dumps(reference))
    else:
        reference=json.loads(read(metadata))
        with compressed.open('rb') as source,os.fdopen(descriptor,'wb') as output:
            decompress_ir(source,output,reference)


if __name__=='__main__':cli()
