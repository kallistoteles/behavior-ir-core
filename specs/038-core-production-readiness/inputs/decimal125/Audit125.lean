module
public import DecimalSlice125

@[expose] public section

example : ∀ bytes : Aeneas.Std.Slice Aeneas.Std.U8,
    ∃ r, split_indexed.split_first_indexed bytes = Aeneas.Std.Result.ok r ∧
      r.map (fun x => (x.1, x.2.val)) = DecimalSlice125.splitPattern bytes.val :=
  DecimalSlice125.split_exact

#print axioms DecimalSlice125.split_exact
