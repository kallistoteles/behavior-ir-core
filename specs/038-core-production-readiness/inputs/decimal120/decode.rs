pub fn decode(text: &str) -> Result<rust_decimal::Decimal, rust_decimal::Error> {
    rust_decimal::Decimal::from_str_exact(text)
}
