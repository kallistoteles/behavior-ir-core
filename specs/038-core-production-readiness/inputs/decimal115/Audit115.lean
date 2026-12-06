module
public import DecimalSourceRules115
@[expose] public section
open Aeneas Aeneas.Std Result

example (bytes : List U8) :
    DecimalStep114.accepts bytes = true ↔ DecimalLegacy115.legacyGate bytes :=
  DecimalLegacy115.accepts_legacy bytes

example (cs : List Char) :
    DecimalScalar115.charGate cs ↔ DecimalSourceRules115.sourceGate cs :=
  DecimalSourceRules115.charGate_exact cs

example (text : Str) (cs : List Char)
    (h : text.val = DecimalScalar115.encoding cs) :
    decimal_text_gate.accepts_decimal_text text = ok true ↔ DecimalSourceRules115.sourceGate cs :=
  DecimalSourceRules115.generated_lexical_success text cs h

example (text : Str) (cs : List Char)
    (h : text.val = DecimalScalar115.encoding cs) :
    decimal_text_gate.accepts_decimal_text text = ok false ↔ ¬ DecimalSourceRules115.sourceGate cs :=
  DecimalSourceRules115.generated_lexical_rejection text cs h

#print axioms DecimalLegacy115.accepts_legacy
#print axioms DecimalSourceRules115.charGate_exact
#print axioms DecimalSourceRules115.generated_lexical_success
#print axioms DecimalSourceRules115.generated_lexical_rejection
