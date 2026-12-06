module
public import DecimalPayload119
@[expose] public section

example : ∀ (bytes : List Aeneas.Std.U8),
    DecimalCoefficientModel117.parseModel bytes = some (DecimalPayload119.sourceParts bytes) ↔
      DecimalLegacy115.legacyGate bytes :=
  DecimalPayload119.exact_source_parts

example : ∀ (text : Aeneas.Std.Str),
    ∃ r, decimal_coefficient.parse_coefficient text = Aeneas.Std.Result.ok r ∧
      (r.map DecimalCoefficientModel117.partsView = some (DecimalPayload119.sourceParts text.val) ↔
        DecimalLegacy115.legacyGate text.val) ∧
      (r = none ↔ ¬ DecimalLegacy115.legacyGate text.val) :=
  DecimalPayload119.generated_source_parts

#print axioms DecimalPayload119.exact_source_parts
#print axioms DecimalPayload119.generated_source_parts
