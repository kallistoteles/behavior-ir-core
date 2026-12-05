use super::*;
fn reference_digits_with_scale(k: &BigInt, scale: u32) -> String {
    let neg = k.sign() == Sign::Minus;
    let digits = k.abs().to_string();
    let s = scale as usize;
    let text = if s == 0 {
        digits
    } else {
        let padded = format!("{digits:0>width$}", width = s + 1);
        let (int, frac) = padded.split_at(padded.len() - s);
        let frac = frac.trim_end_matches('0');
        if frac.is_empty() {
            int.to_string()
        } else {
            format!("{int}.{frac}")
        }
    };
    if neg && text.chars().any(|c| c != '0' && c != '.') {
        format!("-{text}")
    } else {
        text
    }
}
pub(crate) fn run() -> usize {
 let mut checks=0;
 for text in crate::corpus() {
  let end=super::fraction_end(&text);
  assert!(end<=text.len() && text.is_char_boundary(end),"suffix boundary: {text:?}");
  assert_eq!(text.split_at(end).0,text.trim_end_matches('0'),"trailing-zero text: {text:?}");checks+=1;
 }
 let scales=[0u32,1,2,3,6,12,28,64,128,255];
 for n in -1024i64..=1024 {
  for scale in scales {
   let k=BigInt::from(n);
   assert_eq!(super::digits_with_scale(&k,scale),reference_digits_with_scale(&k,scale),"formatted n={n},scale={scale}");checks+=1;
  }
 }
 let huge=(BigInt::from(1u8)<<511u32)-1u8;
 for k in [huge.clone(),-huge,BigInt::from(0),BigInt::from(1000000000i64)] {
  for scale in scales {assert_eq!(super::digits_with_scale(&k,scale),reference_digits_with_scale(&k,scale));checks+=1;}
 }
 for scale in scales {assert_eq!(super::digits_with_scale(&BigInt::from(0),scale),"0");}
 checks
}
