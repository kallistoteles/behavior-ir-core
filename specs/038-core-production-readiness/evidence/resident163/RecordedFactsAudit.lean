import RecordedFacts

theorem same_record_check {V F E O : Type} (read : Nat → V) (decode : V → Except E F)
    (position : Nat) (before : Except E Unit) (after : Except E O)
    (evidence : Option (RecordedFacts.Decoded read decode)) :
    RecordedFacts.reused read decode position before after evidence =
      RecordedFacts.original read decode position before after :=
  RecordedFacts.exact_result read decode position before after evidence

theorem failed_decode_of_a_different_record_is_observable :
    RecordedFacts.reused RecordedFacts.sourceRecord RecordedFacts.decodeRecord 1
      (.ok ()) (.ok true) (some RecordedFacts.checkedZero) = .error 1 :=
  RecordedFacts.changed_source_keeps_decode_error

#print axioms same_record_check
#print axioms failed_decode_of_a_different_record_is_observable
#print axioms RecordedFacts.invalid_prefix_keeps_earlier_error
#print axioms RecordedFacts.exact_source_keeps_later_error
