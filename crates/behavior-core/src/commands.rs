//! Typed products and finite multisets for deterministic external-work requests.
use crate::semantic::{
    expr::Expr,
    types::{Hash, Type},
};
use crate::wire::Loc;

#[derive(Debug, Clone)]
pub struct CommandField {
    pub(crate) name: String,
    pub(crate) ty: Type,
    pub(crate) loc: Loc,
}
impl CommandField {
    pub fn name(&self) -> &str {
        &self.name
    }
    pub fn ty(&self) -> &Type {
        &self.ty
    }
    pub fn loc(&self) -> &Loc {
        &self.loc
    }
}
#[derive(Debug, Clone)]
pub struct CommandDeclaration {
    pub(crate) name: String,
    pub(crate) fields: Vec<CommandField>,
    pub(crate) hash: Hash,
    pub(crate) loc: Loc,
}
impl CommandDeclaration {
    pub fn name(&self) -> &str {
        &self.name
    }
    pub fn fields(&self) -> &[CommandField] {
        &self.fields
    }
    pub fn hash(&self) -> &Hash {
        &self.hash
    }
    pub fn declaration_hash(&self) -> &Hash {
        &self.hash
    }
    pub fn canonical_descriptor(&self) -> serde_json::Value {
        serde_json::json!({"name": self.name, "fields": self.fields.iter().map(|f| serde_json::json!({"name": f.name, "type": descriptor_type(&f.ty)})).collect::<Vec<_>>(), "declaration_hash": crate::semantic::types::hash_display(&self.hash)})
    }
    pub fn loc(&self) -> &Loc {
        &self.loc
    }
}

/// A candidate request. It has no committed occurrence identity and cannot be
/// constructed from unvalidated caller data.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct CommandIntent {
    declaration: Hash,
    payload: std::collections::BTreeMap<String, crate::semantic::value::Value>,
    hash: Hash,
    bytes: Vec<u8>,
    json: serde_json::Value,
}
impl CommandIntent {
    pub fn declaration_hash(&self) -> &Hash {
        &self.declaration
    }
    pub fn payload(&self) -> &std::collections::BTreeMap<String, crate::semantic::value::Value> {
        &self.payload
    }
    pub fn intent_hash(&self) -> &Hash {
        &self.hash
    }
    pub fn as_json(&self) -> &serde_json::Value {
        &self.json
    }
    pub(crate) fn new(
        declaration: &CommandDeclaration,
        payload: std::collections::BTreeMap<String, crate::semantic::value::Value>,
    ) -> Result<Self, CommandError> {
        if !intent_payload_fields_match(&declaration.fields, &payload) {
            return Err(intent_payload_fields_error());
        }
        let (fields, encoded) = encode_intent_payload(&declaration.fields, &payload)?;
        let (hash, bytes) = crate::admit::hash::command_intent(&declaration.hash, &fields)?;
        let json = intent_record(&declaration.hash, encoded, &hash);
        Ok(Self {
            declaration: declaration.hash,
            payload,
            hash,
            bytes,
            json,
        })
    }
}

fn intent_payload_fields_match(
    fields: &[CommandField],
    payload: &std::collections::BTreeMap<String, crate::semantic::value::Value>,
) -> bool {
    let mut names = std::collections::BTreeSet::new();
    let mut fields = fields.iter();
    loop {
        let Some(field) = fields.next() else {
            break names.len() == payload.len();
        };
        if !payload.contains_key(&field.name) {
            break false;
        }
        names.insert(&field.name);
    }
}

fn intent_payload_fields_error() -> CommandError {
    CommandError {
        code: "COMMAND_PAYLOAD_FIELDS",
        message: "payload keys do not match declaration".into(),
    }
}

type IntentValue = crate::semantic::value::Value;
type IntentPayload = std::collections::BTreeMap<String, IntentValue>;
type IntentFields = Vec<(String, Type, IntentValue)>;
type IntentJsonFields = serde_json::Map<String, serde_json::Value>;

fn encode_intent_payload(
    declaration: &[CommandField],
    payload: &IntentPayload,
) -> Result<(IntentFields, IntentJsonFields), CommandError> {
    let mut encoded = serde_json::Map::new();
    let mut fields = Vec::new();
    let mut declared = declaration.iter();
    loop {
        let Some(field) = declared.next() else {
            break Ok((fields, encoded));
        };
        let Some(value) = payload.get(&field.name) else {
            break Err(intent_payload_fields_error());
        };
        let json = match encode_intent_field(field, value) {
            Ok(json) => json,
            Err(error) => break Err(error),
        };
        fields.push((field.name.clone(), field.ty.clone(), value.clone()));
        encoded.insert(field.name.clone(), json);
    }
}

