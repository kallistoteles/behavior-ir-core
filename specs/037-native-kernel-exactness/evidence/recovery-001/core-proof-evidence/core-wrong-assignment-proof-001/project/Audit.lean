import ProofRoot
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
private def core036AuditRoot2 : TermElabM Json := do
      let info ← getConstInfo ``Core037Proof.initialization_exact
      match info with
      | .thmInfo _ => pure ()
      | _ => throwError "Not a theorem"
      let expected ← elabTerm (← `(∀ (ps : core037_kernel.Parents) (cs : core037_kernel.Children) (coord : core037_kernel.Coordinate), ∃ result, core037_kernel.«initialize» ps cs coord = Aeneas.Std.Result.ok result ∧ (result.isSome = true ↔ Core037Model.RefValid (Core037Proof.worldModel ⟨ps,cs,core037_kernel.Views.Nil,coord⟩) ∧ Core037Proof.CountsFit ps cs) ∧ ∀ s, result = some s → s.parents = ps ∧ s.children = cs ∧ s.coordinate = coord ∧ Core037Proof.Valid s)) none
      let expected ← instantiateMVars expected
      unless ← isDefEq info.type expected do
        throwError "Wrong expected theorem type"
      let axioms ← collectAxioms ``Core037Proof.initialization_exact
      let allowed := #[``propext, ``Classical.choice, ``Quot.sound]
      unless axioms.all (fun n => allowed.contains n) do
        throwError m!"Unexpected transitive axiom in Core037Proof.initialization_exact: {axioms.filter (fun n => !allowed.contains n)}"
      let mut axiomRows2 := #[]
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
        axiomRows2 := axiomRows2.push <| Json.mkObj [
          ("name", toJson axiomName.toString),
          ("type_repr", toJson (reprStr axiomInfo.type))]
      pure <| Json.mkObj [
        ("id", toJson "initialization_exact"),
        ("declaration", toJson "Core037Proof.initialization_exact"),
        ("type_repr", toJson (reprStr info.type)),
        ("axioms", Json.arr axiomRows2)]
private def core036AuditRoot3 : TermElabM Json := do
      let info ← getConstInfo ``Core037Proof.finish_and_views_exact
      match info with
      | .thmInfo _ => pure ()
      | _ => throwError "Not a theorem"
      let expected ← elabTerm (← `(∀ (s : core037_kernel.State), Core037Proof.Valid s → ∀ (b : core037_kernel.Binding), ∃ result, core037_kernel.finish s b = Aeneas.Std.Result.ok result ∧ Core037Model.Finish (Core037Proof.worldModel s) (Core037Proof.bindingModel b) (Core037Proof.outcomeModel result) ∧ ∀ assignment candidate, result = core037_kernel.Outcome.Allowed assignment (core037_kernel.Preparation.Ready candidate) → Core037Proof.Valid candidate.state)) none
      let expected ← instantiateMVars expected
      unless ← isDefEq info.type expected do
        throwError "Wrong expected theorem type"
      let axioms ← collectAxioms ``Core037Proof.finish_and_views_exact
      let allowed := #[``propext, ``Classical.choice, ``Quot.sound]
      unless axioms.all (fun n => allowed.contains n) do
        throwError m!"Unexpected transitive axiom in Core037Proof.finish_and_views_exact: {axioms.filter (fun n => !allowed.contains n)}"
      let mut axiomRows3 := #[]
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
        axiomRows3 := axiomRows3.push <| Json.mkObj [
          ("name", toJson axiomName.toString),
          ("type_repr", toJson (reprStr axiomInfo.type))]
      pure <| Json.mkObj [
        ("id", toJson "finish_and_views_exact"),
        ("declaration", toJson "Core037Proof.finish_and_views_exact"),
        ("type_repr", toJson (reprStr info.type)),
        ("axioms", Json.arr axiomRows3)]
