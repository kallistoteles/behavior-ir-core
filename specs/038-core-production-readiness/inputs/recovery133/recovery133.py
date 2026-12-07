"""Stage borrowed reconstruction of a current, already retained recovery observation."""
from pathlib import Path
import sys
INPUTS=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(INPUTS/'replay130'),str(INPUTS/'candidate132')]
from patch130 import patch as replay_patch
from candidate132 import patch as candidate_patch, TARGETS as CANDIDATE_TARGETS

CORE='crates/behavior-core/src/'
STORE='crates/behavior-store/src/'

PRIMARY={
    CORE+'invocation.rs',
    CORE+'invocation/replay.rs',
    STORE+'recovery.rs',
    STORE+'store.rs',
    STORE+'store/session.rs'
}
ANCESTORS={CORE+f for f in ('record.rs','invocation.rs','invocation/replay.rs')}|set(CANDIDATE_TARGETS)

CHECK='''    /// Checks the current evaluated action's complete recovery observation
    /// directly from this immutable record. A false result selects text replay.
    /// This confirms reconstruction only. Store must still check its parent,
    /// its authorization and the result of the physical publication.
    #[doc(hidden)]
    pub fn check_retained_recovery(
        &self,
        module: &Module,
        parent: &crate::eval::prepared::PreparedSnapshot,
        hint: &crate::eval::prepared::CheckedEvaluation,
    ) -> Result<bool, ReplayError> {
        if module.semantic_profile() != crate::semantic::types::SemanticProfile::CommandIntents
            || self.json["kind"] != "action"
            || self.json["outcome"]["kind"] != "evaluated"
            || self.json["outcome"]["record_kind"] != "decision"
            || self.json["outcome"].get("decode_evidence").is_some()
            || self.json["outcome"]["record"]["record_version"] != "0.8"
        {
            return Ok(false);
        }
        let Some(stored) = crate::canonical::borrow_strict_value(&self.json) else {
            return Ok(false);
        };
        let reproduced = reproduce_record_with_retained(module, stored, Some((parent, hint)))?;
        replay::check_reproduced_observation(stored, reproduced.as_json())?;
        if reproduced.diagnostics() != self.diagnostics() {
            return Err(ReplayError::InvalidRecord(
                "original invocation diagnostics differ".into(),
            ));
        }
        Ok(true)
    }
'''
OLD_COMPARE='''    let comparison = crate::record::compare(&prepared.stored, reproduced.as_json());
    if !comparison.matches {
        // compare constructs every mismatch with its nonempty first difference.
        return Err(ReplayError::InvalidRecord(
            comparison.diff.unwrap_or_default(),
        ));
    }'''
NEW_COMPARE='''    let comparison = check_reproduced_observation(&prepared.stored, reproduced.as_json())?;'''
COMPARE='''pub(super) fn check_reproduced_observation(
    stored: &Json,
    reproduced: &Json,
) -> Result<ReplayResult, ReplayError> {
    let comparison = crate::record::compare(stored, reproduced);
    if !comparison.matches {
        // compare constructs every mismatch with its nonempty first difference.
        return Err(ReplayError::InvalidRecord(
            comparison.diff.unwrap_or_default(),
        ));
    }
    Ok(comparison)
}

'''
RECOVERY='''    pub(crate) fn capture(
        module: &behavior_core::semantic::module::Module,
        original: &behavior_core::invocation::InvocationRecord,
        observation: &str,
        program: String,
        retained: Option<(
            &behavior_core::eval::prepared::PreparedSnapshot,
            &behavior_core::eval::prepared::CheckedEvaluation,
        )>,
    ) -> crate::documents::R<Self> {
        let invalid = || crate::documents::StoreError::Contract {
            code: "SESSION_OPERATION_PROVENANCE_INVALID",
            message: "original program/diagnostics cannot be restored exactly".into(),
        };
        let checked = if let Some((parent, hint)) = retained {
            original
                .check_retained_recovery(module, parent, hint)
                .map_err(|_| invalid())?
        } else {
            false
        };
        if !checked {
            // The caller already holds an admitted program. Replay against the
            // object; wire-parser limits do not invalidate its semantics.
            let reproduced = match retained {
                Some((parent, hint)) => {
                    behavior_core::invocation::InvocationRecord::from_replay_retained(
                        module,
                        observation,
                        parent,
                        hint,
                    )
                }
                None => {
                    behavior_core::invocation::InvocationRecord::from_replay(module, observation)
                }
            }
            .map_err(|_| invalid())?;
            if reproduced.to_json_string() != observation
                || reproduced.diagnostics() != original.diagnostics()
            {
                return Err(invalid());
            }
        }
        Ok(Self {
            program,
            diagnostics: original.diagnostics().clone(),
        })
    }
'''

def replace_once(text,before,after):
    assert text.count(before)==1, before
    return text.replace(before,after)

def ancestor(path,data):
    if path in CANDIDATE_TARGETS:
        return candidate_patch(path,data)
    if path in ANCESTORS:
        return replay_patch(path.removeprefix(CORE),data)
    return data

def patch(path, data):
    text=data.decode()
    if path==CORE+'invocation.rs':
        anchor='    fn from_reproduced(checked: ReproducedInvocationReplay)'
        return replace_once(text,anchor,CHECK+anchor).encode()
    if path==CORE+'invocation/replay.rs':
        text=replace_once(text,OLD_COMPARE,NEW_COMPARE)
        return replace_once(text,'fn canonical_value(',COMPARE+'fn canonical_value(').encode()
    if path==STORE+'recovery.rs':
        start=text.index('    pub(crate) fn capture(')
        end=text.index('\n}\n\n/// An untrusted persisted envelope.',start)
        return (text[:start]+RECOVERY.rstrip() +text[end:]).encode()
    if path==STORE+'store.rs':
        before='''        observation: &str,
        diagnostics: &Json,
    ) -> R<crate::recovery::RecoveryProvenance> {
        let behavior = behavior_core::serialize::to_wire_json(module);'''
        after='''        original: &behavior_core::invocation::InvocationRecord,
    ) -> R<(String, crate::recovery::RecoveryProvenance)> {
        let observation = original.to_json_string();
        let behavior = behavior_core::serialize::to_wire_json(module);'''
        text=replace_once(text,before,after)
        before='''        match retained {
            Some((prepared, checked)) => crate::recovery::RecoveryProvenance::capture_retained(
                module,
                observation,
                diagnostics,
                &prepared,
                &checked,
            ),
            None => crate::recovery::RecoveryProvenance::capture(module, observation, diagnostics),
        }'''
        after='''        let provenance = crate::recovery::RecoveryProvenance::capture(
            module,
            original,
            &observation,
            behavior,
            retained.as_ref().map(|(parent, hint)| (parent.as_ref(), hint)),
        )?;
        Ok((observation, provenance))'''
        return replace_once(text,before,after).encode()
    if path==STORE+'store/session.rs':
        for text_name,parent in [('text','&parent'),('original_text','&pending.parent')]:
            before=f'''        let {text_name} = observation.to_json_string();
        let provenance = self.store.capture_invocation_provenance(
            self.program,
            {parent},
            &{text_name},
            observation.diagnostics(),
        )?;'''
            after=f'''        let ({text_name}, provenance) =
            self.store.capture_invocation_provenance(self.program, {parent}, observation)?;'''
            text=replace_once(text,before,after)
        return text.encode()
    raise ValueError(path)
