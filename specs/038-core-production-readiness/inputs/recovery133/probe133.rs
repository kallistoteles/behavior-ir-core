use behavior_core::eval::prepared::PreparedSnapshot;
use behavior_core::facts::Facts;
use behavior_core::invocation::{InvocationRecord, with_intent_metadata};
use serde_json::{Value, json};
use std::hint::black_box;
use std::time::Instant;

fn median(times: &mut [u128]) -> u128 {
    times.sort_unstable();
    times[times.len()/2]
}

fn main() {
    let args: Vec<_> = std::env::args_os().skip(1).collect();
    assert_eq!(args.len(), 2);
    for filename in args {
        let text=std::fs::read_to_string(filename).unwrap();
        let recovery=behavior_core::canonical::decode_strict(&text).unwrap();
        let module=behavior_core::admit(recovery["provenance"]["program"].as_str().unwrap()).unwrap();
        let saved=recovery["observation"].as_str().unwrap();
        let original=InvocationRecord::from_replay(&module,saved).unwrap();
        assert_eq!(original.to_json_string(),saved);
        assert_eq!(original.diagnostics(),&recovery["provenance"]["diagnostics"]);
        let envelope=original.as_json();
        let inner=&envelope["outcome"]["record"];
        let facts=Facts::from_json(&inner["facts"]).unwrap();
        let parent=PreparedSnapshot::new(&module,&facts).unwrap().unwrap();
        let request=json!({"data_version":envelope["data_version"],"action":envelope["capability"],
                           "state":inner["state"],"input":envelope["input"],"context":envelope["context"]});
        let retained=parent.evaluate(&module,&request.to_string(),&facts);
        assert_eq!(retained.record().as_json(),inner);
        assert!(original.check_retained_recovery(&module,&parent,&retained).unwrap());

        let other_parent=PreparedSnapshot::new(&module,&facts).unwrap().unwrap();
        assert!(original.check_retained_recovery(&module,&other_parent,&retained).unwrap());
        for record in [original.clone(),with_intent_metadata(original.clone(),Some(json!({"request":"fixture"}))).unwrap()] {
            let text=record.to_json_string();
            let replayed=InvocationRecord::from_replay_retained(&module,&text,&parent,&retained).unwrap();
            assert_eq!(replayed.to_json_string(),text);
            assert_eq!(record.diagnostics(),replayed.diagnostics());
            assert!(record.check_retained_recovery(&module,&parent,&retained).unwrap());
            assert!(record.check_retained_recovery(&module,&other_parent,&retained).unwrap());
        }
        let mut fallback_outcomes=Vec::new();
        for depth in [70,140] {
            let nested=(0..depth).fold(json!(true),|value,_| json!([value]));
            let record=with_intent_metadata(original.clone(),Some(json!({"depth":nested}))).unwrap();
            assert!(!record.check_retained_recovery(&module,&parent,&retained).unwrap());
            let text=record.to_json_string();
            let replayed=InvocationRecord::from_replay_retained(&module,&text,&parent,&retained);
            assert_eq!(replayed.is_ok(),depth==70);
            if let Ok(replayed) = replayed {
                assert_eq!(replayed.to_json_string(),text);
                assert_eq!(replayed.diagnostics(),record.diagnostics());
            }
            fallback_outcomes.push(json!({"depth":depth,"accepted":depth==70}));
        }
        let mut changed:Value=serde_json::from_str(saved).unwrap();
        changed["record_id"]=json!("invocation:forged");
        assert!(InvocationRecord::from_replay_retained(&module,&changed.to_string(),&parent,&retained).is_err());

        let mut old=Vec::new();
        let mut new=Vec::new();
        const BATCH:u128=12;
        for round in 0..7 {
            let mut reference=|| {
                let t=Instant::now();
                for _ in 0..BATCH {
                    let recovered=InvocationRecord::from_replay_retained(
                        black_box(&module),black_box(saved),black_box(&parent),black_box(&retained),
                    ).unwrap();
                    assert_eq!(recovered.to_json_string(),saved);
                    assert_eq!(recovered.diagnostics(),original.diagnostics());
                    black_box(recovered);
                }
                old.push(t.elapsed().as_nanos()/BATCH);
            };
            let mut candidate=|| {
                let t=Instant::now();
                for _ in 0..BATCH {
                    assert!(black_box(&original).check_retained_recovery(
                        black_box(&module),black_box(&parent),black_box(&retained),
                    ).unwrap());
                }
                new.push(t.elapsed().as_nanos()/BATCH);
            };
            if round%2==0 { reference(); candidate(); } else { candidate(); reference(); }
        }
        println!("{}",json!({"observation_bytes":saved.len(),"matched":true,
                              "wrong_epoch_exact_fallback":true,"intent_metadata_exact":true,
                              "wire_fallback":fallback_outcomes,"forged_identity_rejected":true,
                              "old_ns":median(&mut old),"new_ns":median(&mut new),"rounds":7,"iterations":BATCH}));
    }
}