fn encode_intent_field(
    field: &CommandField,
    value: &IntentValue,
) -> Result<serde_json::Value, CommandError> {
    let json = crate::semantic::value::encode(&field.ty, value);
    match crate::semantic::value::decode_scalar(&field.ty, &json) {
        Ok(decoded) if decoded == *value => Ok(json),
        _ => Err(intent_invalid_value(&field.name)),
    }
}

fn intent_invalid_value(name: &str) -> CommandError {
    CommandError {
        code: "INVALID_COMMAND_VALUE",
        message: format!("payload `{name}` does not preserve its declared type"),
    }
}

fn intent_record(
    declaration: &Hash,
    payload: IntentJsonFields,
    intent: &Hash,
) -> serde_json::Value {
    use serde_json::Value;
    let mut record = serde_json::Map::new();
    record.insert(
        "declaration".into(),
        Value::String(crate::semantic::types::hash_display(declaration)),
    );
    record.insert("payload".into(), Value::Object(payload));
    record.insert(
        "intent_hash".into(),
        Value::String(crate::semantic::types::hash_display(intent)),
    );
    Value::Object(record)
}

/// Canonical representation of an unordered finite multiset. The slice order is
/// an encoding order; equal requests remain distinct entries.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct CommandIntentBag(Vec<CommandIntent>);
impl CommandIntentBag {
    pub fn intents(&self) -> &[CommandIntent] {
        &self.0
    }
    pub fn len(&self) -> usize {
        self.0.len()
    }
    pub fn is_empty(&self) -> bool {
        self.0.is_empty()
    }
    pub(crate) fn new(mut intents: Vec<CommandIntent>) -> Result<Self, CommandError> {
        check_command_key_count(intents.len())?;
        sort_intents_by_hash(&mut intents);
        check_intent_collisions(&intents)?;
        Ok(Self(intents))
    }
}

fn sort_intents_by_hash(intents: &mut [CommandIntent]) {
    // Stable ordering retains the original order of equal occurrences. The
    // subsequent collision check requires all content in each hash group to agree.
    intents.sort_by_key(|intent| intent.hash);
}

fn check_intent_collisions(intents: &[CommandIntent]) -> Result<(), CommandError> {
    let mut ordered = intents.iter();
    let Some(mut previous) = ordered.next() else {
        return Ok(());
    };
    loop {
        let Some(next) = ordered.next() else {
            break Ok(());
        };
        if previous.hash == next.hash && previous.bytes != next.bytes {
            break Err(hash_content_conflict());
        }
        previous = next;
    }
}
#[derive(Debug, Clone)]
pub struct CommandEmission {
    pub(crate) declaration: std::sync::Arc<CommandDeclaration>,
    pub(crate) guard: Expr,
    pub(crate) payload: Vec<(String, Expr)>,
    pub(crate) hash: Hash,
    pub(crate) bytes: Vec<u8>,
    pub(crate) loc: Loc,
}
impl CommandEmission {
    pub fn declaration(&self) -> &CommandDeclaration {
        &self.declaration
    }
    pub fn guard(&self) -> &Expr {
        &self.guard
    }
    pub fn payload(&self) -> &[(String, Expr)] {
        &self.payload
    }
    pub fn hash(&self) -> &Hash {
        &self.hash
    }
    pub fn loc(&self) -> &Loc {
        &self.loc
    }
}
#[derive(Debug, Clone, PartialEq, Eq, thiserror::Error)]
#[error("{code}: {message}")]
pub struct CommandError {
    pub code: &'static str,
    pub message: String,
}
pub(crate) fn encoding_limit() -> CommandError {
    CommandError {
        code: "ENCODING_LIMIT",
        message: "length or count exceeds u32 encoding".into(),
    }
}
pub(crate) fn checked_count(count: u64) -> Result<[u8; 4], CommandError> {
    Ok(u32::try_from(count)
        .map_err(|_| encoding_limit())?
        .to_be_bytes())
}
fn check_command_key_count(count: usize) -> Result<(), CommandError> {
    checked_count(u64::try_from(count).map_err(|_| encoding_limit())?)?;
    Ok(())
}

