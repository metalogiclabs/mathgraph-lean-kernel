import Std
namespace Selector
structure Query where
  yes : Nat
  no : Nat
  cost : Nat
  idx : Nat
def worst (q : Query) := max q.yes q.no
def Better (a b : Query) : Prop :=
  worst a < worst b ∨ (worst a = worst b ∧
    (a.cost < b.cost ∨ (a.cost = b.cost ∧ a.idx ≤ b.idx)))
instance (a b : Query) : Decidable (Better a b) := by unfold Better; infer_instance
def pick : Query → List Query → Query
  | a, [] => a
  | a, b :: bs => pick (if Better a b then a else b) bs
theorem optimal (a : Query) (xs : List Query) :
    pick a xs ∈ a :: xs ∧ ∀ x ∈ a :: xs, Better (pick a xs) x := by
  induction xs generalizing a with
  | nil => simp [pick, Better]
  | cons b bs ih =>
    let c := if Better a b then a else b
    have hc : Better c a ∧ Better c b ∧ (c = a ∨ c = b) := by
      unfold c
      split
      · rename_i h
        exact ⟨by simp [Better], h, Or.inl rfl⟩
      · rename_i h
        refine ⟨?_, by simp [Better], Or.inr rfl⟩
        unfold Better at h ⊢
        omega
    obtain ⟨hm, h⟩ := ih c
    change pick c bs ∈ a :: b :: bs ∧ ∀ x ∈ a :: b :: bs, Better (pick c bs) x
    simp only [List.mem_cons] at hm ⊢
    constructor
    · rcases hm with e | e
      · rw [e]; exact hc.2.2.imp_right Or.inl
      · exact Or.inr (Or.inr e)
    · intro x hx
      have ht := h c (by simp)
      rcases hx with e | e | hx
      · subst x; simp only [Better] at hc ht ⊢; omega
      · subst x; simp only [Better] at hc ht ⊢; omega
      · exact h x (List.mem_cons_of_mem _ hx)
theorem minimax (a : Query) (xs : List Query) (x : Query) (hx : x ∈ a :: xs) :
    worst (pick a xs) ≤ worst x := by
  have h := (optimal a xs).2 x hx
  unfold Better at h
  omega
#print axioms optimal
#print axioms minimax
end Selector