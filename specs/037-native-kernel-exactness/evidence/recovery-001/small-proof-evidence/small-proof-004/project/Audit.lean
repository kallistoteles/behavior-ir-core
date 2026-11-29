import Equality
import Lean
import Lean.Util.CollectAxioms
open Lean Elab Command Term Meta
private def core036AuditRoot0 : TermElabM Json := do
      let info ← getConstInfo ``Core037Proof.bytes_injective
      match info with
      | .thmInfo _ => pure ()
      | _ => throwError "Not a theorem"
      let expected ← elabTerm (← `(Function.Injective Core037Proof.bytes)) none
      let expected ← instantiateMVars expected
      unless ← isDefEq info.type expected do
        throwError "Wrong expected theorem type"
      let axioms ← collectAxioms ``Core037Proof.bytes_injective
      let allowed := #[``propext, ``Classical.choice, ``Quot.sound]
      unless axioms.all (fun n => allowed.contains n) do
        throwError m!"Unexpected transitive axiom in Core037Proof.bytes_injective: {axioms.filter (fun n => !allowed.contains n)}"
      let mut axiomRows0 := #[]
      for axiomName in axioms do
        let axiomInfo ← getConstInfo axiomName
        match axiomInfo with
        | .axiomInfo _ => pure ()
        | _ => throwError "Unexpected foundation declaration kind"
        let axiomExpected ←
          if axiomName == ``propext then
            elabTerm (← `({a b : Prop} → (a ↔ b) → a = b)) none
          else if axiomName == ``Classical.choice then
            elabTerm (← `({α : Sort _} → Nonempty α → α)) none
          else
            elabTerm (← `({α : Sort _} → {r : α → α → Prop} →
              {a b : α} → r a b → Quot.mk r a = Quot.mk r b)) none
        unless ← isDefEq axiomInfo.type axiomExpected do
          throwError "Wrong foundation axiom type"
        axiomRows0 := axiomRows0.push <| Json.mkObj [
          ("name", toJson axiomName.toString),
          ("type_repr", toJson (reprStr axiomInfo.type))]
      pure <| Json.mkObj [
        ("id", toJson "byte_projection_injective"),
        ("declaration", toJson "Core037Proof.bytes_injective"),
        ("type_repr", toJson (reprStr info.type)),
        ("axioms", Json.arr axiomRows0)]
private def core036AuditRoot1 : TermElabM Json := do
      let info ← getConstInfo ``Core037Proof.id_eq_exact
      match info with
      | .thmInfo _ => pure ()
      | _ => throwError "Not a theorem"
      let expected ← elabTerm (← `(∀ (a b : core037_kernel.Id), core037_kernel.id_eq a b = Aeneas.Std.Result.ok (decide (Core037Proof.bytes a = Core037Proof.bytes b)))) none
      let expected ← instantiateMVars expected
      unless ← isDefEq info.type expected do
        throwError "Wrong expected theorem type"
      let axioms ← collectAxioms ``Core037Proof.id_eq_exact
      let allowed := #[``propext, ``Classical.choice, ``Quot.sound]
      unless axioms.all (fun n => allowed.contains n) do
        throwError m!"Unexpected transitive axiom in Core037Proof.id_eq_exact: {axioms.filter (fun n => !allowed.contains n)}"
      let mut axiomRows1 := #[]
      for axiomName in axioms do
        let axiomInfo ← getConstInfo axiomName
        match axiomInfo with
        | .axiomInfo _ => pure ()
        | _ => throwError "Unexpected foundation declaration kind"
        let axiomExpected ←
          if axiomName == ``propext then
            elabTerm (← `({a b : Prop} → (a ↔ b) → a = b)) none
          else if axiomName == ``Classical.choice then
            elabTerm (← `({α : Sort _} → Nonempty α → α)) none
          else
            elabTerm (← `({α : Sort _} → {r : α → α → Prop} →
              {a b : α} → r a b → Quot.mk r a = Quot.mk r b)) none
        unless ← isDefEq axiomInfo.type axiomExpected do
          throwError "Wrong foundation axiom type"
        axiomRows1 := axiomRows1.push <| Json.mkObj [
          ("name", toJson axiomName.toString),
          ("type_repr", toJson (reprStr axiomInfo.type))]
      pure <| Json.mkObj [
        ("id", toJson "actual_id_equality"),
        ("declaration", toJson "Core037Proof.id_eq_exact"),
        ("type_repr", toJson (reprStr info.type)),
        ("axioms", Json.arr axiomRows1)]
elab "#declared_proof_audit" : command => do
  let report ← liftTermElabM do
    let actions : Array (TermElabM Json) := #[
      core036AuditRoot0,
      core036AuditRoot1]
    let reports ← actions.mapM fun action => action
    pure <| Json.arr reports
  liftIO <| IO.println s!"CORE036_PROOF_AUDIT {report.compress}"
#declared_proof_audit