fn hash_content_conflict() -> CommandError {
    CommandError {
        code: "HASH_CONTENT_CONFLICT",
        message: "equal command hashes have unequal semantic content".into(),
    }
}
pub(crate) type ContentKey = (Hash, Vec<u8>);
pub(crate) fn canonical_keys(
    mut entries: Vec<([u8; 32], Vec<u8>)>,
) -> Result<Vec<ContentKey>, CommandError> {
    check_command_key_count(entries.len())?;
    entries.sort();
    for pair in entries.windows(2) {
        if pair[0].0 == pair[1].0 && pair[0].1 != pair[1].1 {
            return Err(hash_content_conflict());
        }
    }
    Ok(entries)
}
pub(crate) fn supported_scalar(t: &Type) -> bool {
    match t {
        Type::Option(inner) => !matches!(**inner, Type::Option(_)) && supported_scalar(inner),
        Type::Entity(_) | Type::Exact(_) => false,
        _ => true,
    }
}
pub(crate) fn canonical_emissions(
    mut emissions: Vec<CommandEmission>,
) -> Result<Vec<CommandEmission>, CommandError> {
    let mut keys = Vec::with_capacity(emissions.len());
    for emission in &emissions {
        keys.push((emission.hash, emission.bytes.clone()));
    }
    canonical_keys(keys)?;
    emissions.sort_by(|a, b| (a.hash, &a.bytes).cmp(&(b.hash, &b.bytes)));
    Ok(emissions)
}
#[cfg(test)]
mod tests {
    #![allow(clippy::unwrap_used, clippy::expect_used)]
    use super::{canonical_keys, checked_count};
    #[test]
    fn checked_encoding_accepts_exact_u32_endpoints() {
        assert_eq!(checked_count(0).unwrap(), [0, 0, 0, 0]);
        assert_eq!(
            checked_count(u64::from(u32::MAX)).unwrap(),
            [255, 255, 255, 255]
        );
    }
    #[test]
    fn checked_encoding_refuses_large_count_without_allocation_or_saturation() {
        for count in [u64::from(u32::MAX) + 1, u64::MAX] {
            assert_eq!(checked_count(count).unwrap_err().code, "ENCODING_LIMIT");
        }
    }
    #[test]
    fn canonical_bag_preserves_duplicate_keys_and_is_permutation_invariant() {
        let a = ([1; 32], vec![11]);
        let b = ([2; 32], vec![22]);
        assert_eq!(
            canonical_keys(vec![b.clone(), a.clone(), a.clone()]).unwrap(),
            vec![a.clone(), a, b]
        );
    }
    #[test]
    fn a_collision_between_different_semantic_bytes_is_refused_not_deduplicated() {
        assert_eq!(
            canonical_keys(vec![([1; 32], vec![11]), ([1; 32], vec![22])])
                .unwrap_err()
                .code,
            "HASH_CONTENT_CONFLICT"
        );
    }
}

fn descriptor_type(t: &Type) -> serde_json::Value {
    match t {
        Type::Enum(e) => {
            serde_json::json!({"t":"enum","hash":crate::semantic::types::hash_display(&e.hash)})
        }
        Type::Nominal(n) => {
            serde_json::json!({"t":"nominal","hash":crate::semantic::types::hash_display(&n.hash)})
        }
        Type::Option(t) => serde_json::json!({"t":"option","of":descriptor_type(t)}),
        _ => t.to_wire_json(),
    }
}

