namespace RecordedFacts

variable {Value Facts Error Output : Type}

structure Decoded (read : Nat → Value) (decode : Value → Except Error Facts) where
  source : Nat
  facts : Facts
  checked : decode (read source) = .ok facts

def original (read : Nat → Value) (decode : Value → Except Error Facts)
    (position : Nat) (before : Except Error Unit) (after : Except Error Output) :
    Except Error Output := do
  before
  let _ ← decode (read position)
  after

def reused (read : Nat → Value) (decode : Value → Except Error Facts)
    (position : Nat) (before : Except Error Unit) (after : Except Error Output)
    (retained : Option (Decoded read decode)) : Except Error Output :=
  match retained with
  | some proof =>
    if proof.source = position then do
      before
      after
    else original read decode position before after
  | none => original read decode position before after

theorem exact_result (read : Nat → Value) (decode : Value → Except Error Facts)
    (position : Nat) (before : Except Error Unit) (after : Except Error Output)
    (retained : Option (Decoded read decode)) :
    reused read decode position before after retained = original read decode position before after := by
  cases retained with
  | none => rfl
  | some proof =>
    change (if proof.source = position then before >>= fun _ => after
      else original read decode position before after) = _
    split
    next same =>
      have success : decode (read position) = .ok proof.facts := same ▸ proof.checked
      cases before with
      | error error => rfl
      | ok _ =>
        change after = Except.bind (decode (read position)) (fun _ => after)
        rw [success]
        rfl
    next _ => rfl

def sourceRecord (position : Nat) : Nat := position

def decodeRecord (value : Nat) : Except Nat Unit :=
  if value = 0 then .ok () else .error value

def checkedZero : Decoded sourceRecord decodeRecord := ⟨0, (), rfl⟩

theorem changed_source_keeps_decode_error :
    reused sourceRecord decodeRecord 1 (.ok ()) (.ok true) (some checkedZero) = .error 1 := rfl

theorem invalid_prefix_keeps_earlier_error :
    reused sourceRecord decodeRecord 0 (.error 2) (.error 3 : Except Nat Bool) (some checkedZero)
      = .error 2 := rfl

theorem exact_source_keeps_later_error :
    reused sourceRecord decodeRecord 0 (.ok ()) (.error 3 : Except Nat Bool) (some checkedZero)
      = .error 3 := rfl

end RecordedFacts

#print axioms RecordedFacts.exact_result
#print axioms RecordedFacts.changed_source_keeps_decode_error
#print axioms RecordedFacts.invalid_prefix_keeps_earlier_error
#print axioms RecordedFacts.exact_source_keeps_later_error
