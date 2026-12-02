use behavior_core::semantic::types::{NominalInfo, Prim};

fn expected(available: u8, requested: u8) -> bool {
    for position in 0..8 {
        let place = 2_u16.pow(position);
        if (u16::from(available) / place) % 2 == 1
            && (u16::from(requested) / place) % 2 == 1
        {
            return true;
        }
    }
    false
}

fn matrix(mut info: NominalInfo) -> String {
    let mut encoded = String::with_capacity(16_384);
    let mut nibble = 0_u8;
    for available in 0_u8..=u8::MAX {
        info.ops = available;
        for requested in 0_u8..=u8::MAX {
            let actual = info.has(requested);
            let wanted = expected(available, requested);
            assert_eq!(actual, wanted, "available={available} requested={requested}");
            if actual {
                nibble += 2_u8.pow(u32::from(requested % 4));
            }
            if requested % 4 == 3 {
                encoded.push(char::from_digit(u32::from(nibble), 16).unwrap());
                nibble = 0;
            }
        }
    }
    encoded
}

fn main() {
    let numeric = [Prim::Bool, Prim::Int, Prim::Decimal, Prim::String].map(Prim::is_numeric);
    assert_eq!(numeric, [false, true, true, false]);
    let base = matrix(NominalInfo {
        name: String::new(), underlying: Prim::Bool, ops: 0, scale: None, hash: [0; 32],
    });
    let alternate = matrix(NominalInfo {
        name: "alternate metadata".into(), underlying: Prim::Decimal, ops: 255,
        scale: Some(255), hash: [255; 32],
    });
    assert_eq!(base, alternate);
    println!(r#"{{"format":"core038.native-primitive-matrix.v1","numeric":{:?},"pairs_per_descriptor":65536,"descriptor_samples":2,"base_hex":"{}","alternate_hex":"{}"}}"#, numeric, base, alternate);
}