pub(crate) fn archive(
    module: &crate::semantic::module::Module,
    bag: &CommandIntentBag,
) -> Result<serde_json::Value, CommandError> {
    let mut declarations = std::collections::BTreeMap::new();
    let mut types = std::collections::BTreeMap::new();
    fn add_type(
        t: &Type,
        out: &mut std::collections::BTreeMap<Hash, serde_json::Value>,
    ) -> Result<(), CommandError> {
        let (hash, value) = match t {
            Type::Enum(e) => (
                e.hash,
                serde_json::json!({"kind":"enum","name":e.name,"values":e.values,"hash":crate::semantic::types::hash_display(&e.hash)}),
            ),
            Type::Nominal(n) => (
                n.hash,
                serde_json::json!({"kind":"nominal","name":n.name,"underlying":n.underlying.to_type().to_wire_json(),"ops":n.ops,"scale":n.scale,"hash":crate::semantic::types::hash_display(&n.hash)}),
            ),
            Type::Option(t) => return add_type(t, out),
            _ => return Ok(()),
        };
        if out.get(&hash).is_some_and(|old| old != &value) {
            return Err(CommandError {
                code: "HASH_CONTENT_CONFLICT",
                message: "unequal archived types share a hash".into(),
            });
        }
        out.insert(hash, value);
        Ok(())
    }
    for intent in bag.intents() {
        let declaration = module
            .commands()
            .values()
            .find(|d| d.hash == intent.declaration)
            .ok_or_else(|| CommandError {
                code: "INVALID_COMMAND_VALUE",
                message: "intent has no admitted declaration".into(),
            })?;
        let descriptor = declaration.canonical_descriptor();
        if declarations
            .get(&declaration.hash)
            .is_some_and(|old| old != &descriptor)
        {
            return Err(CommandError {
                code: "HASH_CONTENT_CONFLICT",
                message: "unequal declarations share a hash".into(),
            });
        }
        declarations.insert(declaration.hash, descriptor);
        for field in &declaration.fields {
            add_type(&field.ty, &mut types)?;
        }
    }
    Ok(
        serde_json::json!({"declarations":declarations.into_values().collect::<Vec<_>>(),"types":types.into_values().collect::<Vec<_>>(),"intents":bag.intents().iter().map(CommandIntent::as_json).collect::<Vec<_>>()}),
    )
}

fn identity_error() -> CommandError {
    CommandError {
        code: "INVALID_COMMAND_ARCHIVE",
        message: "expected a canonical sha256 identity".into(),
    }
}

fn lowercase_hex_digit(byte: u8) -> Option<u8> {
    match byte {
        b'0'..=b'9' => Some(byte - b'0'),
        b'a'..=b'f' => Some(byte - b'a' + 10),
        _ => None,
    }
}

