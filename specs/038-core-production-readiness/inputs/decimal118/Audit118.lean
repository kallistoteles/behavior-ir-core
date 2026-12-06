module
public import DecimalGateBridge118
@[expose] public section

example : ∀ (bytes : List Aeneas.Std.U8),
    (DecimalCoefficientModel117.parseModel bytes).isSome = true ↔
      DecimalLegacy115.legacyGate bytes :=
  DecimalGateBridge118.parse_legacy_gate

example : ∀ (text : Aeneas.Std.Str) (cs : List Char), text.val = DecimalScalar115.encoding cs →
    ∃ r, decimal_coefficient.parse_coefficient text = Aeneas.Std.Result.ok r ∧
      (r.isSome = true ↔ DecimalSourceRules115.sourceGate cs) :=
  DecimalGateBridge118.text_source_gate

#print axioms DecimalGateBridge118.parse_legacy_gate
#print axioms DecimalGateBridge118.text_source_gate
