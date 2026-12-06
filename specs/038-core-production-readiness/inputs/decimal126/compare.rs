use std::str::FromStr;

fn observable<D, E: std::fmt::Debug + std::fmt::Display>(
    result: Result<D, E>,
    serialize: impl FnOnce(D) -> [u8; 16],
) -> Result<[u8; 16], (String, String)> {
    result.map(serialize).map_err(|e| (format!("{e:?}"), e.to_string()))
}

#[derive(Default)]
struct Counts {
    inputs: usize,
    exact_ok: usize,
    round_ok: usize,
}

impl Counts {
    fn check(&mut self, text: &str) {
        let exact = observable(original::Decimal::from_str_exact(text), |d| d.serialize());
        let next = observable(indexed::Decimal::from_str_exact(text), |d| d.serialize());
        assert_eq!(next, exact, "exact {text:?}");
        let round = observable(original::Decimal::from_str(text), |d| d.serialize());
        let next = observable(indexed::Decimal::from_str(text), |d| d.serialize());
        assert_eq!(next, round, "round {text:?}");
        self.inputs += 1;
        self.exact_ok += usize::from(exact.is_ok());
        self.round_ok += usize::from(round.is_ok());
    }
}

fn enumerate(s: &mut String, remaining: usize, counts: &mut Counts) {
    counts.check(s);
    if remaining > 0 {
        for c in ['0', '1', '9', '.', '-', '+', '_', 'q', 'é', '０', '\0'] {
            s.push(c);
            enumerate(s, remaining - 1, counts);
            s.pop();
        }
    }
}

fn main() {
    let mut counts = Counts::default();
    for input in [
        "", "0", "12", "-0.00", "1.5", "1_2", "18446744073709551615",
        "18446744073709551616", "79228162514264337593543950335",
        "79228162514264337593543950336", "7922816251426433759354395033.5",
        "7922816251426433759354395033.55", "0.99999999999999999999999999995",
        "0.9999999999999999999999999999___5", "0.99999999999999999999999999995zzz",
    ] {
        counts.check(input);
    }
    for prefix in ["", "+", "-"] {
        for width in 0..=96 {
            for digit in ["0", "1", "5", "9"] {
                let digits = digit.repeat(width);
                let mixed: String = "1234567890".chars().cycle().take(width).collect();
                for body in [&digits, &mixed] {
                    for split in 0..=width {
                        let head = &body[..split];
                        let tail = &body[split..];
                        counts.check(&format!("{prefix}{head}.{tail}"));
                        counts.check(&format!("{prefix}{head}.{tail}__5"));
                        counts.check(&format!("{prefix}{head}{tail}z"));
                    }
                    counts.check(&format!("{prefix}{body}"));
                }
            }
        }
    }
    enumerate(&mut String::new(), 5, &mut counts);
    assert!(counts.exact_ok > 0 && counts.exact_ok < counts.inputs);
    assert!(counts.round_ok > counts.exact_ok && counts.round_ok < counts.inputs);
    println!("matched {} inputs in both modes; exact successes {}, rounded successes {}",
        counts.inputs, counts.exact_ok, counts.round_ok);
}
