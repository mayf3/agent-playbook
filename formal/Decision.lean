/-!
A decision over supplied facts. The model does not establish that the facts are true
or that any action took place.
-/

namespace DecisionModel

structure Evidence where
  inputs_pinned : Bool
  rules_consistent : Bool
  checks_passed : Bool
  artifact_matches : Bool
  requires_review : Bool
  reviewed : Bool
  authorized : Bool

inductive Step where
  | blocked
  | review
  | approval
  | ready

def nextStep (e : Evidence) : Step :=
  if !e.inputs_pinned || !e.rules_consistent || !e.checks_passed || !e.artifact_matches then
    .blocked
  else if e.requires_review && !e.reviewed then
    .review
  else if !e.authorized then
    .approval
  else
    .ready

private theorem skip_nonready (p : Prop) [Decidable p] (x y : Step) (h : x ≠ .ready) :
    (if p then x else y) = .ready ↔ ¬p ∧ y = .ready := by
  by_cases hp : p <;> simp [hp, h]

theorem ready_iff (e : Evidence) :
    nextStep e = .ready ↔
      e.inputs_pinned ∧ e.rules_consistent ∧ e.checks_passed ∧ e.artifact_matches ∧
      (e.requires_review → e.reviewed) ∧ e.authorized := by
  simp [nextStep, skip_nonready, and_assoc]

theorem mismatch_blocks (e : Evidence) (h : e.artifact_matches = false) :
    nextStep e = .blocked := by
  simp [nextStep, h]

private def label : Step → String
  | .blocked => "blocked"
  | .review => "review"
  | .approval => "approval"
  | .ready => "ready"

-- Array index bits follow the field order above, most significant first.
private def fromMask (n : Nat) : Evidence where
  inputs_pinned := n.testBit 6
  rules_consistent := n.testBit 5
  checks_passed := n.testBit 4
  artifact_matches := n.testBit 3
  requires_review := n.testBit 2
  reviewed := n.testBit 1
  authorized := n.testBit 0

-- Emit a single JSON array for comparison with the command-line implementation.
#eval do
  let labels := (List.range 128).map fun n => reprStr (label (nextStep (fromMask n)))
  IO.println ("[" ++ String.intercalate "," labels ++ "]")

end DecisionModel
