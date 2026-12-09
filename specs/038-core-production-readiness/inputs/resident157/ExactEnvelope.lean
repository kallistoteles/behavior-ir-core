import Init.Data.List.Basic

namespace ExactEnvelope

inductive Scalar where
  | text (s : String)
  | integer (i : Int)
  | boolean (b : Bool)
  | null

inductive Value where
  | leaf (value : Scalar)
  | array (values : List Value)
  | object (fields : List (String × Value))

-- These judgments keep the order of every key, array item and object field.
mutual
  inductive EqualTree : Value → Value → Prop where
    | leaf (x) : EqualTree (.leaf x) (.leaf x)
    | array {a b} : EqualItems a b → EqualTree (.array a) (.array b)
    | object {a b} : EqualFields a b → EqualTree (.object a) (.object b)
  inductive EqualItems : List Value → List Value → Prop where
    | nil : EqualItems [] []
    | cons {x y xs ys} : EqualTree x y → EqualItems xs ys → EqualItems (x :: xs) (y :: ys)
  inductive EqualFields : List (String × Value) → List (String × Value) → Prop where
    | nil : EqualFields [] []
    | cons {key x y xs ys} : EqualTree x y → EqualFields xs ys →
        EqualFields ((key,x) :: xs) ((key,y) :: ys)
end

mutual
  theorem tree_exact {x y : Value} (h : EqualTree x y) : x = y := by
    cases h with
    | leaf x => rfl
    | array h => rw [items_exact h]
    | object h => rw [fields_exact h]
  theorem items_exact {xs ys : List Value} (h : EqualItems xs ys) : xs = ys := by
    cases h with
    | nil => rfl
    | cons head tail => rw [tree_exact head, items_exact tail]
  theorem fields_exact {xs ys : List (String × Value)} (h : EqualFields xs ys) : xs = ys := by
    cases h with
    | nil => rfl
    | cons head tail => rw [tree_exact head, fields_exact tail]
end

structure Frame where
  inner : Value
  outer : Value

structure Encoded (Identity Bytes : Type) where
  inner : Identity
  outer : Identity
  reply : Bytes

def fresh {Identity Bytes : Type}
    (innerId : Value → Identity)
    (outerId : Frame → Identity → Identity)
    (render : Frame → Identity → Identity → Bytes)
    (frame : Frame) : Encoded Identity Bytes :=
  let inner := innerId frame.inner
  let outer := outerId frame inner
  ⟨inner, outer, render frame inner outer⟩

-- The old text is available only with both original constructor-owned IDs.
theorem reuse_exact_constructor_result {Identity Bytes : Type}
    (innerId : Value → Identity)
    (outerId : Frame → Identity → Identity)
    (render : Frame → Identity → Identity → Bytes)
    (original reconstructed : Frame) (retained : Encoded Identity Bytes)
    (provenance : retained = fresh innerId outerId render original)
    (innerAgrees : EqualTree reconstructed.inner original.inner)
    (outerAgrees : EqualTree reconstructed.outer original.outer) :
    retained = fresh innerId outerId render reconstructed := by
  cases original with
  | mk inner outer =>
    cases reconstructed with
    | mk newInner newOuter =>
      have sameInner := tree_exact innerAgrees
      have sameOuter := tree_exact outerAgrees
      dsimp at sameInner sameOuter
      cases sameInner
      cases sameOuter
      exact provenance

#print axioms reuse_exact_constructor_result
end ExactEnvelope
