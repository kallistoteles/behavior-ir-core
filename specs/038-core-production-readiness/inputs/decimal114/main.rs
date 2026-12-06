pub const MAX_DIGITS: usize = 28;

fn original(s: &str) -> bool {
        let body = s.strip_prefix('-').unwrap_or(s);
        let (int_part, frac_part) = match body.split_once('.') {
            Some((i, f)) => (i, Some(f)),
            None => (body, None),
        };
        let digits_ok = |p: &str| !p.is_empty() && p.bytes().all(|b| b.is_ascii_digit());
        if !digits_ok(int_part) || frac_part.is_some_and(|f| !digits_ok(f)) {
            return false;
        }
        let all: String = int_part
            .chars()
            .chain(frac_part.unwrap_or("").chars())
            .collect();
        let significant = all.trim_start_matches('0').len();
        if significant > MAX_DIGITS || frac_part.is_some_and(|f| f.len() > MAX_DIGITS) {
            return false;
        }
    true
}

// Analyze the exact lexical gate. The production numeric decoder still needs the original input.
#[derive(Clone, Copy)]
struct Scan {
    significant: usize,
    fractional: usize,
    has_dot: bool,
    previous_is_digit: bool,
}

impl Scan {
    fn advance(self, byte: u8) -> Option<Self> {
        match byte {
            b'0'..=b'9' => {
                let significant = self.significant
                    + if self.significant != 0 || byte != b'0' { 1 } else { 0 };
                let fractional = self.fractional + if self.has_dot { 1 } else { 0 };
                if significant > MAX_DIGITS || fractional > MAX_DIGITS {
                    return None;
                }
                Some(Self {
                    significant,
                    fractional,
                    has_dot: self.has_dot,
                    previous_is_digit: true,
                })
            }
            b'.' if self.previous_is_digit && !self.has_dot => Some(Self {
                has_dot: true,
                previous_is_digit: false,
                ..self
            }),
            _ => None,
        }
    }
}

fn accepts_decimal_bytes(bytes: &[u8]) -> bool {
    let mut index = if !bytes.is_empty() && bytes[0] == b'-' { 1 } else { 0 };
    let mut state = Scan {
        significant: 0,
        fractional: 0,
        has_dot: false,
        previous_is_digit: false,
    };
    while index < bytes.len() {
        let Some(next) = state.advance(bytes[index]) else {
            return false;
        };
        state = next;
        index += 1;
    }
    state.previous_is_digit
}

fn check(s: &str, count: &mut usize) {
    assert_eq!(original(s), accepts_decimal_bytes(s.as_bytes()), "input {s:?}");
    *count += 1;
}

fn visit(s: &mut String, remaining: u32, count: &mut usize) {
    check(s, count);
    if remaining != 0 {
        for c in ['0', '1', '9', '.', '-', '+', 'x', ' ', '\0', 'é', '٣'] {
            s.push(c);
            visit(s, remaining - 1, count);
            s.pop();
        }
    }
}

fn main() {
    let mut count = 0;
    visit(&mut String::new(), 6, &mut count);
    for integer_len in 0..=32 {
        for fraction_len in 0..=32 {
            for sign in ["", "-"] {
                for integer_digit in ["0", "7"] {
                    for fraction_digit in ["0", "3"] {
                        let integer = integer_digit.repeat(integer_len);
                        let fraction = fraction_digit.repeat(fraction_len);
                        check(&format!("{sign}{integer}.{fraction}"), &mut count);
                    }
                }
            }
        }
        check(&"1".repeat(integer_len), &mut count);
    }
    for (input, expected) in [
        ("", false),
        ("-", false),
        ("-0", true),
        ("-.1", false),
        ("0.", false),
        ("12.01", true),
        ("12.0.1", false),
        ("000.0002", true),
        ("0.\u{ff10}", false),
        ("0.0000000000000000000000000001", true),
        ("0.00000000000000000000000000001", false),
        ("1234567890123456789012345678", true),
        ("12345678901234567890123456789", false),
    ] {
        assert_eq!(original(input), expected, "baseline {input:?}");
        assert_eq!(accepts_decimal_bytes(input.as_bytes()), expected, "candidate {input:?}");
    }
    check(&format!("{}1", "0".repeat(1_000_000)), &mut count);
    check(&format!("0.{}", "0".repeat(1_000_000)), &mut count);
    println!("{count} differential cases and 13 independent expectations passed");
}
