"""Generate the private exact-content reuse candidate from pinned runtime inputs."""
from pathlib import Path

CORE="crates/behavior-core/src/"
VERIFY="crates/behavior-verify/src/"
AFFECTED={CORE+"canonical.rs",CORE+"invocation.rs",CORE+"invocation/replay.rs",
          CORE+"record.rs",VERIFY+"governance/trusted.rs"}

def once(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)

def trusted(text):
    start=text.index("// Compare the values' serialization order as well as their leaves.")
    end=text.index("#[derive(Deserialize)]",start)
    text=text[:start]+text[end:]
    text=once(text,"same_json_order(content, hashed)",
              "behavior_core::canonical::same_json_order(content, hashed)")
    old="""        let hash_input = serde_json::to_value(content)?;
        let identity = document_hash(TAG_CANDIDATE_TRANSITION_V2, &hash_input)?;
        let claim = Self::strict_claim(serde_json::json!({
            "format": "behavior.governance_candidate.v2",
            "content": content,
            "transition_hash": identity,
        }))?;
        Ok(Self::from_decoded(claim, Some((&hash_input, identity)))?)"""
    new="""        // The enclosing claim adds one object and two ordinary strings.
        // On this path the source already has the strict materialized shape.
        let shallow = behavior_core::canonical::reusable_strict_value_inside(content, 1);
        let copied = (!shallow).then(|| serde_json::to_value(content)).transpose()?;
        let hash_input = copied.as_ref().unwrap_or(content);
        let identity = document_hash(TAG_CANDIDATE_TRANSITION_V2, hash_input)?;
        let claim = serde_json::json!({
            "format": "behavior.governance_candidate.v2",
            "content": content,
            "transition_hash": identity,
        });
        let claim = if shallow { claim } else { Self::strict_claim(claim)? };
        Ok(Self::from_decoded(claim, Some((hash_input, identity)))?)"""
    return once(text,old,new)

