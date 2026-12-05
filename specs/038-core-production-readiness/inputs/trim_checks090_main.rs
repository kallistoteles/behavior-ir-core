#![forbid(unsafe_code)]
#[path = "@DECIMAL@"] mod decimal;
#[path = "@EXACT@"] mod exact;
fn corpus()->Vec<String> {
 let alphabet=['0','1','.','-','å','😺','\u{301}','\0'];
 let mut all=vec![String::new()];let mut level=vec![String::new()];
 for _ in 0..4 {let mut next=Vec::new();for prefix in &level {for c in alphabet {let mut s=prefix.clone();s.push(c);next.push(s);}}all.extend(next.clone());level=next;}
 for n in [28,64,128] {all.push("0".repeat(n));all.push(format!("{}å{}","0".repeat(n),"0".repeat(n)));}
 all
}
fn main(){let d=decimal::run_trim_checks();let e=exact::run_trim_checks();println!("zero trim checks passed: decimal={d} exact={e}");}
