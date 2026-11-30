//! Syntax inventory only; not Rust execution, coverage or a refinement proof.
#![forbid(unsafe_code)]
use proc_macro2::{Span, TokenStream, TokenTree};
use quote::ToTokens;
use serde_json::{Value, json};
use std::collections::BTreeSet;
use std::io::{Read, Write};
use syn::spanned::Spanned;
use syn::visit::{self, Visit};

fn text(value: &impl ToTokens) -> String {
    value.to_token_stream().to_string()
}
fn attrs(values: &[syn::Attribute]) -> Vec<String> {
    values
        .iter()
        .filter(|a| !a.path().is_ident("doc"))
        .map(text)
        .collect()
}
fn test_item(values: &[syn::Attribute]) -> bool {
    values.iter().any(|a| {
        a.path().is_ident("test")
            || (a.path().is_ident("cfg") && text(a).replace(' ', "") == "#[cfg(test)]")
    })
}
fn position(span: Span) -> Value {
    json!({"line":span.start().line,"column":span.start().column,
        "end_line":span.end().line,"end_column":span.end().column})
}
fn fields(values: &syn::Fields) -> Vec<Value> {
    values
        .iter()
        .enumerate()
        .map(|(index, f)| {
            json!({
                "name":f.ident.as_ref().map(ToString::to_string),"index":index,"type":text(&f.ty),
                "visibility":text(&f.vis),"attributes":attrs(&f.attrs),"location":position(f.span())
            })
        })
        .collect()
}
fn expression(value: &syn::Expr) -> Value {
    match value {
        syn::Expr::Lit(lit) => match &lit.lit {
            syn::Lit::Str(v) => json!({"string":v.value()}),
            syn::Lit::Int(v) => json!({"integer":v.base10_digits()}),
            syn::Lit::Bool(v) => json!({"boolean":v.value}),
            _ => Value::Null,
        },
        syn::Expr::Array(v) => json!({"array":v.elems.iter().map(expression).collect::<Vec<_>>()}),
        syn::Expr::Tuple(v) => json!({"tuple":v.elems.iter().map(expression).collect::<Vec<_>>()}),
        syn::Expr::Path(v) => json!({"path":text(&v.path)}),
        _ => Value::Null,
    }
}
#[derive(Default)]
struct Catalog {
    scope: Vec<String>,
    owner: Option<String>,
    declarations: Vec<Value>,
    callables: Vec<Value>,
    code_literals: BTreeSet<(usize, usize, String)>,
}
impl Catalog {
    fn base(&self, kind: &str, name: &str, span: Span, attributes: &[syn::Attribute]) -> Value {
        json!({"kind":kind,"name":name,"scope":self.scope,"location":position(span),"attributes":attrs(attributes)})
    }
    fn literal(&mut self, value: String, span: Span) {
        if value.len() > 1
            && value
                .bytes()
                .all(|b| b.is_ascii_uppercase() || b.is_ascii_digit() || b == b'_')
        {
            self.code_literals
                .insert((span.start().line, span.start().column, value));
        }
    }
    fn macro_literals(&mut self, tokens: TokenStream) {
        for token in tokens {
            match token {
                TokenTree::Group(g) => self.macro_literals(g.stream()),
                TokenTree::Literal(l) => {
                    if let Ok(s) = syn::parse_str::<syn::LitStr>(&l.to_string()) {
                        self.literal(s.value(), l.span());
                    }
                }
                _ => {}
            }
        }
    }
    fn callable(
        &mut self,
        sig: &syn::Signature,
        span: Span,
        attributes: &[syn::Attribute],
        kind: &str,
    ) {
        let mut item = self.base(kind, &sig.ident.to_string(), span, attributes);
        item["signature"] = json!(text(sig));
        item["owner"] = json!(self.owner);
        self.callables.push(item);
    }
}
impl<'ast> Visit<'ast> for Catalog {
    fn visit_item(&mut self, item: &'ast syn::Item) {
        let attributes = match item {
            syn::Item::Const(i) => &i.attrs,
            syn::Item::Enum(i) => &i.attrs,
            syn::Item::Fn(i) => &i.attrs,
            syn::Item::Impl(i) => &i.attrs,
            syn::Item::Mod(i) => &i.attrs,
            syn::Item::Struct(i) => &i.attrs,
            syn::Item::Trait(i) => &i.attrs,
            syn::Item::Type(i) => &i.attrs,
            syn::Item::Macro(i) => &i.attrs,
            _ => {
                visit::visit_item(self, item);
                return;
            }
        };
        if !test_item(attributes) {
            visit::visit_item(self, item);
        }
    }
    fn visit_item_mod(&mut self, item: &'ast syn::ItemMod) {
        self.scope.push(item.ident.to_string());
        visit::visit_item_mod(self, item);
        self.scope.pop();
    }
    fn visit_item_struct(&mut self, item: &'ast syn::ItemStruct) {
        let mut value = self.base("struct", &item.ident.to_string(), item.span(), &item.attrs);
        value["fields"] = json!(fields(&item.fields));
        value["visibility"] = json!(text(&item.vis));
        self.declarations.push(value);
        visit::visit_item_struct(self, item);
    }
    fn visit_item_enum(&mut self, item: &'ast syn::ItemEnum) {
        let mut value = self.base("enum", &item.ident.to_string(), item.span(), &item.attrs);
        value["variants"] = json!(item.variants.iter().map(|v| json!({
            "name":v.ident.to_string(),"fields":fields(&v.fields),"attributes":attrs(&v.attrs),
            "location":position(v.span()),"discriminant":v.discriminant.as_ref().map(|(_,e)|text(e))
        })).collect::<Vec<_>>());
        value["visibility"] = json!(text(&item.vis));
        self.declarations.push(value);
        visit::visit_item_enum(self, item);
    }
    fn visit_item_type(&mut self, item: &'ast syn::ItemType) {
        let mut value = self.base(
            "type_alias",
            &item.ident.to_string(),
            item.span(),
            &item.attrs,
        );
        value["type"] = json!(text(&item.ty));
        self.declarations.push(value);
        visit::visit_item_type(self, item);
    }
    fn visit_item_const(&mut self, item: &'ast syn::ItemConst) {
        let mut value = self.base(
            "constant",
            &item.ident.to_string(),
            item.span(),
            &item.attrs,
        );
        value["type"] = json!(text(&item.ty));
        value["initializer"] = json!(text(&item.expr));
        value["literal_structure"] = expression(&item.expr);
        self.declarations.push(value);
        visit::visit_item_const(self, item);
    }
    fn visit_item_fn(&mut self, item: &'ast syn::ItemFn) {
        self.callable(&item.sig, item.span(), &item.attrs, "function");
        visit::visit_item_fn(self, item);
    }
    fn visit_item_impl(&mut self, item: &'ast syn::ItemImpl) {
        let previous = self.owner.replace(text(&item.self_ty));
        visit::visit_item_impl(self, item);
        self.owner = previous;
    }
    fn visit_impl_item_fn(&mut self, item: &'ast syn::ImplItemFn) {
        if !test_item(&item.attrs) {
            self.callable(&item.sig, item.span(), &item.attrs, "method");
            visit::visit_impl_item_fn(self, item);
        }
    }
    fn visit_item_trait(&mut self, item: &'ast syn::ItemTrait) {
        let mut value = self.base("trait", &item.ident.to_string(), item.span(), &item.attrs);
        value["supertraits"] = json!(text(&item.supertraits));
        value["visibility"] = json!(text(&item.vis));
        self.declarations.push(value);
        let previous = self.owner.replace(item.ident.to_string());
        visit::visit_item_trait(self, item);
        self.owner = previous;
    }
    fn visit_trait_item_fn(&mut self, item: &'ast syn::TraitItemFn) {
        self.callable(&item.sig, item.span(), &item.attrs, "trait_method");
        visit::visit_trait_item_fn(self, item);
    }
    fn visit_impl_item_const(&mut self, item: &'ast syn::ImplItemConst) {
        let mut value = self.base(
            "associated_constant",
            &item.ident.to_string(),
            item.span(),
            &item.attrs,
        );
        value["owner"] = json!(self.owner);
        value["type"] = json!(text(&item.ty));
        value["initializer"] = json!(text(&item.expr));
        value["literal_structure"] = expression(&item.expr);
        self.declarations.push(value);
        visit::visit_impl_item_const(self, item);
    }
    fn visit_impl_item_type(&mut self, item: &'ast syn::ImplItemType) {
        let mut value = self.base(
            "associated_type",
            &item.ident.to_string(),
            item.span(),
            &item.attrs,
        );
        value["owner"] = json!(self.owner);
        value["type"] = json!(text(&item.ty));
        self.declarations.push(value);
        visit::visit_impl_item_type(self, item);
    }
    fn visit_trait_item_type(&mut self, item: &'ast syn::TraitItemType) {
        let mut value = self.base(
            "trait_associated_type",
            &item.ident.to_string(),
            item.span(),
            &item.attrs,
        );
        value["owner"] = json!(self.owner);
        value["bounds"] = json!(text(&item.bounds));
        value["default"] = json!(item.default.as_ref().map(|(_, t)| text(t)));
        self.declarations.push(value);
        visit::visit_trait_item_type(self, item);
    }
    fn visit_lit_str(&mut self, item: &'ast syn::LitStr) {
        self.literal(item.value(), item.span());
    }
    fn visit_macro(&mut self, item: &'ast syn::Macro) {
        self.macro_literals(item.tokens.clone());
    }
}
fn inspect(source: &str) -> Result<Value, syn::Error> {
    let syntax = syn::parse_file(source)?;
    let mut catalog = Catalog::default();
    catalog.visit_file(&syntax);
    Ok(
        json!({"declarations":catalog.declarations,"callables":catalog.callables,
        "uppercase_literal_sites":catalog.code_literals.into_iter().map(|(line,column,value)|
            json!({"line":line,"column":column,"value":value})).collect::<Vec<_>>()}),
    )
}
fn run() -> Result<(), Box<dyn std::error::Error>> {
    let mut bytes = Vec::new();
    std::io::stdin()
        .take(32 * 1024 * 1024 + 1)
        .read_to_end(&mut bytes)?;
    if bytes.len() > 32 * 1024 * 1024 {
        return Err("inventory input exceeds 32MiB".into());
    }
    let input: Value = serde_json::from_slice(&bytes)?;
    let files = input.as_array().ok_or("inventory input must be an array")?;
    let mut output = Vec::new();
    for file in files {
        let path = file["path"].as_str().ok_or("missing source path")?;
        let source = file["source"].as_str().ok_or("missing source text")?;
        if source.len() > 4 * 1024 * 1024 {
            return Err("source exceeds 4MiB".into());
        }
        let mut catalog = inspect(source)?;
        catalog["path"] = json!(path);
        output.push(catalog);
    }
    let bytes = serde_json::to_vec(&output)?;
    if bytes.len() > 32 * 1024 * 1024 {
        return Err("inventory output exceeds 32MiB".into());
    }
    let mut out = std::io::stdout().lock();
    out.write_all(&bytes)?;
    out.write_all(b"\n")?;
    out.flush()?;
    Ok(())
}
fn main() {
    if let Err(error) = run() {
        let _ = writeln!(std::io::stderr(), "source inventory: {error}");
        std::process::exit(1);
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn added_fields_variants_and_macro_codes_are_not_silently_omitted() {
        let catalog=inspect("struct Input { x: u8, y: Option<String> } enum E { A, B { field: u64 } } fn f(){json!({\"code\":\"FIRST_ERROR\"});}").unwrap();
        assert_eq!(catalog["declarations"][0]["fields"][1]["name"], "y");
        assert_eq!(
            catalog["declarations"][1]["variants"][1]["fields"][0]["name"],
            "field"
        );
        assert_eq!(
            catalog["uppercase_literal_sites"][0]["value"],
            "FIRST_ERROR"
        );
    }
    #[test]
    fn production_inline_modules_and_tuple_fields_keep_their_scope_and_locations() {
        let catalog=inspect("mod a {\n pub struct Pair(pub u8, pub u64);\n }\n#[cfg(test)] mod tests { struct Hidden; }\n").unwrap();
        assert_eq!(catalog["declarations"].as_array().unwrap().len(), 1);
        assert_eq!(catalog["declarations"][0]["scope"], json!(["a"]));
        assert_eq!(catalog["declarations"][0]["fields"][1]["type"], "u64");
        assert_eq!(catalog["declarations"][0]["location"]["line"], 2);
    }
    #[test]
    fn malformed_rust_is_an_error_and_version_tables_keep_symbolic_references() {
        assert!(inspect("enum E {").is_err());
        let catalog = inspect("const V:&str=\"0.8\"; const D:[(&str,u8);1]=[(V,8)];").unwrap();
        assert_eq!(
            catalog["declarations"][1]["literal_structure"]["array"][0]["tuple"][0]["path"],
            "V"
        );
    }
}
