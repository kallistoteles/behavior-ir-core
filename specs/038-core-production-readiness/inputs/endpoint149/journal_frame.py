"""Check which publication and recovery bodies the Journal layout change preserves."""
from hashlib import sha256
import json
from pathlib import Path

here=Path(__file__).absolute().parent
old=Path('/dev/shm/core038-endpoint148-inputs/static-formatted/checkout/crates/behavior-store/src/journal.rs')
new=here/'journal.rs'

def digest(text):
    return sha256(text.encode()).hexdigest()

def chunk(text,start,end):
    begin=text.index(start)
    return text[begin:text.index(end,begin+len(start))]

def main():
    before,after=old.read_text(),new.read_text()
    old_core=before.split('\n#[cfg(test)]\n#[allow(clippy::unwrap_used, clippy::expect_used)]\nmod tests {',1)[0]
    new_core=after.split('\n#[cfg(test)]\n#[allow(clippy::unwrap_used, clippy::expect_used)]\nmod tests {',1)[0]
    exact=[
        ('lock and opening checks','    pub fn open(', '    fn read_entry('),
        ('strict reader and refresh','    fn read_document<T:', '    fn commit_record('),
        ('publication and synchronization','    fn publish_document<T:', 'macro_rules! reads'),
        ('support methods and Backend dispatch','macro_rules! reads','\n    fn commit_hashed('),
    ]
    outputs=[]
    for name,start,end in exact:
        a,b=chunk(old_core,start,end),chunk(new_core,start,end)
        assert a==b,name
        outputs.append({'section':name,'sha256':digest(b)})
    a=chunk(old_core,'    fn commit_record(','    fn publish(')
    b=chunk(new_core,'    fn commit_record(','    fn publish(')
    assert a.replace('Cow::Borrowed(input.record())','input.record()')==b
    start='#[derive(Serialize, Deserialize)]'
    end='/// A resident cache'
    for text in (before,after):
        body=chunk(text,start,end)
        assert body.count('#[serde(tag = "format", deny_unknown_fields)]')==1
        assert body.count('behavior.journal.creation.v1')==1
        assert body.count('behavior.journal.transition.v1')==1
    assert "Result<Option<Entry<Box<TransitionRecord>>>, BackendError>" in after
    assert "entry: &Entry<&TransitionRecord>" in after
    assert 'let reopened = root.backend();' in after
    print(json.dumps({'format':'core038.endpoint149-journal-frame.v1',
                      'before_sha256':digest(before),'after_sha256':digest(after),
                      'identical_sections':outputs,
                      'record_transfer_only_change_in_commit_record':True,
                      'checked_serde_tags':True,'native_execution':False},indent=2))

if __name__=='__main__':
    main()
