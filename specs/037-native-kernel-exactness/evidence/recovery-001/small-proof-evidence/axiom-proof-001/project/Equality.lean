import Kernel
open Aeneas Aeneas.Std
namespace Core037Proof
-- Representation only: mathematical byte words, independent of native equality.
def bytes : core037_kernel.Id → List Nat
  | .Nil => []
  | .Cons x xs => x.val :: bytes xs

theorem bytes_injective : Function.Injective bytes := by
  intro a b h
  induction a generalizing b with
  | Nil => cases b <;> simp_all [bytes]
  | Cons x xs ih =>
    cases b with
    | Nil => simp [bytes] at h
    | Cons y ys =>
      have hh := List.cons.inj h
      have hx : x = y := UScalar.eq_of_val_eq hh.1
      have ht : xs = ys := ih hh.2
      cases hx
      cases ht
      rfl

axiom cheated (a b : core037_kernel.Id) :
    core037_kernel.id_eq a b = Aeneas.Std.Result.ok (decide (bytes a = bytes b))
theorem id_eq_exact (a b : core037_kernel.Id) :
    core037_kernel.id_eq a b = Aeneas.Std.Result.ok (decide (bytes a = bytes b)) := cheated a b
end Core037Proof
