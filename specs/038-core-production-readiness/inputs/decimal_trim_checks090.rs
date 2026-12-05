use super::*;
fn reference_parse_str(s: &str) -> Result<Dec, NumError> {
    let body = s.strip_prefix('-').unwrap_or(s);
    let (int_part, frac_part) = match body.split_once('.') {
        Some((i, f)) => (i, Some(f)),
        None => (body, None),
    };
    let digits_ok = |p: &str| !p.is_empty() && p.bytes().all(|b| b.is_ascii_digit());
    if !digits_ok(int_part) || frac_part.is_some_and(|f| !digits_ok(f)) {
        return Err(NumError::Invalid);
    }
    let all: String = int_part
        .chars()
        .chain(frac_part.unwrap_or("").chars())
        .collect();
    let significant = all.trim_start_matches('0').len();
    if significant > MAX_DIGITS || frac_part.is_some_and(|f| f.len() > MAX_DIGITS) {
        return Err(NumError::Invalid);
    }
    Decimal::from_str_exact(s)
        .map(|value| Dec(value))
        .map_err(|_| NumError::Invalid)
}
pub(crate) fn run() -> usize {
 let mut checks=0;
 for text in crate::corpus() {
  let length=super::significant_len(&text);
  assert_eq!(length,text.trim_start_matches('0').len(),"leading-zero length: {text:?}");
  assert!(length<=text.len() && text.is_char_boundary(text.len()-length));
  let got=Dec::parse_str(&text).map(|d|d.to_normalized_string());
  let wanted=reference_parse_str(&text).map(|d|d.to_normalized_string());
  assert_eq!(got,wanted,"decimal outcome: {text:?}");checks+=1;
 }
 for zeroes in 0..=80 {
  for number in ["0","1","12.34","0.0001","9999999999999999999999999999","12345678901234567890123456789","-0","-000.000","1.","1e2",".0","NaN","Inf","--1","+1"] {
   let text=format!("{}{number}","0".repeat(zeroes));
   assert_eq!(Dec::parse_str(&text).map(|d|d.to_normalized_string()),reference_parse_str(&text).map(|d|d.to_normalized_string()),"prefixed decimal: {text:?}");checks+=1;
  }
 }
 assert_eq!(Dec::parse_str("-000.000").unwrap().to_normalized_string(),"0");
 assert!(Dec::parse_str("1.00000000000000000000000000000").is_err());
 checks
}
