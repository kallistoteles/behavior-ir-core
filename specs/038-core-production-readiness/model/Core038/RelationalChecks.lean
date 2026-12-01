import Core038.Relational

namespace Core038.Relational.Checks
set_option warningAsError true
set_option maxRecDepth 4096
set_option exponentiation.threshold 1024
set_option maxHeartbeats 2000000
open Core038.Sequencing

def yes : Nat → Evaluation String Nat Bool := fun n => ⟨.ok true, [n]⟩
def no : Nat → Evaluation String Nat Bool := fun n => ⟨.ok false, [n]⟩
def failed : Nat → Evaluation String Nat Bool := fun n => ⟨.error "right", [n + 10]⟩
def left : Query String Nat Nat := .where .select yes
def right : Query String Nat Nat := .where .select failed

example : (accepts (.set .union left right) 1).outcome = .error "right" := by decide
example : (accepts (.set .intersection (.where .select no) right) 1).outcome =
    .error "right" := by decide
example : (accepts (.set .difference (.where .select no) right) 1).events = [1, 11] := by decide
example : (accepts (.set .union right left) 1).events = [11] := by decide
example : (accepts (.where (.where .select no) failed) 1).outcome = .ok false := by decide
example : (accepts (.where (.where .select no) failed) 1).events = [1] := by decide
example : (members (.where .select (fun n => (⟨.ok (n != 2), [n]⟩ : Evaluation String Nat Bool))) [3, 1, 2]).outcome =
    .ok [3, 1] := by decide
example : (members (.where .select (fun n => (⟨.ok (n != 2), [n]⟩ : Evaluation String Nat Bool))) [3, 1, 2]).events =
    [3, 1, 2] := by decide

def stops : Nat → Evaluation String Nat Bool := fun n =>
  if n = 2 then ⟨.error "second", [n]⟩ else ⟨.ok true, [n]⟩
example : (members (.where .select stops) [1, 2, 3]).outcome = .error "second" := by decide
example : (members (.where .select stops) [1, 2, 3]).events = [1, 2] := by decide
example : (anyAll true (fun n => ⟨.ok (n == 1), [n]⟩ : Nat → Evaluation String Nat Bool)
    [0, 1, 2]).events = [0, 1] := by decide
example : (anyAll false (fun n => ⟨.ok (n != 1), [n]⟩ : Nat → Evaluation String Nat Bool)
    [0, 1, 2]).events = [0, 1] := by decide
example : (anyAll true yes []).outcome = .ok false := by decide
example : (anyAll false yes []).outcome = .ok true := by decide

def key : Nat → Evaluation String Nat Nat := fun n => ⟨.ok (n % 2), [n]⟩
example : (unique key [1, 3, 2]).outcome = .ok false := by decide
example : (unique key [1, 3, 2]).events = [1, 3] := by decide
example : (unique key []).outcome = .ok true := by decide

def number : Nat → Evaluation String Nat (String × Rat) := fun n =>
  ⟨.ok (if n = 1 then "first" else "later", 7), [n]⟩
example : (extreme true number [1, 2]).outcome = .ok (some ("first", 7)) := by decide
example : (extreme false number [1, 2]).outcome = .ok (some ("first", 7)) := by decide
example : (extreme true number [1, 2]).events = [1, 2] := by decide
example : (extreme true number []).outcome = .ok none := by decide

def orderedNumber : Nat → Evaluation String Nat (Nat × Rat) := fun n => ⟨.ok (n, n), [n]⟩
example : (extreme true orderedNumber [3, 1, 2]).outcome = .ok (some (1, 1)) := by decide
example : (extreme false orderedNumber [1, 3, 2]).outcome = .ok (some (3, 3)) := by decide

def integer : Int → Evaluation NumericError Int Int := fun n => ⟨.ok n, [n]⟩
example : (sumInt id integer [intMax, 1, -1]).outcome = .error .overflow := by decide
example : (sumInt id integer [intMax, 1, -1]).events = [intMax, 1] := by decide
example : (sumInt id integer []).outcome = .ok 0 := by decide

def rational : Rat → Evaluation NumericError Rat Rat := fun q => ⟨.ok q, [q]⟩
def large : Rat := ((9 * 10 ^ 27 : Int) : Rat)
-- Expose the standard rational operations before kernel reduction, as in the
-- existing Numeric rescale regression. Each fixture uses the relevant subset.
macro "numeric_case" : tactic => `(tactic| (
  set_option linter.unusedSimpArgs false in
    simp only [sumRat, sumRatFrom, stepRat, finishRat, checkedDecimal, decimalAt,
      losslessFixed, Core038.rescale, Core038.exactAdd, rational, large,
      Rat.add_def', Rat.mul_def', Sequencing.bind, Sequencing.pure, checked]
  decide))
example : (sumRat .decimal id rational [large, large, -large]).outcome = .ok large := by numeric_case
example : (sumRat (.fixed 0) id rational [large, large, -large]).outcome = .error .overflow := by numeric_case
example : (sumRat (.fixed 0) id rational [large, large, -large]).events = [large, large] := by numeric_case
example : (sumRat .decimal id rational [large, large]).outcome = .error .notRepresentable := by numeric_case
example : (sumRat .exact id rational [((2 ^ 511 - 1 : Int) : Rat), 1, -1]).outcome =
    .error .exactBound := by numeric_case
example : (sumRat (.fixed 2) id rational [mkRat 1 3, 1]).events = [mkRat 1 3] := by numeric_case
example : checkedDecimal (mkRat 1 3) = .error .notRepresentable := by numeric_case
example : losslessFixed 2 (mkRat 1 8) = .error .overflow := by numeric_case

end Core038.Relational.Checks