pub(crate) fn parse_hash(text: &str) -> Result<Hash, CommandError> {
    let bytes = text.as_bytes();
    if bytes.len() != 71 || !bytes.starts_with(b"sha256:") {
        return Err(identity_error());
    }
    let mut hash = [0; 32];
    let mut index = 0;
    loop {
        if index >= 32 {
            break Ok(hash);
        }
        let source = 7 + 2 * index;
        let Some(high) = lowercase_hex_digit(bytes[source]) else {
            break Err(identity_error());
        };
        let Some(low) = lowercase_hex_digit(bytes[source + 1]) else {
            break Err(identity_error());
        };
        hash[index] = high * 16 + low;
        index += 1;
    }
}
#[derive(serde::Deserialize)]
#[serde(deny_unknown_fields)]
struct ArchiveBody {
    declarations: Vec<ArchivedDeclaration>,
    types: Vec<serde_json::Value>,
    intents: Vec<ArchivedIntent>,
}
#[derive(serde::Deserialize)]
#[serde(deny_unknown_fields)]
struct ArchivedDeclaration {
    name: String,
    fields: Vec<ArchivedField>,
    declaration_hash: String,
}
#[derive(serde::Deserialize)]
#[serde(deny_unknown_fields)]
struct ArchivedField {
    name: String,
    #[serde(rename = "type")]
    ty: Descriptor,
}
#[derive(serde::Deserialize)]
#[serde(deny_unknown_fields)]
struct ArchivedIntent {
    declaration: String,
    payload: std::collections::BTreeMap<String, serde_json::Value>,
    intent_hash: String,
}
#[derive(serde::Deserialize)]
#[serde(tag = "t", deny_unknown_fields)]
enum Descriptor {
    #[serde(rename = "bool")]
    Bool,
    #[serde(rename = "int")]
    Int,
    #[serde(rename = "decimal")]
    Decimal,
    #[serde(rename = "string")]
    String,
    #[serde(rename = "enum")]
    Enum { hash: String },
    #[serde(rename = "nominal")]
    Nominal { hash: String },
    #[serde(rename = "id")]
    Id { entity: String },
    #[serde(rename = "option")]
    Option { of: Box<Descriptor> },
}
#[derive(serde::Deserialize)]
#[serde(deny_unknown_fields)]
struct ArchivedEnum {
    kind: String,
    name: String,
    values: Vec<String>,
    hash: String,
}
#[derive(serde::Deserialize)]
#[serde(deny_unknown_fields)]
struct ArchivedNominal {
    kind: String,
    name: String,
    underlying: serde_json::Value,
    ops: u8,
    scale: Option<u8>,
    hash: String,
}
fn archive_error(message: impl Into<String>) -> CommandError {
    CommandError {
        code: "INVALID_COMMAND_ARCHIVE",
        message: message.into(),
    }
}
fn closed<T: serde::de::DeserializeOwned>(json: &serde_json::Value) -> Result<T, CommandError> {
    serde_json::from_value(json.clone()).map_err(|e| archive_error(e.to_string()))
}
fn checked_name(name: &str) -> Result<(), CommandError> {
    if crate::wire::is_identifier(name) {
        Ok(())
    } else {
        Err(archive_error("invalid product name"))
    }
}
impl Descriptor {
    fn resolve(
        &self,
        types: &std::collections::BTreeMap<Hash, Type>,
    ) -> Result<Type, CommandError> {
        let ty = match self {
            Self::Bool => Type::Bool,
            Self::Int => Type::Int,
            Self::Decimal => Type::Decimal,
            Self::String => Type::String,
            Self::Enum { hash } => match types.get(&parse_hash(hash)?) {
                Some(t @ Type::Enum(_)) => t.clone(),
                _ => return Err(archive_error("missing enum descriptor")),
            },
            Self::Nominal { hash } => match types.get(&parse_hash(hash)?) {
                Some(t @ Type::Nominal(_)) => t.clone(),
                _ => return Err(archive_error("missing nominal descriptor")),
            },
            Self::Id { entity } => {
                checked_name(entity)?;
                Type::Id(entity.clone())
            }
            Self::Option { of } => Type::Option(Box::new(of.resolve(types)?)),
        };
        if !supported_scalar(&ty) {
            return Err(archive_error("unsupported stored scalar descriptor"));
        }
        Ok(ty)
    }
}
/// Validate a historical command product without resolving any current module.
pub(crate) fn decode_archive(raw: &serde_json::Value) -> Result<CommandIntentBag, CommandError> {
    check_archive_lengths(raw)?;
    let body = decode_archive_body(raw)?;
    let catalog = decode_archive_types(&body.types)?;
    let declarations = decode_archive_declarations(body.declarations, &catalog)?;
    let bag = decode_archive_intents(body.intents, &declarations)?;
    check_archive_canonical_order(raw, &bag)?;
    Ok(bag)
}

fn check_archive_lengths(raw: &serde_json::Value) -> Result<(), CommandError> {
    crate::wire::checked_wire_lengths(raw, "commands")
        .map_err(|error| archive_error(archive_wire_error_message(&error)))
}

fn archive_wire_error_message(error: &crate::wire::DecodeError) -> String {
    format!("{error:?}")
}

fn read_archive_shape(raw: serde_json::Value) -> Result<ArchiveBody, String> {
    serde_json::from_value(raw).map_err(|error| error.to_string())
}

fn decode_archive_body(raw: &serde_json::Value) -> Result<ArchiveBody, CommandError> {
    match read_archive_shape(raw.clone()) {
        Ok(body) => Ok(body),
        Err(message) => Err(archive_error(message)),
    }
}

struct ArchiveTypes {
    types: std::collections::BTreeMap<Hash, Type>,
    names: std::collections::BTreeSet<String>,
}

fn decode_archive_types(values: &[serde_json::Value]) -> Result<ArchiveTypes, CommandError> {
    let mut types = std::collections::BTreeMap::new();
    let mut names = std::collections::BTreeSet::new();
    let mut last = None;
    let mut index = 0;
    loop {
        if index >= values.len() {
            break Ok(ArchiveTypes { types, names });
        }
        let ty = match decode_archived_type(&values[index], &mut names) {
            Ok(ty) => ty,
            Err(error) => break Err(error),
        };
        let hash = match archived_type_hash(&ty) {
            Ok(hash) => hash,
            Err(error) => break Err(error),
        };
        if let Some(old) = last
            && archive_hash_out_of_order(old, hash)
        {
            break Err(archive_error("type archive is not canonical and unique"));
        }
        last = Some(hash);
        types.insert(hash, ty);
        index += 1;
    }
}

