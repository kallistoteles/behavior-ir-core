"""Prospective canonical QA configuration preserving the pinned historical Core library."""
import hashlib,json
from pathlib import Path
from runner import read,guarded
R=Path(__file__).absolute().parents[3]
REFS=[{'path': 'specs/038-core-production-readiness/inputs/qa-record075.toml', 'bytes': 111, 'sha256': '1cfd39e28f89f5c78414529350456babf3b9a3f305e114bd7f8d9cc70b5454a8'}, {'path': 'specs/038-core-production-readiness/inputs/qa-record075-bin/cargo', 'bytes': 215, 'sha256': '1089a367ef72b88872486fd67409952d61ea10dee32384b711a8b0b056167635'}]

def configure(env,native):
    for row in REFS:
        raw=read(guarded(R/row['path']))
        if (len(raw),hashlib.sha256(raw).hexdigest())!=(row['bytes'],row['sha256']):
            raise ValueError('Qa075ConfigurationIdentity')
    expected='/nix/store/g3b44129gm5z6wglnia7dzhmnrzlba77-cargo-1.98.1-x86_64-unknown-linux-gnu/bin/cargo'
    if native['cargo']['path']!=expected:raise ValueError('Qa075CargoIdentity')
    env['PATH']=str(R/'specs/038-core-production-readiness/inputs/qa-record075-bin')+':'+env['PATH']
    return dict(format='core038.canonical-qa-configuration075.v1',files=REFS,
                only_change='behavior-core dev/test package codegen-units=17 to preserve historical3c library; opt1/debug0/assertions-on/overflow-on, exact canonical commands and all physical/per-run limits unchanged',
                documentation='https://doc.rust-lang.org/cargo/reference/profiles.html#overrides')
