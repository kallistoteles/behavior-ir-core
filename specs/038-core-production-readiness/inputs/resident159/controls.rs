use behavior_core::{admit, canonical, semantic::module::Module, serialize};
use serde_json::{Value, json};
use std::sync::{Arc, Barrier};

fn reference(module: &Module) -> String {
    canonical::to_canonical_string(&serialize::to_wire_value(module)).unwrap()
}

fn concurrent_cold_reads(module: &Module, expected: &str) {
    let barrier = Arc::new(Barrier::new(8));
    std::thread::scope(|scope| {
        let workers: Vec<_> = (0..8)
            .map(|_| {
                let barrier = Arc::clone(&barrier);
                scope.spawn(move || {
                    barrier.wait();
                    assert_eq!(serialize::to_wire_json(module), expected);
                    assert_eq!(serialize::to_wire_json(module), expected);
                    #[cfg(instrumented)]
                    return serialize::resident159_wire();
                    #[cfg(not(instrumented))]
                    (0, 0)
                })
            })
            .collect();
        let counts = workers.into_iter().map(|worker| worker.join().unwrap())
            .fold((0, 0), |(calls, renders), (c, r)| (calls + c, renders + r));
        #[cfg(instrumented)]
        assert_eq!(counts, (16, 1));
        #[cfg(not(instrumented))]
        let _ = counts;
    });
}

fn main() {
    let mut cases = Vec::new();
    for path in std::env::args().skip(1) {
        let wire = std::fs::read_to_string(path).unwrap();
        let original = admit(&wire).unwrap();
        let expected = reference(&original);
        let cold_clone = original.clone();
        concurrent_cold_reads(&original, &expected);
        assert_eq!(serialize::to_wire_json(&cold_clone), expected);
        let warm_clone = original.clone();
        #[cfg(instrumented)]
        let before = serialize::resident159_wire();
        let mut caller_owned = serialize::to_wire_json(&warm_clone);
        caller_owned.push_str("caller mutation");
        assert_eq!(serialize::to_wire_json(&warm_clone), expected);
        assert_eq!(serialize::to_wire_json(&original), expected);
        #[cfg(instrumented)]
        {
            let after = serialize::resident159_wire();
            assert_eq!(after.0 - before.0, 3);
            assert_eq!(after.1, before.1);
        }
        let mut changed_wire: Value = serde_json::from_str(&wire).unwrap();
        changed_wire["actions"][0]["loc"]["file"] = json!("different location, same behavior");
        let different = admit(&changed_wire.to_string()).unwrap();
        assert_eq!(original.behavior_version(), different.behavior_version());
        let changed_expected = reference(&different);
        assert_ne!(expected, changed_expected);
        assert_eq!(serialize::to_wire_json(&different), changed_expected);
        assert_eq!(serialize::to_wire_json(&different), changed_expected);
        assert_eq!(serialize::to_wire_json(&original), expected);
        cases.push(json!({
            "input_version":changed_wire["ir_version"],
            "behavior_version":original.behavior_version(),
            "wire":expected,
            "changed_wire":changed_expected
        }));
    }
    assert_eq!(cases.len(), 7);
    println!("{}", serde_json::to_string(&cases).unwrap());
}
