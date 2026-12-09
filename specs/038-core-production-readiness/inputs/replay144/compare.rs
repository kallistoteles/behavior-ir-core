use serde_json::{Value, json};
use std::hint::black_box;
use std::path::Path;
use std::time::Instant;

macro_rules! comparison {
    ($module:ident, $core:ident) => {
        mod $module {
            use super::*;
            use $core as core_ir;
            use core_ir::eval::prepared::{CheckedEvaluation, PreparedSnapshot};
            use core_ir::facts::Facts;
            use core_ir::invocation::{InvocationRecord, with_intent_metadata};
            use core_ir::record::{replay, reproduce_prepared, reproduce_prepared_value};
            use core_ir::semantic::module::Module;

            pub struct Probe {
                module: Module,
                original: InvocationRecord,
                decision: Value,
                facts: Facts,
                parent: PreparedSnapshot,
                other_parent: PreparedSnapshot,
                checked: CheckedEvaluation,
                other_request: CheckedEvaluation,
            }

            fn ordered_error<T, E: std::fmt::Display>(
                result: Result<T, E>,
                project: impl FnOnce(T) -> Value,
            ) -> Value {
                match result {
                    Ok(value) => json!({"ok":project(value)}),
                    Err(error) => json!({"error":error.to_string()}),
                }
            }

            fn checked_value(checked: CheckedEvaluation) -> Value {
                json!({"decision":checked.record().as_json(),
                       "diagnostics":checked.record().diagnostics(),
                       "facts":checked.observed().facts.to_json(),
                       "fields":format!("{:?}", checked.observed().fields)})
            }

            impl Probe {
                pub fn new(path: &Path) -> Self {
                    let source = std::fs::read_to_string(path).unwrap();
                    let recovery = core_ir::canonical::decode_strict(&source).unwrap();
                    let module =
                        core_ir::admit(recovery["provenance"]["program"].as_str().unwrap()).unwrap();
                    let saved = recovery["observation"].as_str().unwrap();
                    let original = InvocationRecord::from_replay(&module, saved).unwrap();
                    assert_eq!(original.to_json_string(), saved);
                    assert_eq!(original.diagnostics(), &recovery["provenance"]["diagnostics"]);
                    let envelope = original.as_json();
                    let decision = envelope["outcome"]["record"].clone();
                    let facts = Facts::from_json(&decision["facts"]).unwrap();
                    let parent = PreparedSnapshot::new(&module, &facts).unwrap().unwrap();
                    let other_parent = PreparedSnapshot::new(&module, &facts).unwrap().unwrap();
                    let mut request = json!({"data_version":envelope["data_version"],
                         "action":envelope["capability"],"state":decision["state"],
                         "input":envelope["input"],"context":envelope["context"]});
                    let checked = parent.evaluate(&module, &request.to_string(), &facts);
                    assert_eq!(checked.record().as_json(), &decision);
                    request["data_version"] = json!("different-request");
                    let other_request = parent.evaluate(&module, &request.to_string(), &facts);
                    Self {
                        module, original, decision, facts, parent, other_parent, checked,
                        other_request,
                    }
                }

                fn check_decision(
                    &self,
                    input: &Value,
                    parent: &PreparedSnapshot,
                    hint: Option<&CheckedEvaluation>,
                ) -> Value {
                    ordered_error(
                        reproduce_prepared_value(&self.module, input, &self.facts, parent, hint),
                        checked_value,
                    )
                }

                pub fn controls(&self) -> Vec<(String, Value)> {
                    let mut rows = vec![
                        ("matching_decision".into(), self.check_decision(&self.decision,&self.parent,Some(&self.checked))),
                        ("without_hint".into(), self.check_decision(&self.decision,&self.parent,None)),
                        ("wrong_epoch_decision".into(), self.check_decision(&self.decision,&self.other_parent,Some(&self.checked))),
                        ("wrong_request_decision".into(), self.check_decision(&self.decision,&self.parent,Some(&self.other_request))),
                    ];
                    for (name, parent, hint) in [
                        ("matching_invocation",&self.parent,&self.checked),
                        ("other_epoch_invocation",&self.other_parent,&self.checked),
                        ("other_request_invocation",&self.parent,&self.other_request),
                    ] {
                        let outcome=ordered_error(self.original.check_retained_recovery(&self.module,parent,hint),|x|json!(x));
                        assert_eq!(outcome,json!({"ok":true}));
                        rows.push((name.into(),outcome));
                    }
                    for depth in [0,63,64,70,120,124,125,126,140] {
                        let nested=(0..depth).fold(json!(true),|value,_|json!([value]));
                        let mut record=self.decision.clone();
                        record["unrecognized"]=nested.clone();
                        rows.push((format!("strict_decision_depth_{depth}"),
                                   self.check_decision(&record,&self.parent,Some(&self.checked))));
                        let with_intent=with_intent_metadata(self.original.clone(),Some(json!({"nested":nested}))).unwrap();
                        let observation=with_intent.to_json_string();
                        rows.push((format!("retained_intent_depth_{depth}"),
                            ordered_error(with_intent.check_retained_recovery(&self.module,&self.parent,&self.checked),|x|json!(x))));
                        rows.push((format!("replay_intent_depth_{depth}"),
                            ordered_error(InvocationRecord::from_replay(&self.module,&observation),
                                          |x|json!({"reply":x.to_json_string(),"diagnostics":x.diagnostics()}))));
                    }
                    for (field, value) in [
                        ("record_version",json!("unknown")),
                        ("validation_profile",json!("unknown")),
                        ("behavior_version",json!("other")),
                        ("semantic_profile",Value::Null),
                        ("data_version",json!("other")),
                        ("state",json!({})),
                        ("context",json!(0.7)),
                        ("commands",json!({"intents":[{},{}]})),
                        ("result",json!("DENY")),
                    ] {
                        let mut record=self.decision.clone();
                        record[field]=value;
                        rows.push((format!("decision_{field}"),self.check_decision(&record,&self.parent,Some(&self.checked))));
                    }
                    let serialized=self.decision.to_string();
                    let duplicate=serialized.replacen('{',"{\"result\":\"ALTERED\",",1);
                    for (label, text) in [("duplicate",duplicate.as_str()),("incomplete","{\"record_version\":")] {
                        rows.push((label.into(),
                            ordered_error(reproduce_prepared(&self.module,text,&self.facts,&self.parent,Some(&self.checked)),checked_value)));
                        let result=replay(&self.module,text);
                        rows.push((format!("ordinary_{label}"),json!({"matches":result.matches,"diff":result.diff})));
                    }
                    rows
                }

                pub fn time(&self, phase: usize) -> u64 {
                    let start = Instant::now();
                    for _ in 0..8 {
                        match phase {
                            0 => assert!(black_box(&self.original).check_retained_recovery(black_box(&self.module),
                                     black_box(&self.parent),black_box(&self.checked)).unwrap()),
                            1 => {
                                let result=reproduce_prepared_value(
                                    black_box(&self.module),black_box(&self.decision),black_box(&self.facts),
                                    black_box(&self.parent),Some(black_box(&self.checked))).unwrap();
                                assert_eq!(result.record().as_json(), &self.decision);
                            }
                            2 => assert!(black_box(&self.original).check_retained_recovery(black_box(&self.module),
                                     black_box(&self.other_parent),black_box(&self.checked)).unwrap()),
                            _ => unreachable!(),
                        }
                    }
                    u64::try_from(start.elapsed().as_nanos()).unwrap()/8
                }
            }
        }
    };
}

