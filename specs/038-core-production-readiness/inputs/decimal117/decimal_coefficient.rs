const MAGNITUDE_LIMIT: u128 = 10_000_000_000_000_000_000_000_000_000;
const FRACTION_LIMIT: u32 = 28;

#[derive(Clone, Copy)]
struct Scan {
    magnitude: u128,
    scale: u32,
    after_point: bool,
    last_was_digit: bool,
}

impl Scan {
    fn advance(self, byte: u8) -> Option<Self> {
        match byte {
            b'0'..=b'9' => {
                // Initial values are zero. Every successful step stays within
                // the two limits, so the intermediate arithmetic below fits.
                let magnitude = self.magnitude * 10 + (byte - b'0') as u128;
                let scale = self.scale + if self.after_point { 1 } else { 0 };
                if magnitude >= MAGNITUDE_LIMIT || scale > FRACTION_LIMIT {
                    return None;
                }
                Some(Self { magnitude, scale, last_was_digit: true, ..self })
            }
            b'.' if self.last_was_digit && !self.after_point => Some(Self {
                after_point: true,
                last_was_digit: false,
                ..self
            }),
            _ => None,
        }
    }
}

pub struct Parts {
    pub magnitude: u128,
    pub scale: u32,
    pub negative: bool,
}

fn is_minus(byte: u8) -> bool {
    byte == b'-'
}

fn parse_bytes(bytes: &[u8]) -> Option<Parts> {
    let negative = !bytes.is_empty() && is_minus(bytes[0]);
    let mut index = if negative { 1 } else { 0 };
    let mut state = Scan { magnitude: 0, scale: 0, after_point: false, last_was_digit: false };
    while index < bytes.len() {
        let Some(next) = state.advance(bytes[index]) else {
            return None;
        };
        state = next;
        index += 1;
    }
    if state.last_was_digit {
        Some(Parts { magnitude: state.magnitude, scale: state.scale, negative })
    } else {
        None
    }
}

pub fn parse_coefficient(text: &str) -> Option<Parts> {
    parse_bytes(text.as_bytes())
}
