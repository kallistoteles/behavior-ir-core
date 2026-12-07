use serde_json::{Value,json};
use std::hint::black_box;
use std::time::Instant;

fn compare(left:&Value,right:&Value) -> bool {
    let old=original::record::compare(left,right);
    let new=candidate::record::compare(left,right);
    assert_eq!(new.to_json_string(),old.to_json_string());
    old.matches
}

fn replay(
    original_module:&original::semantic::module::Module,
    candidate_module:&candidate::semantic::module::Module,
    text:&str,
) -> bool {
    let old=original::invocation::InvocationRecord::from_replay(original_module,text)
        .map(|r| (r.to_json_string(),r.diagnostics().clone(),r.record_id().to_owned()))
        .map_err(|e| (format!("{e:?}"),e.to_string()));
    let new=candidate::invocation::InvocationRecord::from_replay(candidate_module,text)
        .map(|r| (r.to_json_string(),r.diagnostics().clone(),r.record_id().to_owned()))
        .map_err(|e| (format!("{e:?}"),e.to_string()));
    assert_eq!(new,old);
    old.is_ok()
}

const ROUNDS: usize=7;
fn median(rounds:&mut [u128; ROUNDS]) -> u128 {
    rounds.sort_unstable();
    rounds[ROUNDS/2]
}

fn timed(mut call:impl FnMut(), repetitions:u128) -> u128 {
    let start=Instant::now();
    for _ in 0..repetitions { call(); }
    start.elapsed().as_nanos()/repetitions
}

fn medians(mut old:impl FnMut(),mut new:impl FnMut(),repetitions:u128)->(u128,u128) {
    old();new();
    let (mut original,mut candidate)=([0;ROUNDS],[0;ROUNDS]);
    for index in 0..ROUNDS {
        if index%2==0 {
            original[index]=timed(&mut old,repetitions);
            candidate[index]=timed(&mut new,repetitions);
        } else {
            candidate[index]=timed(&mut new,repetitions);
            original[index]=timed(&mut old,repetitions);
        }
    }
    (median(&mut original),median(&mut candidate))
}

fn nested(depth:usize)->Value {
    (0..depth).fold(json!(true),|value,_|Value::Array(vec![value]))
}

fn main() {
    let paths:Vec<_>=std::env::args_os().skip(1).collect();
    assert_eq!(paths.len(),2);
    let mut comparison_rows=0;
    let mut replay_rows=0;
    for (index,path) in paths.into_iter().enumerate() {
        let support:Value=serde_json::from_str(&std::fs::read_to_string(path).unwrap()).unwrap();
        let program=support["provenance"]["program"].as_str().unwrap();
        let text=support["observation"].as_str().unwrap();
        let older=original::admit(program).unwrap();
        let newer=candidate::admit(program).unwrap();
        let value:Value=serde_json::from_str(text).unwrap();
        let separately_decoded:Value=serde_json::from_str(text).unwrap();
        assert!(compare(&value,&separately_decoded));
        assert!(replay(&older,&newer,text));
        comparison_rows+=1;
        replay_rows+=1;
        for key in value.as_object().unwrap().keys() {
            let mut missing=value.clone();
            missing.as_object_mut().unwrap().remove(key);
            assert!(!compare(&value,&missing));
            assert!(!compare(&missing,&value));
            comparison_rows+=2;
            for x in [json!(false),json!(17),json!("invalid"),json!(null),json!([]),json!({})] {
                let mut altered=value.clone();
                altered[key]=x;
                compare(&value,&altered);
                replay(&older,&newer,&altered.to_string());
                comparison_rows+=1;
                replay_rows+=1;
            }
        }
        for depth in [0,63,64,65,123,124,125,126,127,128,140] {
            let mut altered=value.clone();
            altered["outcome"]["record"]["unknown"]=nested(depth);
            assert!(!compare(&value,&altered));
            assert!(!replay(&older,&newer,&altered.to_string()));
            comparison_rows+=1;
            replay_rows+=1;
        }
        let mut altered=value.clone();
        altered["outcome"]["record"]["unknown"]=json!([u64::MAX,i64::MIN,1.5,"é\0"]);
        assert!(!compare(&value,&altered));
        assert!(!replay(&older,&newer,&altered.to_string()));
        assert!(!replay(&older,&newer,"{\"format\":1,\"format\":2}"));
        comparison_rows+=1;
        replay_rows+=2;
        let (old_compare,new_compare)=medians(
            ||{black_box(original::record::compare(black_box(&value),black_box(&separately_decoded)));},
            ||{black_box(candidate::record::compare(black_box(&value),black_box(&separately_decoded)));},
            64,
        );
        let (old_replay,new_replay)=medians(
            ||{black_box(original::invocation::InvocationRecord::from_replay(&older,black_box(text)).unwrap());},
            ||{black_box(candidate::invocation::InvocationRecord::from_replay(&newer,black_box(text)).unwrap());},
            16,
        );
        println!("{}",json!({"sample":index,"record_bytes":text.len(),"rounds":ROUNDS,
            "compare_repetitions":64,"replay_repetitions":16,
            "old_compare_ns":old_compare,"new_compare_ns":new_compare,
            "old_replay_ns":old_replay,"new_replay_ns":new_replay}));
    }
    println!("{}",json!({"comparison_rows":comparison_rows,"replay_rows":replay_rows,
                         "exact_values_and_diagnostics_equal":true}));
}
