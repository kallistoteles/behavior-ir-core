pub mod candidate;
pub mod original;

#[derive(Debug, PartialEq, Eq)]
enum Outcome {
    Accepted {
        mantissa: i128,
        scale: u32,
        normalized: String,
        fixed: String,
        serialized: [u8; 16],
    },
    Rejected {
        variant: String,
        message: String,
    },
}

macro_rules! observe {
    ($parser:ident, $result:expr) => {
        match $result {
            Ok(dec) => {
                let (mantissa, scale) = dec.mantissa_scale();
                Outcome::Accepted {
                    mantissa,
                    scale,
                    normalized: dec.to_normalized_string(),
                    fixed: $parser::fixed_text(&dec, scale.try_into().expect("decimal scale")),
                    serialized: dec.raw_representation(),
                }
            }
            Err(error) => Outcome::Rejected {
                variant: format!("{error:?}"),
                message: error.to_string(),
            },
        }
    };
}

fn encoding(mantissa: i128, scale: u32) -> [u8; 16] {
    let flags = (scale << 16) | if mantissa < 0 { 1 << 31 } else { 0 };
    let magnitude = mantissa.unsigned_abs();
    let mut result = magnitude.to_le_bytes();
    result.copy_within(0..12, 4);
    result[..4].copy_from_slice(&flags.to_le_bytes());
    result
}

fn check(s: &str, count: &mut usize) {
    let a = observe!(original, original::Dec::parse_str(s));
    let b = observe!(candidate, candidate::Dec::parse_str(s));
    assert_eq!(a, b, "parse_str input {s:?}");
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
    check(&format!("{}1", "0".repeat(1_000_000)), &mut count);
    check(&format!("0.{}", "0".repeat(1_000_000)), &mut count);

    for (input, mantissa, scale, normalized, fixed) in [
        ("-0.00", 0, 2, "0", "0.00"),
        ("-12.50", -1250, 2, "-12.5", "-12.50"),
        ("000.0002", 2, 4, "0.0002", "0.0002"),
        ("1234567890123456789012345678", 1234567890123456789012345678, 0,
            "1234567890123456789012345678", "1234567890123456789012345678"),
        ("0.0000000000000000000000000001", 1, 28,
            "0.0000000000000000000000000001", "0.0000000000000000000000000001"),
    ] {
        let expected = Outcome::Accepted {
            mantissa,
            scale,
            normalized: normalized.into(),
            fixed: fixed.into(),
            serialized: encoding(mantissa, scale),
        };
        assert_eq!(observe!(original, original::Dec::parse_str(input)), expected, "{input:?}");
        assert_eq!(observe!(candidate, candidate::Dec::parse_str(input)), expected, "{input:?}");
    }
    for input in ["", "-.", "4.", "12.0.1", "1e2", "0.٣", "12345678901234567890123456789",
        "0.00000000000000000000000000001"] {
        let expected = Outcome::Rejected { variant: "Invalid".into(), message: "invalid decimal".into() };
        assert_eq!(observe!(original, original::Dec::parse_str(input)), expected, "{input:?}");
        assert_eq!(observe!(candidate, candidate::Dec::parse_str(input)), expected, "{input:?}");
    }

    for input in [
        "1844674407370954906", "1844674407370954907", "18446744073709551615",
        "18446744073709551616", "9999999999999999999999999999",
        "-9999999999999999999999999999", "10000000000000000000000000000",
        "-10000000000000000000000000000", "-0.0000000000000000000000000000",
    ] {
        check(input, &mut count);
    }

    let json_inputs = [
        r#""-0.00""#, r#""-12.50""#, r#""0.٣""#, r#""1.2.3""#,
        "-9223372036854775808", "18446744073709551615", "18446744073709551616",
        "1.25", "1e0", "null", "true", "[]",
    ];
    for repr in json_inputs {
        let v = serde_json::from_str(repr).expect("valid JSON");
        let a = observe!(original, original::Dec::from_json(&v));
        let b = observe!(candidate, candidate::Dec::from_json(&v));
        assert_eq!(a, b, "from_json input {repr}");
    }
    println!("{count} parse_str comparisons, 13 independent expectations, and {} from_json comparisons passed", json_inputs.len());
}