private def core036AuditRoot4 : TermElabM Json := do
      let info ← getConstInfo ``Core037Proof.model_finish_functional
      match info with
      | .thmInfo _ => pure ()
      | _ => throwError "Not a theorem"
      let expected ← elabTerm (← `(∀ (w : Core037Model.World), Core037Model.RefValid w → ∀ (b : Core037Model.Binding) (r1 r2 : Core037Model.Outcome), Core037Model.Finish w b r1 → Core037Model.Finish w b r2 → r1 = r2)) none
      let expected ← instantiateMVars expected
      unless ← isDefEq info.type expected do
        throwError "Wrong expected theorem type"
      let axioms ← collectAxioms ``Core037Proof.model_finish_functional
      let allowed := #[``propext, ``Classical.choice, ``Quot.sound]
      unless axioms.all (fun n => allowed.contains n) do
        throwError m!"Unexpected transitive axiom in Core037Proof.model_finish_functional: {axioms.filter (fun n => !allowed.contains n)}"
      let mut axiomRows4 := #[]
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
        axiomRows4 := axiomRows4.push <| Json.mkObj [
          ("name", toJson axiomName.toString),
          ("type_repr", toJson (reprStr axiomInfo.type))]
      pure <| Json.mkObj [
        ("id", toJson "model_finish_functional"),
        ("declaration", toJson "Core037Proof.model_finish_functional"),
        ("type_repr", toJson (reprStr info.type)),
        ("axioms", Json.arr axiomRows4)]
private def core036AuditRoot5 : TermElabM Json := do
      let info ← getConstInfo ``Core037Proof.finish_complete_exact
      match info with
      | .thmInfo _ => pure ()
      | _ => throwError "Not a theorem"
      let expected ← elabTerm (← `(∀ (s : core037_kernel.State), Core037Proof.Valid s → ∀ (b : core037_kernel.Binding), ∃ result, core037_kernel.finish s b = Aeneas.Std.Result.ok result ∧ (∀ model_result, Core037Model.Finish (Core037Proof.worldModel s) (Core037Proof.bindingModel b) model_result ↔ model_result = Core037Proof.outcomeModel result) ∧ ∀ assignment candidate, result = core037_kernel.Outcome.Allowed assignment (core037_kernel.Preparation.Ready candidate) → Core037Proof.Valid candidate.state)) none
      let expected ← instantiateMVars expected
      unless ← isDefEq info.type expected do
        throwError "Wrong expected theorem type"
      let axioms ← collectAxioms ``Core037Proof.finish_complete_exact
      let allowed := #[``propext, ``Classical.choice, ``Quot.sound]
      unless axioms.all (fun n => allowed.contains n) do
        throwError m!"Unexpected transitive axiom in Core037Proof.finish_complete_exact: {axioms.filter (fun n => !allowed.contains n)}"
      let mut axiomRows5 := #[]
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
        axiomRows5 := axiomRows5.push <| Json.mkObj [
          ("name", toJson axiomName.toString),
          ("type_repr", toJson (reprStr axiomInfo.type))]
      pure <| Json.mkObj [
        ("id", toJson "finish_complete_exact"),
        ("declaration", toJson "Core037Proof.finish_complete_exact"),
        ("type_repr", toJson (reprStr info.type)),
        ("axioms", Json.arr axiomRows5)]
private def core036AuditRoot6 : TermElabM Json := do
      let info ← getConstInfo ``Core037Proof.public_projections_exact
      match info with
      | .thmInfo _ => pure ()
      | _ => throwError "Not a theorem"
      let expected ← elabTerm (← `(∀ (s : core037_kernel.State) (id : core037_kernel.Id), core037_kernel.child s id = Aeneas.Std.Result.ok ((Core037Proof.rawChildren s.children).find? (fun c => decide (Core037Proof.bytes c.id = Core037Proof.bytes id))) ∧ core037_kernel.parent s id = Aeneas.Std.Result.ok ((Core037Proof.rawParents s.parents).find? (fun p => decide (Core037Proof.bytes p.id = Core037Proof.bytes id))) ∧ core037_kernel.position s = Aeneas.Std.Result.ok s.coordinate.position ∧ core037_kernel.coordinate s = Aeneas.Std.Result.ok s.coordinate ∧ core037_kernel.active_count s id = Aeneas.Std.Result.ok (((Core037Proof.rawViews s.views).find? (fun p => decide (Core037Proof.bytes p.1 = Core037Proof.bytes id))).map Prod.snd))) none
      let expected ← instantiateMVars expected
      unless ← isDefEq info.type expected do
        throwError "Wrong expected theorem type"
      let axioms ← collectAxioms ``Core037Proof.public_projections_exact
      let allowed := #[``propext, ``Classical.choice, ``Quot.sound]
      unless axioms.all (fun n => allowed.contains n) do
        throwError m!"Unexpected transitive axiom in Core037Proof.public_projections_exact: {axioms.filter (fun n => !allowed.contains n)}"
      let mut axiomRows6 := #[]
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
        axiomRows6 := axiomRows6.push <| Json.mkObj [
          ("name", toJson axiomName.toString),
          ("type_repr", toJson (reprStr axiomInfo.type))]
      pure <| Json.mkObj [
        ("id", toJson "public_projections_exact"),
        ("declaration", toJson "Core037Proof.public_projections_exact"),
        ("type_repr", toJson (reprStr info.type)),
        ("axioms", Json.arr axiomRows6)]
elab "#declared_proof_audit" : command => do
  let report ← liftTermElabM do
    let actions : Array (TermElabM Json) := #[
      core036AuditRoot0,
      core036AuditRoot1,
      core036AuditRoot2,
      core036AuditRoot3,
      core036AuditRoot4,
      core036AuditRoot5,
      core036AuditRoot6]
    let reports ← actions.mapM fun action => action
    pure <| Json.arr reports
  liftIO <| IO.println s!"CORE036_PROOF_AUDIT {report.compress}"
#declared_proof_audit