fn archived_type_hash(ty: &Type) -> Result<Hash, CommandError> {
    match ty {
        Type::Enum(info) => Ok(info.hash),
        Type::Nominal(info) => Ok(info.hash),
        _ => Err(archive_error("invalid archived type")),
    }
}

fn archive_hash_out_of_order(previous: Hash, current: Hash) -> bool {
    previous >= current
}

fn decode_archived_type(
    value: &serde_json::Value,
    names: &mut std::collections::BTreeSet<String>,
) -> Result<Type, CommandError> {
    match value["kind"].as_str() {
        Some("enum") => decode_archived_enum(value, names),
        Some("nominal") => decode_archived_nominal(value, names),
        _ => Err(archive_error("unsupported archived type")),
    }
}

fn decode_archived_enum(
    value: &serde_json::Value,
    names: &mut std::collections::BTreeSet<String>,
) -> Result<Type, CommandError> {
    let a = read_archived_enum(value)?;
    checked_name(&a.name)?;
    if a.kind != "enum" || a.values.is_empty() || !archive_enum_values_unique(&a.values) {
        return Err(archive_error("invalid enum domain"));
    }
    let hash = crate::admit::hash::enum_decl(&a.name, &a.values);
    if parse_hash(&a.hash)? != hash || !names.insert(a.name.clone()) {
        return Err(archive_error("enum identity/name mismatch"));
    }
    Ok(Type::Enum(std::sync::Arc::new(
        crate::semantic::types::EnumInfo {
            name: a.name,
            values: a.values,
            hash,
        },
    )))
}

fn read_archived_enum(value: &serde_json::Value) -> Result<ArchivedEnum, CommandError> {
    closed(value)
}

fn read_archived_nominal(value: &serde_json::Value) -> Result<ArchivedNominal, CommandError> {
    closed(value)
}

fn archive_enum_values_unique(values: &[String]) -> bool {
    values
        .iter()
        .collect::<std::collections::BTreeSet<_>>()
        .len()
        == values.len()
}

fn decode_archived_nominal(
    value: &serde_json::Value,
    names: &mut std::collections::BTreeSet<String>,
) -> Result<Type, CommandError> {
    let a = read_archived_nominal(value)?;
    checked_name(&a.name)?;
    let underlying = decode_archive_primitive(&a.underlying)?;
    if a.kind != "nominal"
        || value.get("scale").is_none()
        || a.ops > 15
        || (a.ops != 0 && !underlying.is_numeric())
        || !archive_scale_allowed(a.scale, underlying)
    {
        return Err(archive_error("invalid nominal operations/scale"));
    }
    let hash = archived_nominal_identity(&a.name, underlying, a.ops, a.scale);
    if parse_hash(&a.hash)? != hash || !names.insert(a.name.clone()) {
        return Err(archive_error("nominal identity/name mismatch"));
    }
    Ok(Type::Nominal(std::sync::Arc::new(
        crate::semantic::types::NominalInfo {
            name: a.name,
            underlying,
            ops: a.ops,
            scale: a.scale,
            hash,
        },
    )))
}

fn archive_scale_allowed(scale: Option<u8>, underlying: crate::semantic::types::Prim) -> bool {
    match scale {
        None => true,
        Some(scale) => scale <= 28 && matches!(underlying, crate::semantic::types::Prim::Decimal),
    }
}

fn archived_nominal_identity(
    name: &str,
    underlying: crate::semantic::types::Prim,
    ops: u8,
    scale: Option<u8>,
) -> Hash {
    match scale {
        Some(scale) => crate::admit::hash::nominal_fixed_decl(name, underlying, ops, scale),
        None => crate::admit::hash::nominal_decl(name, underlying, ops),
    }
}

fn decode_archive_primitive(
    raw: &serde_json::Value,
) -> Result<crate::semantic::types::Prim, CommandError> {
    let primitive = match crate::wire::decode_type(raw, "underlying")
        .map_err(|e| archive_error(format!("{e:?}")))?
    {
        crate::wire::WType::Bool => crate::semantic::types::Prim::Bool,
        crate::wire::WType::Int => crate::semantic::types::Prim::Int,
        crate::wire::WType::Decimal => crate::semantic::types::Prim::Decimal,
        crate::wire::WType::String => crate::semantic::types::Prim::String,
        _ => return Err(archive_error("nominal underlying type must be primitive")),
    };
    Ok(primitive)
}

