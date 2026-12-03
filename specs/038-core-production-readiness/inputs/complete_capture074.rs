//! Capture the complete actual Backend arguments; forward all optimized reads unchanged.
use behavior_engine::store::{Backend, BackendError, CasOutcome, RefEdge};
use behavior_engine::store::documents::{EntityKey, EntityVersion, Genesis, Head, RefChange, TransitionRecord};
use behavior_engine::store::recovery::{RecoveryBackend, RecoveryRecord};
use serde::Serialize;
use serde_json::Value;
use std::{cell::RefCell, rc::Rc, sync::Arc};

#[derive(Clone, Serialize)]
pub struct CommitCall {
    expected_last_record: String,
    versions: Vec<EntityVersion>,
    removals: Vec<EntityKey>,
    ref_changes: Vec<RefChange>,
    record: TransitionRecord,
    new_head: Head,
}
pub type Handle = Rc<RefCell<Option<CommitCall>>>;
pub struct Capture<B> { inner: B, pub last: Handle }
impl<B> Capture<B> {
    pub fn new(inner: B) -> Self { Self { inner, last: Rc::new(RefCell::new(None)) } }
}
impl<B: Backend> Backend for Capture<B> {
    fn genesis(&self) -> Result<Option<Genesis>, BackendError> { self.inner.genesis() }
    fn head(&self) -> Result<Option<Head>, BackendError> { self.inner.head() }
    fn create(&mut self, g: &Genesis, h: &Head, s: &[EntityVersion], r: &[RefChange]) -> Result<(), BackendError> { self.inner.create(g,h,s,r) }
    fn version_at(&self,k:&EntityKey,p:u64)->Result<Option<EntityVersion>,BackendError>{self.inner.version_at(k,p)}
    fn version(&self,k:&EntityKey,r:u64)->Result<Option<EntityVersion>,BackendError>{self.inner.version(k,r)}
    fn record(&self,p:u64)->Result<Option<TransitionRecord>,BackendError>{self.inner.record(p)}
    fn record_shared(&self,p:u64)->Result<Option<Arc<TransitionRecord>>,BackendError>{self.inner.record_shared(p)}
    fn removed_at(&self,k:&EntityKey)->Result<Option<u64>,BackendError>{self.inner.removed_at(k)}
    fn incoming_at(&self,k:&EntityKey,p:u64)->Result<Vec<RefEdge>,BackendError>{self.inner.incoming_at(k,p)}
    fn keys_at(&self,e:&str,p:u64)->Result<Vec<EntityKey>,BackendError>{self.inner.keys_at(e,p)}
    fn keys_by_field_at(&self,e:&str,f:&str,v:&Value,p:u64)->Result<Option<Vec<EntityKey>>,BackendError>{self.inner.keys_by_field_at(e,f,v,p)}
    fn used_at(&self,k:&EntityKey,p:u64)->Result<bool,BackendError>{self.inner.used_at(k,p)}
    fn commit(&mut self,e:&str,v:&[EntityVersion],r:&[EntityKey],f:&[RefChange],t:&TransitionRecord,h:&Head)->Result<CasOutcome,BackendError>{
        // This diagnostic copy is inside the measured product interval. It is not a cache or authority.
        let captured=CommitCall{expected_last_record:e.into(),versions:v.to_vec(),removals:r.to_vec(),ref_changes:f.to_vec(),record:t.clone(),new_head:h.clone()};
        let outcome=self.inner.commit(e,v,r,f,t,h)?;
        if outcome==CasOutcome::Applied {*self.last.borrow_mut()=Some(captured);}
        Ok(outcome)
    }
}
impl<B:RecoveryBackend> RecoveryBackend for Capture<B>{
    fn save_operation(&self,id:&str,r:&RecoveryRecord)->Result<(),BackendError>{self.inner.save_operation(id,r)}
    fn load_operation(&self,id:&str)->Result<Option<RecoveryRecord>,BackendError>{self.inner.load_operation(id)}
}