def invocation(text):
    for old,new in [
        ("let reproduced = reproduce_record_with_retained(module, stored, Some((parent, hint)))?;",
         "let reproduced = reproduce_record_with_retained(module, stored, Some((parent, hint)), Some(self))?;"),
        ("invoke_resolved_version(module, resolved, facts, None, None)",
         "invoke_resolved_version(module, resolved, facts, None, None, None)"),
        ("invoke_resolved_version(module, resolved, facts, None, Some(decision))?",
         "invoke_resolved_version(module, resolved, facts, None, Some(decision), None)?"),
        ("invoke_resolved_version(module, resolved, facts, Some(execution), None)",
         "invoke_resolved_version(module, resolved, facts, Some(execution), None, None)"),
        ("    reproduced_decision: Option<(crate::DecisionRecord, crate::Observed)>,\n",
         "    reproduced_decision: Option<(crate::DecisionRecord, crate::Observed)>,\n    original: Option<&InvocationRecord>,\n"),
        ("    let (inner, inner_text, identity, record_kind, observed, diagnostics) =",
         "    let (inner, read_identity, record_kind, observed, diagnostics) ="),
    ]:
        text=once(text,old,new)
    start=text.index("fn invoke_resolved_version(")
    end=text.index("/// Invoke at a validated explicit snapshot",start)
    head=text[:start]; body=text[start:end]; tail=text[end:]
    start_hash=body.index("            let inner_text = crate::canonical::to_canonical_string(record.as_json())?;")
    end_hash=body.index("            let diagnostics = record.diagnostics().clone();",start_hash)
    body=body[:start_hash]+body[end_hash:]
    body=once(body,"                inner_text,\n                identity,","                None,")
    body=once(body,"                crate::canonical::to_canonical_string(execution.record.as_json())?,\n                execution.record.record_id().into(),","                Some(execution.record.record_id().to_owned()),")
    start_finish=body.index('    let mut outcome = json!({"kind":"evaluated","record_kind":record_kind,"record_id":identity});')
    body=body[:start_finish]+'''    let mut outcome = json!({"kind":"evaluated","record_kind":record_kind,"record_id":null});
    outcome["record"] = inner;
    let mut frame = envelope(
        module,
        &raw,
        &resolved.data_version,
        &resolved.binding_facts,
        outcome,
    );
    if let Some(record) = original.and_then(|original| reuse_evaluated_identities(&mut frame, original)) {
        return Ok((InvocationRecord { diagnostics, ..record }, observed));
    }

    let inner = &frame["outcome"]["record"];
    let inner_text = crate::canonical::to_canonical_string(inner)?;
    let identity = match read_identity {
        Some(id) => id,
        None if inner.get("hash").is_some() =>
            crate::canonical::tagged_hash("behavior.transition.v1", inner)?,
        None => crate::canonical::tagged_hash_canonical_text("behavior.transition.v1", &inner_text),
    };
    frame["outcome"]["record_id"] = json!(identity);
    let mut record = finish_evaluated_record(frame, &inner_text)?;
    record.diagnostics = diagnostics;
    Ok((record, observed))
}

/// Only a freshly evaluated record owns its exact rendered envelope. Reuse its
/// two identities after reconstruction of the entire ordered JSON product.
fn reuse_evaluated_identities(
    frame: &mut Json,
    original: &InvocationRecord,
) -> Option<InvocationRecord> {
    let text = original.evaluated_text.as_ref()?;
    frame["outcome"]["record_id"] = original.json["outcome"]["record_id"].clone();
    frame["record_id"] = original.json["record_id"].clone();
    if !crate::canonical::same_json_order(frame, original.as_json()) {
        // Preserve the location at which the ordinary constructor inserts the field.
        frame.as_object_mut()?.remove("record_id");
        return None;
    }
    Some(InvocationRecord {
        json: std::mem::take(frame),
        record_id: original.record_id.clone(),
        diagnostics: Json::Null,
        evaluated_text: Some(std::sync::Arc::clone(text)),
    })
}

'''
    text=head+body+tail
    start=text.index("fn reproduce_record_with_retained(")
    part=text[start:]
    part=once(part,'''    )>,
) -> Result<InvocationRecord, ReplayError> {
''','''    )>,
    original: Option<&InvocationRecord>,
) -> Result<InvocationRecord, ReplayError> {
''')
    part=once(part,"invoke_resolved_version(module, resolved, &evaluation_facts, None, decision)?",
              "invoke_resolved_version(module, resolved, &evaluation_facts, None, decision, original)?")
    return text[:start]+part

def edit(rel,text,reference):
    if rel==CORE+"canonical.rs":
        old=reference(VERIFY+"governance/trusted.rs")
        start=old.index("// Compare the values' serialization order as well as their leaves.")
        end=old.index("#[derive(Deserialize)]",start)
        compare=old[start:end].replace("fn same_json_order(left: &Json, right: &Json)",'#[doc(hidden)]\npub fn same_json_order(left: &Value, right: &Value)').replace("Json::","Value::")
        return text+"\n"+compare.rstrip()+"\n"
    if rel==CORE+"invocation.rs":
        return invocation(text)
    if rel==CORE+"invocation/replay.rs":
        return once(text,"reproduce_record_with_retained(module, &prepared.stored, retained)?",
                    "reproduce_record_with_retained(module, &prepared.stored, retained, None)?")
    if rel==CORE+"record.rs":
        a=text.index("fn validate_record08(raw: &Json)")
        b=text.index("fn project_current_common",a)
        part=once(text[a:b],"serde_json::from_value(raw.clone()).map_err(|error| record_error(error.to_string()))?;",
                 "serde::Deserialize::deserialize(raw).map_err(|error| record_error(error.to_string()))?;")
        return text[:a]+part+text[b:]
    if rel==VERIFY+"governance/trusted.rs":
        return trusted(text)
    return text
