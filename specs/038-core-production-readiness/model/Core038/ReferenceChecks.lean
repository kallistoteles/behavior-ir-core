import Core038.References

namespace Core038.References.Checks
set_option warningAsError true

def parent : Identity := ⟨"Parent", "p0"⟩
def child : Identity := ⟨"Child", "c0"⟩
def unknown : Identity := ⟨"Parent", "absent"⟩
def owner : ReferenceDecl := ⟨"owner", "Parent", false⟩
def optionalOwner : ReferenceDecl := ⟨"owner", "Parent", true⟩
def schema : Schema := fun entity =>
  if entity = "Child" then some [owner]
  else if entity = "Parent" then some [] else none
def childRow : Row := ⟨child,
  .cons "owner" (.identifier "Parent" "p0")
    (.cons "unrelated" (.primitive (.text "p0")) .nil)⟩
def parentRow : Row := ⟨parent, .nil⟩
def state : State := ⟨[childRow, parentRow], [child, parent]⟩
def edge : Edge := ⟨child, "owner", parent⟩

example : hasEntity state parent = true := by decide
example : hasEntity state unknown = false := by decide
example : allEdges schema state = .ok [edge] := by decide
example : incoming schema state parent = .ok [edge] := by decide
example : incoming schema state unknown = .ok [] := by decide
example : referenced schema state parent = .ok true := by decide
example : referenced schema state child = .ok false := by decide
example : decodeReference child optionalOwner
    (some (.absent (.identifier "Parent"))) = .ok none := by decide
example : decodeReference child optionalOwner
    (some (.present (.identifier "Parent" "p0"))) = .ok (some parent) := by decide
example : decodeReference child owner none =
    .error ⟨child, "owner", .missingField⟩ := by decide
example : decodeReference child owner (some (.identifier "Other" "p0")) =
    .error ⟨child, "owner", .wrongEntity⟩ := by decide
example : decodeReference child owner (some (.primitive (.text "p0"))) =
    .error ⟨child, "owner", .wrongValue⟩ := by decide
example : decodeReference child optionalOwner (some (.absent .text)) =
    .error ⟨child, "owner", .wrongEntity⟩ := by decide
example : allEdges (fun _ => none) state =
    .error ⟨child, "", .unknownEntity⟩ := by decide
example : incoming schema (removeEntity state child) parent = .ok [] := by decide
example : hasEntity (removeEntity state parent) parent = false := by decide
example : wasUsed (removeEntity state parent) parent = true := by decide
-- A surviving dangling reference is still observed; deletion is not silently
-- treated as proof of referential integrity.
example : referenced schema (removeEntity state parent) parent = .ok true := by decide
example : incoming schema
    ⟨[⟨child, .nil⟩, ⟨⟨"Unknown", "bad"⟩, .nil⟩], [child]⟩ parent =
    .error ⟨child, "owner", .missingField⟩ := by decide

end Core038.References.Checks
