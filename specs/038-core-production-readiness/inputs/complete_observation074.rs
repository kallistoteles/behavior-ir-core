//! The original 035 full observation shape and unchanged external Safety validator.
use crate::{BenchResult, library};
use behavior_engine::{semantic::Module, store::{Backend, Store, documents::HistoryRef}};
use behavior_models::safety::{FieldOwnershipInput, LifecycleDependencyInput, UncertifiedSafetyAnalysis, analyze_with_dependencies};
use serde_json::{Value,json};

pub fn analysis(m:&Module)->BenchResult<UncertifiedSafetyAnalysis>{
    let parents=FieldOwnershipInput::from_json(&json!({"id":"parents","entity":"Parent","writers":{"phase":["stop","reopen"]},"creators":["create_parent"],"removers":["remove_parent"]})).map_err(library)?;
    let children=FieldOwnershipInput::from_json(&json!({"id":"children","entity":"Child","writers":{"phase":["activate","finish"],"owner":[]},"creators":["create_child"],"removers":["remove_child"]})).map_err(library)?;
    let dependency=LifecycleDependencyInput::from_json(&json!({"id":"relation","parent":"Parent","child":"Child","owner_field":"owner","parent_state":"phase","child_state":"phase","prohibited":["Abandoned","Gone"],"terminal":["Terminal"],"ownership":["parents","children"]})).map_err(library)?;
    analyze_with_dependencies(m,&[parents,children],&[dependency]).map_err(library)
}
pub fn complete<B:Backend>(s:&Store<B>,m:&Module,a:&UncertifiedSafetyAnalysis,invocation:Value,bundle:Value,commit_arguments:Value,before:&HistoryRef,after:&HistoryRef)->BenchResult<Value>{
    assert_eq!(&s.current_history()?,after);
    let validity=behavior_models::safety::snapshot::validate_store_snapshot(m,a,s,after);
    let export=s.export_seed_at(m,after)?;
    let(mut parents,mut children)=(serde_json::Map::new(),serde_json::Map::new());
    for row in export.seed {
        let id=row.value["id"].as_str().ok_or("missing seed identity")?.to_owned();
        match row.entity.as_str(){
            "Parent"=>{parents.insert(id,row.value["phase"].clone());},
            "Child"=>{children.insert(id,json!({"phase":row.value["phase"],"owner":row.value["owner"]}));},
            _=>return Err("unexpected entity".into())
        }
    }
    Ok(json!({"invocation":invocation,"bundle":bundle,"transition_record":commit_arguments.get("record"),"commit_arguments":commit_arguments,"before_history":before.as_json(),"after_history":after.as_json(),"post_state":{"parents":parents,"children":children},"original_property_outcomes":{"status":validity.status()}}))
}
