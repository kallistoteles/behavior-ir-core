namespace ExactCharge

def nullBytes : List UInt8 := [110, 117, 108, 108]

def oldCharge (payload opening closing : List UInt8) : Nat :=
  payload.length + (opening ++ payload ++ closing).length

def measuredCharge (payload opening closing : List UInt8) : Nat :=
  2 * payload.length + ((opening ++ nullBytes ++ closing).length - nullBytes.length)

theorem exact_replacement (payload opening closing : List UInt8) :
    measuredCharge payload opening closing = oldCharge payload opening closing := by
  have size : opening.length + nullBytes.length + closing.length =
      (opening.length + closing.length) + nullBytes.length := by ac_rfl
  simp only [measuredCharge, oldCharge, List.length_append]
  rw [size, Nat.add_sub_cancel, Nat.two_mul]
  ac_rfl

theorem limit_equivalent (payload opening closing : List UInt8) (limit : Nat) :
    measuredCharge payload opening closing ≤ limit ↔ oldCharge payload opening closing ≤ limit :=
  by rw [exact_replacement]

def own (validate : Input → Except Err Commands) (value : Input) : Except Err (Input × Commands) :=
  (validate value).map fun commands => (value, commands)

def borrow (validate : Input → Except Err Commands) (value : Input) : Except Err Unit :=
  (validate value).map fun _ => ()

theorem same_validation_outcome {Input Err Commands : Type}
    (validate : Input → Except Err Commands) (value : Input) :
    (own validate value).map (fun _ => ()) = borrow validate value := by
  cases h : validate value <;> simp [own, borrow, h] <;> rfl

end ExactCharge
