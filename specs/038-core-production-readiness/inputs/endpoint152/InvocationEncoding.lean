namespace InvocationEncoding

abbrev Bytes := List UInt8

def comma : Bytes := [44]
def opening : Bytes := [123]
def closing : Bytes := [125]

def tailFields : List Bytes → Bytes
  | [] => []
  | field :: fields => comma ++ field ++ tailFields fields

def fields : List Bytes → Bytes
  | [] => []
  | field :: fields => field ++ tailFields fields

def following (before after : List Bytes) : Bytes :=
  if before.isEmpty then fields after else tailFields after

def token (before after : List Bytes) (identity : Bytes) : Bytes :=
  if !before.isEmpty then comma ++ identity
  else if !after.isEmpty then identity ++ comma
  else identity

theorem tailFields_append (a b : List Bytes) :
    tailFields (a ++ b) = tailFields a ++ tailFields b := by
  induction a with
  | nil => simp [tailFields]
  | cons field rest ih => simp [tailFields, ih, List.append_assoc]

theorem hashPreimage (before after : List Bytes) :
    fields before ++ following before after = fields (before ++ after) := by
  cases before <;> simp [fields, following, tailFields_append, List.append_assoc]

theorem insertField (before after : List Bytes) (identity : Bytes) :
    fields before ++ token before after identity ++ following before after =
      fields (before ++ [identity] ++ after) := by
  cases before with
  | nil => cases after <;> simp [fields, following, token, tailFields, List.append_assoc]
  | cons field rest =>
      simp [fields, following, token, tailFields, tailFields_append, List.append_assoc]

def recordWithoutIdentity (before after : List Bytes) : Bytes :=
  opening ++ fields (before ++ after) ++ closing

def offset (before : List Bytes) : Nat := (opening ++ fields before).length

def insertAt (body : Bytes) (index : Nat) (value : Bytes) : Bytes :=
  body.take index ++ value ++ body.drop index

theorem originalRecordBytes (before after : List Bytes) (identity : Bytes) :
    insertAt (recordWithoutIdentity before after) (offset before) (token before after identity) =
      opening ++ fields (before ++ [identity] ++ after) ++ closing := by
  have split : recordWithoutIdentity before after =
      (opening ++ fields before) ++ (following before after ++ closing) := by
    unfold recordWithoutIdentity
    rw [← hashPreimage before after]
    simp only [List.append_assoc]
  rw [split]
  simp only [insertAt, offset, List.take_append_of_le_length (Nat.le_refl _),
    List.take_length, List.drop_append_of_le_length (Nat.le_refl _), List.drop_length,
    List.nil_append]
  simpa only [List.append_assoc] using congrArg (fun body => opening ++ body ++ closing)
    (insertField before after identity)

#print axioms hashPreimage
#print axioms insertField
#print axioms originalRecordBytes

end InvocationEncoding
