//! Research-only normalized LD8 kernel. No publication or authority is granted.
pub enum Id { Nil, Cons(u8, Box<Id>) }
pub enum ParentPhase { Open, Gone, Abandoned }
pub enum Phase { Active, Terminal }
pub struct Digest { pub a:u64, pub b:u64, pub c:u64, pub d:u64 }
pub struct Coordinate { pub lineage:Digest, pub record:Digest, pub state:Digest, pub position:u64 }
pub struct Parent { pub id:Id, pub phase:ParentPhase, pub revision:u64, pub created_at:u64, pub frame:u64 }
pub struct Child { pub id:Id, pub owner:Id, pub phase:Phase, pub revision:u64, pub created_at:u64, pub frame:u64 }
pub enum Parents { Nil, Cons(Parent, Box<Parents>) }
pub enum Children { Nil, Cons(Child, Box<Children>) }
pub enum Views { Nil, Cons(Id, u64, Box<Views>) }
pub struct State { parents:Parents, children:Children, views:Views, coordinate:Coordinate }
pub enum Binding { Missing, Requested { entity:Id, id:Id } }
pub enum Refusal { MissingBinding, WrongEntityType, UnknownBinding }
pub struct Assignment { pub id:Id, pub old:Phase, pub new:Phase }
pub struct Candidate { pub state:State, pub version_changed:bool }
pub enum Preparation { Ready(Candidate), HistoryPositionExhausted, EntityRevisionExhausted }
pub enum Outcome { Refused(Refusal), Allowed { assignment:Assignment, preparation:Preparation } }
pub fn id_eq(_: &Id, _: &Id) -> bool { false }
pub fn initialize(_: Parents, _: Children, _: Coordinate) -> Option<State> { None }
pub fn finish(_: &State, _: &Binding) -> Outcome { Outcome::Refused(Refusal::MissingBinding) }
pub fn active_count(_: &State, _: &Id) -> Option<u64> { None }
pub fn child(_: &State, _: &Id) -> Option<Child> { None }
pub fn position(s:&State) -> u64 { s.coordinate.position }
