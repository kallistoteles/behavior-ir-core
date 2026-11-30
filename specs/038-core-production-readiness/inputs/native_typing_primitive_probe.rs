use behavior_core::semantic::types::{EnumInfo, NominalInfo, Prim, Type, Unit};
use serde_json::{Value, json};
use std::sync::{
    Arc,
    atomic::{AtomicUsize, Ordering},
};
fn prim(p: Prim) -> u8 {
    match p {
        Prim::Bool => 0,
        Prim::Int => 1,
        Prim::Decimal => 2,
        Prim::String => 3,
    }
}
fn nom(n: &NominalInfo) -> Value {
    json!([n.name, prim(n.underlying), n.ops, n.scale, n.hash])
}
fn project(t: &Type) -> Value {
    match t {
        Type::Bool => json!(["bool"]),
        Type::Int => json!(["int"]),
        Type::Decimal => json!(["decimal"]),
        Type::String => json!(["string"]),
        Type::Option(v) => json!(["option", project(v)]),
        Type::Enum(e) => json!(["enum", e.name, e.values, e.hash]),
        Type::Nominal(n) => json!(["nominal", nom(n)]),
        Type::Exact(Unit::Dimensionless) => json!(["exact", null]),
        Type::Exact(Unit::Nominal(n)) => json!(["exact", nom(n)]),
        Type::Id(s) => json!(["id", s]),
        Type::Entity(s) => json!(["entity", s]),
    }
}
fn checked_clone(value: &Type, expected: &Value, cases: &mut usize) {
    assert_eq!(project(value), *expected);
    let cloned = value.clone();
    assert_eq!(project(&cloned), *expected);
    assert_eq!(value, &cloned);
    *cases += 1;
}
#[derive(Debug)]
struct BadEq(Arc<AtomicUsize>);
impl PartialEq for BadEq {
    fn eq(&self, _: &Self) -> bool {
        self.0.fetch_add(1, Ordering::SeqCst);
        false
    }
}
impl Eq for BadEq {}
#[derive(Debug)]
struct EffectfulEq(Arc<AtomicUsize>);
impl PartialEq for EffectfulEq {
    fn eq(&self, _: &Self) -> bool {
        self.0.fetch_add(1, Ordering::SeqCst);
        true
    }
}
impl Eq for EffectfulEq {}
#[derive(Debug)]
struct BoxEffect(Arc<AtomicUsize>);
impl PartialEq for BoxEffect {
    fn eq(&self, _: &Self) -> bool {
        self.0.fetch_add(100, Ordering::SeqCst);
        false
    }
    fn ne(&self, _: &Self) -> bool {
        self.0.fetch_add(1, Ordering::SeqCst);
        true
    }
}
fn main() {
    let mut cases = 0usize;
    let mut metadata_rejections = 0;
    for (value, expected) in [
        (Type::Bool, json!(["bool"])),
        (Type::Int, json!(["int"])),
        (Type::Decimal, json!(["decimal"])),
        (Type::String, json!(["string"])),
        (Type::Exact(Unit::Dimensionless), json!(["exact", null])),
    ] {
        checked_clone(&value, &expected, &mut cases);
    }
    for name in ["", "N", "Å", "🦀"] {
        for value in [Type::Id(name.into()), Type::Entity(name.into())] {
            let tag = if matches!(value, Type::Id(_)) {
                "id"
            } else {
                "entity"
            };
            checked_clone(&value, &json!([tag, name]), &mut cases);
        }
        for underlying in [Prim::Bool, Prim::Int, Prim::Decimal, Prim::String] {
            for mask in 0..=255u8 {
                for scale in [None, Some(0), Some(2), Some(28), Some(29), Some(255)] {
                    let hash = std::array::from_fn(|i| mask.wrapping_add(i as u8));
                    let expected = json!([name, prim(underlying), mask, scale, hash]);
                    let n = Arc::new(NominalInfo {
                        name: name.into(),
                        underlying,
                        ops: mask,
                        scale,
                        hash,
                    });
                    let before = Arc::strong_count(&n);
                    let copy = Arc::clone(&n);
                    assert!(Arc::ptr_eq(&n, &copy));
                    assert_eq!(Arc::strong_count(&n), before + 1);
                    assert_eq!(nom(&copy), expected);
                    drop(copy);
                    assert_eq!(Arc::strong_count(&n), before);
                    let separate = Arc::new(NominalInfo {
                        name: name.into(),
                        underlying,
                        ops: mask,
                        scale,
                        hash,
                    });
                    assert!(!Arc::ptr_eq(&n, &separate));
                    assert_eq!(n, separate);
                    checked_clone(
                        &Type::Nominal(n.clone()),
                        &json!(["nominal", expected]),
                        &mut cases,
                    );
                    checked_clone(
                        &Type::Exact(Unit::Nominal(n)),
                        &json!(["exact", expected]),
                        &mut cases,
                    );
                }
            }
        }
    }
    let base = NominalInfo {
        name: "N".into(),
        underlying: Prim::Decimal,
        ops: 15,
        scale: Some(2),
        hash: [9; 32],
    };
    for field in 0..36 {
        let mut changed = base.clone();
        match field {
            0 => changed.name = "other".into(),
            1 => changed.underlying = Prim::Int,
            2 => changed.ops ^= 128,
            3 => changed.scale = Some(29),
            i => changed.hash[i - 4] ^= 1,
        };
        assert_ne!(base, changed);
        assert_ne!(Arc::new(base.clone()), Arc::new(changed));
        metadata_rejections += 1;
    }
    for values in [vec!["A", "B"], vec!["B", "A"], vec![]] {
        let e = Arc::new(EnumInfo {
            name: "E".into(),
            values: values.iter().map(|s| String::from(*s)).collect(),
            hash: [3; 32],
        });
        checked_clone(
            &Type::Enum(e),
            &json!(["enum", "E", values, ([3u8; 32])]),
            &mut cases,
        );
    }
    for depth in [1, 2, 8, 32, 80] {
        let mut value = Type::Id("🦀".into());
        let mut expected = json!(["id", "🦀"]);
        for _ in 0..depth {
            value = Type::Option(Box::new(value));
            expected = json!(["option", expected]);
        }
        checked_clone(&value, &expected, &mut cases);
    }
    let counter = Arc::new(AtomicUsize::new(0));
    let bad = Arc::new(BadEq(counter.clone()));
    let same = bad.clone();
    let pointer_result = bad == same;
    let calls_after_pointer = counter.load(Ordering::SeqCst);
    let payload_result = (*bad).eq(&*same);
    let calls_after_payload = counter.load(Ordering::SeqCst);
    assert!(pointer_result);
    assert_eq!(calls_after_pointer, 0);
    assert!(!payload_result);
    assert_eq!(calls_after_payload, 1);
    counter.store(0, Ordering::SeqCst);
    let effectful = Arc::new(EffectfulEq(counter.clone()));
    let effectful_same = effectful.clone();
    assert!(effectful == effectful_same);
    let effectful_arc_calls = counter.load(Ordering::SeqCst);
    assert!((*effectful).eq(&*effectful_same));
    let effectful_direct_calls = counter.load(Ordering::SeqCst);
    assert_eq!(effectful_arc_calls, 0);
    assert_eq!(effectful_direct_calls, 1);
    counter.store(0, Ordering::SeqCst);
    let left = Box::new(BoxEffect(counter.clone()));
    let right = Box::new(BoxEffect(counter.clone()));
    assert!(left != right);
    assert_eq!(counter.load(Ordering::SeqCst), 1);
    fn optional(v: Option<Result<u8, &str>>) -> Option<Result<u8, &str>> {
        Some(v?)
    }
    assert_eq!(optional(None), None);
    assert_eq!(optional(Some(Ok(4))), Some(Ok(4)));
    assert_eq!(optional(Some(Err("same error"))), Some(Err("same error")));
    println!(
        "{}",
        json!({"format":"core038.native-typing-primitive-observations.v1","actual_core_type_clone_cases":cases,"metadata_field_rejections":metadata_rejections,"full_32_byte_hash_checked":true,"raw_upper_operation_bits_preserved":true,"raw_scale255_preserved":true,"nested_option_depth80":true,"arc_clone_shares_pointer_and_balances_refcount":true,"separate_equal_allocations_equal":true,"arbitrary_eq_model_counterexample":{"native_same_pointer_result":pointer_result,"payload_comparison_result":payload_result,"native_payload_calls":calls_after_pointer,"direct_payload_calls":calls_after_payload},"effectful_lawful_eq_counterexample":{"native_payload_calls":effectful_arc_calls,"direct_payload_calls":effectful_direct_calls},"box_ne_calls_actual_ne":true,"option_none_some_observed":true,"native_adequacy_proved":false,"whole_product_complete":false})
    );
}