type ArchiveDeclarations = std::collections::BTreeMap<Hash, CommandDeclaration>;

fn decode_archive_declarations(
    items: Vec<ArchivedDeclaration>,
    catalog: &ArchiveTypes,
) -> Result<ArchiveDeclarations, CommandError> {
    let loc = Loc {
        file: String::new(),
        line: 1,
    };
    let mut declarations = std::collections::BTreeMap::new();
    let mut used_types = std::collections::BTreeSet::new();
    let mut command_names = std::collections::BTreeSet::new();
    let mut last = None;
    let mut items = items.into_iter();
    loop {
        let Some(item) = items.next() else {
            if !archive_keys_match_use(&catalog.types, &used_types) {
                break Err(archive_error("extra or missing scalar types"));
            }
            break Ok(declarations);
        };
        let declaration = match decode_archived_declaration(
            item,
            catalog,
            &loc,
            &mut command_names,
            &mut used_types,
            last,
        ) {
            Ok(declaration) => declaration,
            Err(error) => break Err(error),
        };
        let hash = declaration.hash;
        last = Some(hash);
        declarations.insert(hash, declaration);
    }
}

fn decode_archived_declaration(
    item: ArchivedDeclaration,
    catalog: &ArchiveTypes,
    loc: &Loc,
    command_names: &mut std::collections::BTreeSet<String>,
    used_types: &mut std::collections::BTreeSet<Hash>,
    last: Option<Hash>,
) -> Result<CommandDeclaration, CommandError> {
    checked_name(&item.name)?;
    if !command_names.insert(item.name.clone()) || catalog.names.contains(&item.name) {
        return Err(archive_error("duplicate archived command name"));
    }
    let fields = decode_archived_fields(item.fields, &catalog.types, loc, used_types)?;
    let hash = crate::admit::hash::command_declaration(&item.name, &fields)?;
    if parse_hash(&item.declaration_hash)? != hash
        || (matches!(last, Some(previous) if archive_hash_out_of_order(previous, hash)))
    {
        return Err(archive_error("declaration hash/order mismatch"));
    }
    Ok(CommandDeclaration {
        name: item.name,
        fields,
        hash,
        loc: loc.clone(),
    })
}

fn archive_keys_match_use<T>(
    entries: &std::collections::BTreeMap<Hash, T>,
    used: &std::collections::BTreeSet<Hash>,
) -> bool {
    if entries.len() != used.len() {
        return false;
    }
    let mut keys = entries.keys();
    loop {
        let Some(key) = keys.next() else {
            break true;
        };
        if !used.contains(key) {
            break false;
        }
    }
}

fn decode_archived_fields(
    items: Vec<ArchivedField>,
    types: &std::collections::BTreeMap<Hash, Type>,
    loc: &Loc,
    used_types: &mut std::collections::BTreeSet<Hash>,
) -> Result<Vec<CommandField>, CommandError> {
    let mut fields = Vec::new();
    let mut previous = None;
    let mut items = items.into_iter();
    loop {
        let Some(field) = items.next() else {
            break Ok(fields);
        };
        let field = match decode_archived_field(field, types, loc, &previous, used_types) {
            Ok(field) => field,
            Err(error) => break Err(error),
        };
        previous = Some(field.name.clone());
        fields.push(field);
    }
}

fn decode_archived_field(
    field: ArchivedField,
    types: &std::collections::BTreeMap<Hash, Type>,
    loc: &Loc,
    previous: &Option<String>,
    used_types: &mut std::collections::BTreeSet<Hash>,
) -> Result<CommandField, CommandError> {
    checked_name(&field.name)?;
    if let Some(old) = previous
        && old >= &field.name
    {
        return Err(archive_error("product fields are not canonical and unique"));
    }
    let ty = field.ty.resolve(types)?;
    if let Some(hash) = archived_scalar_hash(&ty) {
        used_types.insert(hash);
    }
    Ok(CommandField {
        name: field.name,
        ty,
        loc: loc.clone(),
    })
}

fn archived_scalar_hash(ty: &Type) -> Option<Hash> {
    let scalar = match ty {
        Type::Option(inner) => inner.as_ref(),
        other => other,
    };
    match scalar {
        Type::Enum(info) => Some(info.hash),
        Type::Nominal(info) => Some(info.hash),
        _ => None,
    }
}

