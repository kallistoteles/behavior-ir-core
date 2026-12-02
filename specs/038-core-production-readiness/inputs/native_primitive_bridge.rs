use behavior_core::semantic::types::{NominalInfo, Prim};

pub fn numeric(value: Prim) -> bool {
    value.is_numeric()
}

pub fn permission(info: &NominalInfo, operation: u8) -> bool {
    info.has(operation)
}
