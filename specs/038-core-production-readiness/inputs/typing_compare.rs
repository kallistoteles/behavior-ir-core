#![allow(dead_code)]
use sha2::{Digest, Sha256};
use std::sync::Arc;
pub use behavior_core::wire;
#[path = "@ORIGINAL@"] mod original;
#[path = "@CANDIDATE@"] mod candidate;

#[derive(Clone, Debug)]
struct Nom { name: String, primitive: u8, operations: u8, scale: Option<u8>, hash: u8 }
#[derive(Clone, Debug)]
enum Spec {
    Prim(u8), Option(Box<Spec>), Enum(String, Vec<String>, u8), Nominal(Nom),
    Exact(Option<Nom>), Id(String), Entity(String),
}
macro_rules! build {
    ($name:ident, $m:ident) => {
        fn $name(s: &Spec) -> $m::Type {
            fn nominal(n: &Nom) -> Arc<$m::NominalInfo> {
                Arc::new($m::NominalInfo { name: n.name.clone(),
                    underlying: match n.primitive { 0=>$m::Prim::Bool,1=>$m::Prim::Int,2=>$m::Prim::Decimal,_=>$m::Prim::String },
                    ops:n.operations,scale:n.scale,hash:[n.hash;32] })
            }
            match s {
                Spec::Prim(p) => match p { 0=>$m::Type::Bool,1=>$m::Type::Int,2=>$m::Type::Decimal,_=>$m::Type::String },
                Spec::Option(t) => $m::Type::Option(Box::new($name(t))),
                Spec::Enum(n,values,h) => $m::Type::Enum(Arc::new($m::EnumInfo { name:n.clone(),values:values.clone(),hash:[*h;32] })),
                Spec::Nominal(n) => $m::Type::Nominal(nominal(n)),
                Spec::Exact(None) => $m::Type::Exact($m::Unit::Dimensionless),
                Spec::Exact(Some(n)) => $m::Type::Exact($m::Unit::Nominal(nominal(n))),
                Spec::Id(n) => $m::Type::Id(n.clone()),
                Spec::Entity(n) => $m::Type::Entity(n.clone()),
            }
        }
    }
}
build!(old_type, original);
build!(new_type, candidate);
macro_rules! signature {
    ($m:ident, $n:expr) => {
        match $n {
            0=>$m::OpSig::Cmp($m::CmpOp::Eq),1=>$m::OpSig::Cmp($m::CmpOp::Ne),
            2=>$m::OpSig::Cmp($m::CmpOp::Lt),3=>$m::OpSig::Cmp($m::CmpOp::Le),
            4=>$m::OpSig::Cmp($m::CmpOp::Gt),5=>$m::OpSig::Cmp($m::CmpOp::Ge),
            6=>$m::OpSig::Arith($m::ArithOp::Add),7=>$m::OpSig::Arith($m::ArithOp::Sub),
            8=>$m::OpSig::Arith($m::ArithOp::Mul),9=>$m::OpSig::Arith($m::ArithOp::Div),
            10=>$m::OpSig::And,11=>$m::OpSig::Or,12=>$m::OpSig::Not,
            13=>$m::OpSig::In{count:0},14=>$m::OpSig::In{count:1},15=>$m::OpSig::In{count:usize::MAX},
            16=>$m::OpSig::IsNone,17=>$m::OpSig::IsSome,18=>$m::OpSig::ValueOr,
            19=>$m::OpSig::Some,20=>$m::OpSig::ToDecimal,_=>$m::OpSig::Unwrap,
        }
    }
}
fn main() {
    let mut specs = (0..4).map(Spec::Prim).collect::<Vec<_>>();
    for n in ["A", "B", "Å"] { specs.push(Spec::Id(n.into()));specs.push(Spec::Entity(n.into())); }
    for (name,values,h) in [("E",vec!["A","B"],0),("E",vec!["B","A"],0),("F",vec!["A","B"],0),("E",vec!["A","B"],1)] {
        specs.push(Spec::Enum(name.into(),values.into_iter().map(String::from).collect(),h));
    }
    let mut nominals = Vec::new();
    for primitive in 0..4 {
        for operations in 0..16 {
            for scale in [None,Some(0),Some(2),Some(28),Some(29)] {
                nominals.push(Nom{name:"N".into(),primitive,operations,scale,hash:0});
            }
        }
    }
    for (name,operations,hash) in [("Other",15,0),("N",15,1),("N",128,0),("N",18,0),("N",15,0)] {
        nominals.push(Nom{name:name.into(),primitive:2,operations,scale:Some(2),hash});
    }
    for n in &nominals { specs.push(Spec::Nominal(n.clone()));specs.push(Spec::Exact(Some(n.clone()))); }
    specs.push(Spec::Exact(None));
    let base = specs.clone();
    specs.extend(base.iter().cloned().map(|t|Spec::Option(Box::new(t))));
    for t in base.iter().take(20) { specs.push(Spec::Option(Box::new(Spec::Option(Box::new(t.clone()))))); }
    // Equal declarations in distinct allocations exercise structural rather than pointer equality.
    specs.push(specs[14].clone());
    let old = specs.iter().map(old_type).collect::<Vec<_>>();
    let new = specs.iter().map(new_type).collect::<Vec<_>>();
    let mut digest = Sha256::new();
    let mut cases = 0u64;
    let mut compare = |kind:&str, coordinates:[usize;3], a:String, b:String| {
        assert_eq!(a,b,"CORRESPONDENCE_MISMATCH {kind} {coordinates:?}");
        digest.update(kind.as_bytes());for v in coordinates {digest.update((v as u64).to_le_bytes());}
        digest.update((a.len() as u64).to_le_bytes());digest.update(a.as_bytes());cases+=1;
    };
    for i in 0..specs.len() {
        compare("well_formed",[i,0,0],format!("{:?}",original::check_type(&old[i])),format!("{:?}",candidate::check_type(&new[i])));
        for op in 0..22 {
            let a=original::type_of_op(&signature!(original,op),std::slice::from_ref(&old[i]));
            let b=candidate::type_of_op(&signature!(candidate,op),std::slice::from_ref(&new[i]));
            compare("unary",[i,op,0],format!("{a:?}"),format!("{b:?}"));
        }
        for j in 0..specs.len() {
            compare("coerce",[i,j,0],format!("{:?}",original::coerce(&old[i],&old[j])),format!("{:?}",candidate::coerce(&new[i],&new[j])));
            for op in (0..12).chain(std::iter::once(18)) {
                let a=original::type_of_op(&signature!(original,op),&[old[i].clone(),old[j].clone()]);
                let b=candidate::type_of_op(&signature!(candidate,op),&[new[i].clone(),new[j].clone()]);
                compare("binary",[i,j,op],format!("{a:?}"),format!("{b:?}"));
            }
        }
        for (j,n) in nominals.iter().enumerate() {
            let original::Type::Nominal(a)=old_type(&Spec::Nominal(n.clone())) else{unreachable!()};
            let candidate::Type::Nominal(b)=new_type(&Spec::Nominal(n.clone())) else{unreachable!()};
            compare("wrap",[i,j,0],format!("{:?}",original::type_of_op(&original::OpSig::Wrap(a),std::slice::from_ref(&old[i]))),format!("{:?}",candidate::type_of_op(&candidate::OpSig::Wrap(b),std::slice::from_ref(&new[i]))));
        }
    }
    for op in 0..22 {
        for length in [0,3,4] {
            for index in 0..20 {
                let a=vec![old[index].clone();length];let b=vec![new[index].clone();length];
                compare("arity",[op,length,index],format!("{:?}",original::type_of_op(&signature!(original,op),&a)),format!("{:?}",candidate::type_of_op(&signature!(candidate,op),&b)));
            }
        }
    }
    let digest = format!("{:x}",digest.finalize());
    println!("{}",serde_json::json!({"format":"core038.typing-candidate-comparison.v1","types":specs.len(),"nominal_descriptors":nominals.len(),"cases":cases,"sha256":digest,"outcome":"exact_finite_conformance","native_correspondence":"unestablished","limits":"Finite public typing API comparisons, complete derived Debug type/metadata/conversion/error outcomes; no universal theorem or Core execution claim"}));
}