fn decode_archive_intents(
    items: Vec<ArchivedIntent>,
    declarations: &ArchiveDeclarations,
) -> Result<CommandIntentBag, CommandError> {
    let mut intents = Vec::new();
    let mut used_declarations = std::collections::BTreeSet::new();
    let mut items = items.into_iter();
    loop {
        let Some(item) = items.next() else {
            if !archive_keys_match_use(declarations, &used_declarations) {
                break Err(archive_error("extra or missing command declarations"));
            }
            break CommandIntentBag::new(intents);
        };
        let (declaration, intent) = match decode_archived_intent(item, declarations) {
            Ok(entry) => entry,
            Err(error) => break Err(error),
        };
        used_declarations.insert(declaration);
        intents.push(intent);
    }
}

fn decode_archived_intent(
    item: ArchivedIntent,
    declarations: &ArchiveDeclarations,
) -> Result<(Hash, CommandIntent), CommandError> {
    let declaration = parse_hash(&item.declaration)?;
    let Some(product) = declarations.get(&declaration) else {
        return Err(archive_error("missing declaration"));
    };
    let payload = decode_archived_payload(item.payload, &product.fields)?;
    let intent = CommandIntent::new(product, payload)?;
    if parse_hash(&item.intent_hash)? != intent.hash {
        return Err(archive_error("intent hash differs from its typed content"));
    }
    Ok((declaration, intent))
}

fn decode_archived_payload(
    values: std::collections::BTreeMap<String, serde_json::Value>,
    fields: &[CommandField],
) -> Result<std::collections::BTreeMap<String, crate::semantic::value::Value>, CommandError> {
    let mut payload = std::collections::BTreeMap::new();
    let mut values = values.into_iter();
    loop {
        let Some((name, value)) = values.next() else {
            break Ok(payload);
        };
        let decoded = match decode_archived_payload_field(fields, &name, &value) {
            Ok(decoded) => decoded,
            Err(error) => break Err(error),
        };
        payload.insert(name, decoded);
    }
}

fn find_archived_payload_field<'a>(
    fields: &'a [CommandField],
    name: &str,
) -> Option<&'a CommandField> {
    let mut fields = fields.iter();
    loop {
        let Some(field) = fields.next() else {
            break None;
        };
        if field.name == name {
            break Some(field);
        }
    }
}

fn decode_archived_payload_field(
    fields: &[CommandField],
    name: &str,
    value: &serde_json::Value,
) -> Result<crate::semantic::value::Value, CommandError> {
    let Some(field) = find_archived_payload_field(fields, name) else {
        return Err(archive_error("unknown payload field"));
    };
    let decoded = match crate::semantic::value::decode_scalar(&field.ty, value) {
        Ok(decoded) => decoded,
        Err(error) => return Err(archive_error(error)),
    };
    if !archive_payload_in_grid(&field.ty, &decoded) {
        return Err(archive_error("payload is outside its fixed grid/range"));
    }
    if crate::semantic::value::encode(&field.ty, &decoded) != *value {
        return Err(archive_error(
            "payload scalar representation is not canonical",
        ));
    }
    Ok(decoded)
}

fn archive_payload_in_grid(ty: &Type, value: &crate::semantic::value::Value) -> bool {
    let crate::semantic::value::Value::Dec(decimal) = value else {
        return true;
    };
    let ty = match ty {
        Type::Option(inner) => inner.as_ref(),
        other => other,
    };
    let Some(nominal) = crate::semantic::types::fixed_scale(ty) else {
        return true;
    };
    let Some(scale) = nominal.scale else {
        return true;
    };
    decimal.on_grid(scale) && decimal.in_fixed_range(scale)
}

fn check_archive_canonical_order(
    raw: &serde_json::Value,
    bag: &CommandIntentBag,
) -> Result<(), CommandError> {
    let archived = &raw["intents"];
    if let serde_json::Value::Array(items) = archived
        && matches_intent_order(items, bag.intents())
    {
        Ok(())
    } else {
        Err(archive_error("intent bag is not canonically ordered"))
    }
}

fn matches_intent_order(archived: &[serde_json::Value], canonical: &[CommandIntent]) -> bool {
    if archived.len() != canonical.len() {
        return false;
    }
    let mut remaining = archived.len();
    loop {
        if remaining == 0 {
            break true;
        }
        remaining -= 1;
        if &archived[remaining] != canonical[remaining].as_json() {
            break false;
        }
    }
}
