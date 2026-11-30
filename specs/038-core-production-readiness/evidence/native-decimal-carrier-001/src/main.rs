use behavior_core::decimal::{Dec, NumError};
use behavior_core::exact::Exact;

fn main() {
    let input = "9999999999999999999999999999";
    let larger = Dec::parse_str(input)
        .unwrap()
        .checked_add(&Dec::from_i64(1))
        .unwrap();
    let text = larger.to_normalized_string();
    assert_eq!(text, "10000000000000000000000000000");
    let parse_error = Dec::parse_str(&text).unwrap_err();
    assert_eq!(parse_error, NumError::Invalid);
    let exact = Exact::from_dec(&larger);
    assert_eq!(exact.to_text(), text);
    assert_eq!(exact.bits(), (94, 1));
    let encoding_error = exact.to_dec().unwrap_err();
    assert_eq!(encoding_error, NumError::NotRepresentable);
    let (mantissa, scale) = larger.mantissa_scale();
    println!("{}", serde_json::json!({
        "format":"core038.native-decimal-carrier-probe.v1",
        "input":input,"added":1,"result":text,
        "mantissa":mantissa.to_string(),"scale":scale,
        "reparse_error":format!("{parse_error:?}"),
        "exact_to_dec_error":format!("{encoding_error:?}"),
        "exact_bits":exact.bits(),
        "scope":"Public native decimal primitives; no fresh-Core execution or universal source correspondence claim"
    }));
}
