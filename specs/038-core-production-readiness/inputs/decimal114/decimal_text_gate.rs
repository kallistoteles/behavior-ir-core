pub const MAX_DIGITS: usize = 28;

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

pub fn accepts_decimal_text(text: &str) -> bool {
    accepts_decimal_bytes(text.as_bytes())
}
