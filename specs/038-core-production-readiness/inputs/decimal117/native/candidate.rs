//! Exact decimal numbers with a normalized plain-string encoding (research R9).
//!
//! Decimals are never floats: they are parsed from plain strings (`"50000"`, `"-12.5"`) or JSON
//! integers and printed in normalized form (no exponent, no trailing zeros, `-0` → `0`).

use std::fmt;
use std::str::FromStr;

use rust_decimal::Decimal;

/// Maximum number of significant digits a decimal may carry.
pub const MAX_DIGITS: usize = 28;

#[derive(Debug, Clone, Copy, PartialEq, Eq, thiserror::Error)]
pub enum NumError {
    #[error("numeric overflow")]
    Overflow,
    #[error("division by zero")]
    DivisionByZero,
    #[error("invalid decimal")]
    Invalid,
    /// An exact value outgrew the runtime's representation. Admission proves this cannot happen
    /// for admitted modules (feature 004), so reaching it is an internal consistency error.
    #[error("internal: exact bound exceeded")]
    ExactBound,
    /// A stored exact value is not a 28-digit decimal. Admission proves every implicit store
    /// representable (feature 004, research R3), so reaching it is an internal consistency error.
    #[error("internal: exact value is not representable as a decimal")]
    NotRepresentable,
}

/// An exact decimal value. Equality and ordering are numeric (`50000 == 50000.00`).
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub struct Dec(Decimal);

impl Dec {
    /// Parses plain decimal notation: optional `-`, digits, optional `.` followed by digits.
    pub fn parse_str(s: &str) -> Result<Dec, NumError> {
        let parts = parse_coefficient(s).ok_or(NumError::Invalid)?;
        Ok(Dec(Decimal::from_parts(
            parts.magnitude as u32,
            (parts.magnitude >> 32) as u32,
            (parts.magnitude >> 64) as u32,
            parts.negative,
            parts.scale,
        )))
    }

    /// Accepts a JSON string in plain notation or a JSON integer; rejects fractional numbers.
    pub fn from_json(v: &serde_json::Value) -> Result<Dec, NumError> {
        match v {
            serde_json::Value::String(s) => Dec::parse_str(s),
            serde_json::Value::Number(n) => {
                if let Some(i) = n.as_i64() {
                    Ok(Dec::from_i64(i))
                } else if let Some(u) = n.as_u64() {
                    Ok(Dec(Decimal::from(u)))
                } else {
                    Err(NumError::Invalid)
                }
            }
            _ => Err(NumError::Invalid),
        }
    }

    pub fn from_i64(i: i64) -> Dec {
        Dec(Decimal::from(i))
    }

    pub fn is_zero(&self) -> bool {
        self.0.is_zero()
    }

    /// Normalized plain notation: no exponent, no trailing zeros, `-0` written as `0`.
    pub fn to_normalized_string(&self) -> String {
        if self.0.is_zero() {
            return "0".to_string();
        }
        self.0.normalize().to_string()
    }

    /// The value as `mantissa / 10^scale`.
    pub fn mantissa_scale(&self) -> (i128, u32) {
        (self.0.mantissa(), self.0.scale())
    }

    /// Whether the value lies on the grid `10^-scale` (no non-zero digit beyond `scale`).
    pub fn on_grid(&self, scale: u8) -> bool {
        self.0.normalize().scale() <= u32::from(scale)
    }

    /// Whether `|v| < 10^(28 − scale)`, the range of a fixed-scale type.
    pub fn in_fixed_range(&self, scale: u8) -> bool {
        let digits = 28u32.saturating_sub(u32::from(scale));
        // 10^28 < 2^96, so the limit is always representable.
        self.0.abs() < Decimal::from_i128_with_scale(10i128.pow(digits), 0)
    }

    pub fn checked_add(&self, o: &Dec) -> Result<Dec, NumError> {
        self.0.checked_add(o.0).map(Dec).ok_or(NumError::Overflow)
    }

    pub fn checked_sub(&self, o: &Dec) -> Result<Dec, NumError> {
        self.0.checked_sub(o.0).map(Dec).ok_or(NumError::Overflow)
    }

    pub fn checked_mul(&self, o: &Dec) -> Result<Dec, NumError> {
        self.0.checked_mul(o.0).map(Dec).ok_or(NumError::Overflow)
    }

    /// Division rounded to at most 28 significant digits (the `rust_decimal` rule).
    pub fn checked_div(&self, o: &Dec) -> Result<Dec, NumError> {
        if o.0.is_zero() {
            return Err(NumError::DivisionByZero);
        }
        self.0.checked_div(o.0).map(Dec).ok_or(NumError::Overflow)
    }
}

/// A fixed-scale value in its canonical text form: exactly `scale` fractional digits
/// (`100.50`, `0.00`, `-3.10`; scale 0 without a point).
pub fn fixed_text(d: &Dec, scale: u8) -> String {
    let mut v = d.0;
    v.rescale(u32::from(scale));
    if v.is_zero() {
        v.set_sign_positive(true);
    }
    v.to_string()
}

impl fmt::Display for Dec {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(&self.to_normalized_string())
    }
}

impl FromStr for Dec {
    type Err = NumError;
    fn from_str(s: &str) -> Result<Self, Self::Err> {
        Dec::parse_str(s)
    }
}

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

impl Dec {
    pub(super) fn raw_representation(&self) -> [u8; 16] {
        self.0.serialize()
    }
}
