//! Exact comparison to the unchanged public serializer, before admission integration.
use crate::wire::*;
use crate::semantic::types::SemanticProfile;
use serde_json::{Value,json};
use std::collections::BTreeMap;
fn loc()->Loc {Loc {file:"a/å\0source".into(),line:u64::MAX}}
fn expr(kind:WExprKind)->WExpr {WExpr{kind,loc:loc()}}
fn leaf()->WExpr {expr(WExprKind::Param("p".into()))}
fn empty()->WModule {WModule {profile:SemanticProfile::CommandIntents,commands:vec![],enums:vec![],nominals:vec![],entities:vec![],derived:vec![],invariants:vec![],global_invariants:vec![],constraints:vec![],actions:vec![],reads:vec![]}}
fn actual(w:&WModule)->Value {crate::wire::admission_json::module(w).unwrap()}
fn compare(w:&WModule) {
 let expected=serde_json::to_value(w).unwrap();let got=actual(w);
 assert_eq!(got,expected,"complete pre-admission representation differs");
 assert_eq!(serde_json::to_vec(&got).unwrap(),serde_json::to_vec(&expected).unwrap());
 assert_eq!(checked_wire_lengths(&got,"$"),checked_wire_lengths(&expected,"$"));
}
fn forms()->Vec<WExprKind> {
 let b=||Box::new(leaf());
 vec![
  WExprKind::Lit{ty:WType::Option(Box::new(WType::Decimal)),value:json!({"b":[null,true,-0.0,u64::MAX],"a":"å\u{0}"})},
  WExprKind::Field{param:"p".into(),field:"f".into()},WExprKind::Param("p".into()),
  WExprKind::Derived{name:"d".into(),args:vec!["b".into(),"a".into(),"b".into()]},
  WExprKind::Op{op:OpName::And,args:vec![leaf(),leaf()]},
  WExprKind::In{arg:b(),values:vec![json!([1,2]),json!(null)]},
  WExprKind::Wrap{nominal:"N".into(),arg:b()},
  WExprKind::Rescale{nominal:"N".into(),rounding:"invalid\0rounding".into(),arg:b()},
  WExprKind::Select{entity:"E".into()},
  WExprKind::Lambda{op:LambdaOp::Where,query:b(),param:"c".into(),body:b()},
  WExprKind::StrictUnwrap(b()),
  WExprKind::EnumMap{arg:b(),to:WType::Enum("T".into()),mapping:vec![("a".into(),"z".into()),("a".into(),"b".into())],strict:false},
 ]
}
#[test]
fn every_expression_constructor_matches_the_unchanged_public_serializer() {
 let kinds=forms();assert_eq!(kinds.len(),12);
 for kind in kinds {let mut w=empty();w.global_invariants.push(WGlobalInvariant{name:"g".into(),body:expr(kind),loc:loc()});compare(&w);}
}
#[test]
fn every_module_section_and_nested_shape_matches() {
 let field=||WField{name:"f".into(),ty:WType::Option(Box::new(WType::Ref("E".into()))),loc:loc()};
 let param=||WParam{name:"p".into(),role:Some(Role::State),ty:WType::Entity("E".into())};
 let mut payload=BTreeMap::new();payload.insert("z\0".into(),leaf());payload.insert("å".into(),leaf());
 let mut w=empty();w.commands=vec![WCommand{name:"C".into(),fields:vec![field(),field()],loc:loc()}];
 w.enums=vec![WEnum{name:"T".into(),values:vec!["b".into(),"a".into(),"b".into()],loc:loc()}];
 w.nominals=vec![WNominal{name:"N".into(),underlying:WType::Decimal,ops:vec!["x".into(),"x".into()],scale:Some(u64::MAX),loc:loc()}];
 w.entities=vec![WEntity{name:"E".into(),fields:vec![field()],loc:loc()}];
 w.derived=vec![WDerived{name:"d".into(),kind:DerivedKind::Rule,params:vec![param()],body:leaf(),declared:Some(WType::Exact(Some("N".into()))),loc:loc()}];
 w.invariants=vec![WInvariant{name:"i".into(),entity:"E".into(),param:"p".into(),body:leaf(),loc:loc()}];
 w.global_invariants=vec![WGlobalInvariant{name:"g".into(),body:leaf(),loc:loc()}];
 w.constraints=vec![WConstraint{name:"c".into(),entity:"E".into(),param:"p".into(),body:leaf(),loc:loc()}];
 w.actions=vec![WAction{name:"a".into(),params:vec![param()],preconditions:vec![WCond{expr:leaf(),loc:loc()}],effects:vec![WEffect{param:"p".into(),field:"f".into(),value:leaf(),loc:loc()}],
 lifecycle:vec![WLifecycle::Create{entity:"E".into(),id:leaf(),fields:vec![("f".into(),leaf()),("f".into(),leaf())],loc:loc()},WLifecycle::Remove{param:"p".into(),loc:loc()}],
 command_effects:vec![WCommandEmission{command:"C".into(),when:Some(leaf()),payload,loc:loc()},WCommandEmission{command:"C".into(),when:None,payload:BTreeMap::new(),loc:loc()}],postconditions:vec![WCond{expr:leaf(),loc:loc()}],loc:loc()}];
 w.reads=vec![WRead{name:"value".into(),params:vec![param()],body:WReadBody::Value(leaf()),loc:loc()},WRead{name:"project".into(),params:vec![],body:WReadBody::Project{over:leaf(),param:"p".into(),items:vec![WItem::Derived("d".into()),WItem::Field("f".into())]},loc:loc()}];
 compare(&w);
}
#[test]
fn empty_optional_false_and_all_wire_types_are_preserved() {
 let mut w=empty();compare(&w);w.profile=SemanticProfile::Legacy;compare(&w);
 let types=vec![WType::Bool,WType::Int,WType::Decimal,WType::String,WType::Option(Box::new(WType::Bool)),WType::Enum("T".into()),WType::Nominal("N".into()),WType::Exact(None),WType::Exact(Some("N".into())),WType::Id("E".into()),WType::Ref("E".into()),WType::Entity("E".into())];
 for ty in types {w.derived=vec![WDerived{name:"d".into(),kind:DerivedKind::Derived,params:vec![WParam{name:"p".into(),role:None,ty}],body:leaf(),declared:None,loc:loc()}];compare(&w);}
 w.nominals=vec![WNominal{name:"N".into(),underlying:WType::Int,ops:vec![],scale:None,loc:loc()}];compare(&w);
}
#[test]
fn frozen_corpus_has_identical_complete_admission_values() {
 let text=std::fs::read_to_string(std::env::var("CORE086_CORPUS").unwrap()).unwrap();
 let rows:Value=serde_json::from_str(&text).unwrap();let rows=rows.as_array().unwrap();assert_eq!(rows.len(),202);
 let mut decoded=0;
 for row in rows {if let Ok(w)=decode_module(row["text"].as_str().unwrap()) {compare(&w);decoded+=1;}}
 assert!(decoded>97,"must include decoded admission refusals too");println!("complete decoded-wire comparisons: {decoded}");
}
#[test]
fn original_serialized_metadata_is_a_discriminating_oracle() {
 let mut w=empty();w.global_invariants.push(WGlobalInvariant{name:"g".into(),body:leaf(),loc:loc()});
 let expected=serde_json::to_value(&w).unwrap();let mut changed=actual(&w);
 changed["global_invariants"][0]["body"]["loc"]=Value::Null;
 assert_ne!(changed,expected,"the oracle must reject omitted metadata even when ordinary admission would succeed");
}
