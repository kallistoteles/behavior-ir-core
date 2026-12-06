use serde_json::Value;
use std::borrow::Cow;
use std::hint::black_box;
use std::time::Instant;

#[allow(dead_code)]
mod canonical;

fn borrowed_checked<'a>(
    value: &'a Value,
    same_value_text: &str,
) -> Result<Cow<'a, Value>, canonical::CanonicalError> {
    match canonical::borrow_strict_value(value) {
        Some(checked) => Ok(Cow::Borrowed(checked)),
        None => canonical::decode_strict(same_value_text).map(Cow::Owned),
    }
}

fn check(value: &Value, text: &str) -> bool {
    let candidate = borrowed_checked(value, text);
    let used_borrow = matches!(candidate, Ok(Cow::Borrowed(_)));
    assert_eq!(
        candidate.as_ref().map(Cow::as_ref),
        canonical::decode_strict(text).as_ref(),
        "same immutable value and exact strict decode"
    );
    used_borrow
}

fn nested(depth: usize) -> Value {
    (0..depth).fold(Value::Null, |v, _| Value::Array(vec![v]))
}

const ITERATIONS: u128 = 64;
const ROUNDS: usize = 7;

fn measure(mut operation: impl FnMut()) -> u128 {
    let start = Instant::now();
    for _ in 0..ITERATIONS {
        operation();
    }
    start.elapsed().as_nanos() / ITERATIONS
}

fn benchmark(text: &str, value: &Value) -> [u128; 3] {
    assert!(check(value, text));
    let baseline = || {
        let v = canonical::decode_strict(black_box(text)).unwrap();
        black_box(v);
    };
    let borrow = || {
        let v = borrowed_checked(black_box(value), black_box(text)).unwrap();
        black_box(v);
    };
    let clone_owned = || {
        let v = borrowed_checked(black_box(value), black_box(text)).unwrap();
        black_box(v.into_owned());
    };
    baseline();
    borrow();
    clone_owned();
    let mut samples = [[0; ROUNDS]; 3];
    for round in 0..ROUNDS {
        match round % 3 {
            0 => {
                samples[0][round] = measure(baseline);
                samples[1][round] = measure(borrow);
                samples[2][round] = measure(clone_owned);
            }
            1 => {
                samples[1][round] = measure(borrow);
                samples[2][round] = measure(clone_owned);
                samples[0][round] = measure(baseline);
            }
            _ => {
                samples[2][round] = measure(clone_owned);
                samples[0][round] = measure(baseline);
                samples[1][round] = measure(borrow);
            }
        }
    }
    samples.map(|mut row| {
        row.sort_unstable();
        row[ROUNDS / 2]
    })
}

fn main() {
    let args: Vec<_> = std::env::args_os().skip(1).collect();
    assert_eq!(args.len(), 2);
    for (index, path) in args.into_iter().enumerate() {
        let text = std::fs::read_to_string(path).unwrap();
        let value = canonical::decode_strict(&text).unwrap();
        assert_eq!(value.to_string(), text);
        let [decode, borrow, clone] = benchmark(&text, &value);
        println!("{}", serde_json::json!({
            "sample": index, "bytes": text.len(), "strict_decode_median_ns": decode,
            "value_borrow_median_ns": borrow, "value_borrow_then_clone_median_ns": clone,
            "rounds": ROUNDS, "iterations_per_round": ITERATIONS, "exact_value": true
        }));
    }
    for (value, uses_borrow) in [
        (serde_json::json!({"é": [true, null, u64::MAX, i64::MIN, "a\0\n"]}), true),
        (nested(64), true),
        (nested(65), false),
        (nested(145), false),
        (serde_json::json!({"nested": [1.5]}), false),
    ] {
        let data = value.to_string();
        assert_eq!(check(&value, &data), uses_borrow);
    }
    assert!(canonical::decode_strict("{\"x\":1,\"x\":2}").is_err());
    let wrong = serde_json::json!({"x":2});
    let wrong_text = "{\"x\":1}";
    assert_ne!(
        borrowed_checked(&wrong, wrong_text).unwrap().as_ref(),
        &canonical::decode_strict(wrong_text).unwrap()
    );
    println!("{}", serde_json::json!({"edge_controls":5,"duplicate_keys_refused":true,
                                      "wrong_pair_rejected_by_exact_comparison":true}));
}