comparison!(baseline, original_core);
comparison!(candidate, trial_core);

fn main() {
    let dir = Path::new("inputs");
    let mut output = Vec::new();
    for filename in ["finish.json", "activate.json"] {
        let path = dir.join(filename);
        let before = baseline::Probe::new(&path);
        let after = candidate::Probe::new(&path);
        let a = before.controls();
        let b = after.controls();
        assert_eq!(a.len(), b.len());
        let mut outcomes = Vec::new();
        for (old, new) in a.iter().zip(&b) {
            assert!(old == new, "different result for {filename} {}", old.0);
            let name = old.0.as_str();
            outcomes.push(json!({"case":name,"error":old.1.get("error").is_some()}));
        }
        let mut phases = Vec::new();
        for (i, name) in [
            "retained_invocation",
            "retained_decision",
            "different_epoch_invocation",
        ]
        .into_iter()
        .enumerate()
        {
            let mut rows = Vec::new();
            for round in 0..7 {
                let (base, trial) = if round % 2 == 0 {
                    (before.time(i), after.time(i))
                } else {
                    let first = after.time(i);
                    (before.time(i), first)
                };
                rows.push([base, trial]);
            }
            phases.push(json!({"phase":name,"pairs_ns":rows}));
        }
        output.push(json!({"fixture":filename,"controls":outcomes,"phases":phases,"iterations":8}));
    }
    println!("{}", json!(output));
}
