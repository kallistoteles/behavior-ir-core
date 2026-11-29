//! Research-only normalized LD8 kernel. No publication or authority is granted.
// Explicit matches keep the extracted closure first-order. These are fixed-size
// research outcomes; extra heap indirection is unnecessary for this reference.
#![allow(
    clippy::large_enum_variant,
    clippy::manual_map,
    clippy::manual_unwrap_or_default,
    clippy::manual_unwrap_or
)]
pub enum Id {
    Nil,
    Cons(u8, Box<Id>),
}
pub enum ParentPhase {
    Open,
    Gone,
    Abandoned,
}
pub enum Phase {
    Active,
    Terminal,
}
pub struct Digest {
    pub a: u64,
    pub b: u64,
    pub c: u64,
    pub d: u64,
}
pub struct Coordinate {
    pub lineage: Digest,
    pub record: Digest,
    pub state: Digest,
    pub position: u64,
}
pub struct Parent {
    pub id: Id,
    pub phase: ParentPhase,
    pub revision: u64,
    pub created_at: u64,
    pub frame: u64,
}
pub struct Child {
    pub id: Id,
    pub owner: Id,
    pub phase: Phase,
    pub revision: u64,
    pub created_at: u64,
    pub frame: u64,
}
pub enum Parents {
    Nil,
    Cons(Parent, Box<Parents>),
}
pub enum Children {
    Nil,
    Cons(Child, Box<Children>),
}
pub enum Views {
    Nil,
    Cons(Id, u64, Box<Views>),
}
pub struct State {
    parents: Parents,
    children: Children,
    views: Views,
    coordinate: Coordinate,
}
pub enum Binding {
    Missing,
    Requested { entity: Id, id: Id },
}
pub enum Refusal {
    MissingBinding,
    WrongEntityType,
    UnknownBinding,
}
pub struct Assignment {
    pub id: Id,
    pub old: Phase,
    pub new: Phase,
}
pub struct Candidate {
    pub state: State,
    pub version_changed: bool,
}
pub enum Preparation {
    Ready(Candidate),
    HistoryPositionExhausted,
    EntityRevisionExhausted,
}
pub enum Outcome {
    Refused(Refusal),
    Allowed {
        assignment: Assignment,
        preparation: Preparation,
    },
}

pub fn id_eq(a: &Id, b: &Id) -> bool {
    match (a, b) {
        (Id::Nil, Id::Nil) => true,
        (Id::Cons(x, xs), Id::Cons(y, ys)) => *x == *y && id_eq(xs, ys),
        _ => false,
    }
}
pub fn copy_id(a: &Id) -> Id {
    match a {
        Id::Nil => Id::Nil,
        Id::Cons(x, xs) => Id::Cons(*x, Box::new(copy_id(xs))),
    }
}
fn copy_phase(p: &Phase) -> Phase {
    match p {
        Phase::Active => Phase::Active,
        Phase::Terminal => Phase::Terminal,
    }
}
fn copy_parent_phase(p: &ParentPhase) -> ParentPhase {
    match p {
        ParentPhase::Open => ParentPhase::Open,
        ParentPhase::Gone => ParentPhase::Gone,
        ParentPhase::Abandoned => ParentPhase::Abandoned,
    }
}
fn copy_parent(p: &Parent) -> Parent {
    Parent {
        id: copy_id(&p.id),
        phase: copy_parent_phase(&p.phase),
        revision: p.revision,
        created_at: p.created_at,
        frame: p.frame,
    }
}
fn copy_child(c: &Child) -> Child {
    Child {
        id: copy_id(&c.id),
        owner: copy_id(&c.owner),
        phase: copy_phase(&c.phase),
        revision: c.revision,
        created_at: c.created_at,
        frame: c.frame,
    }
}
fn copy_parents(ps: &Parents) -> Parents {
    match ps {
        Parents::Nil => Parents::Nil,
        Parents::Cons(p, rest) => Parents::Cons(copy_parent(p), Box::new(copy_parents(rest))),
    }
}
fn copy_children(cs: &Children) -> Children {
    match cs {
        Children::Nil => Children::Nil,
        Children::Cons(c, rest) => Children::Cons(copy_child(c), Box::new(copy_children(rest))),
    }
}
fn copy_digest(d: &Digest) -> Digest {
    Digest {
        a: d.a,
        b: d.b,
        c: d.c,
        d: d.d,
    }
}
fn parent_exists(ps: &Parents, id: &Id) -> bool {
    match ps {
        Parents::Nil => false,
        Parents::Cons(p, rest) => id_eq(&p.id, id) || parent_exists(rest, id),
    }
}
fn find_child(cs: &Children, id: &Id) -> Option<Child> {
    match cs {
        Children::Nil => None,
        Children::Cons(c, rest) => {
            if id_eq(&c.id, id) {
                Some(copy_child(c))
            } else {
                find_child(rest, id)
            }
        }
    }
}
fn parents_unique(ps: &Parents) -> bool {
    match ps {
        Parents::Nil => true,
        Parents::Cons(p, rest) => !parent_exists(rest, &p.id) && parents_unique(rest),
    }
}
fn child_exists(cs: &Children, id: &Id) -> bool {
    match cs {
        Children::Nil => false,
        Children::Cons(c, rest) => id_eq(&c.id, id) || child_exists(rest, id),
    }
}
fn children_valid(cs: &Children, ps: &Parents) -> bool {
    match cs {
        Children::Nil => true,
        Children::Cons(c, rest) => {
            parent_exists(ps, &c.owner) && !child_exists(rest, &c.id) && children_valid(rest, ps)
        }
    }
}
fn active(p: &Phase) -> bool {
    match p {
        Phase::Active => true,
        Phase::Terminal => false,
    }
}
fn count_children(cs: &Children, owner: &Id) -> Option<u64> {
    match cs {
        Children::Nil => Some(0),
        Children::Cons(c, rest) => match count_children(rest, owner) {
            None => None,
            Some(n) => {
                if id_eq(&c.owner, owner) && active(&c.phase) {
                    n.checked_add(1)
                } else {
                    Some(n)
                }
            }
        },
    }
}
fn build_views(ps: &Parents, cs: &Children) -> Option<Views> {
    match ps {
        Parents::Nil => Some(Views::Nil),
        Parents::Cons(p, rest) => match (count_children(cs, &p.id), build_views(rest, cs)) {
            (Some(n), Some(v)) => Some(Views::Cons(copy_id(&p.id), n, Box::new(v))),
            _ => None,
        },
    }
}
pub fn initialize(parents: Parents, children: Children, coordinate: Coordinate) -> Option<State> {
    if parents_unique(&parents) && children_valid(&children, &parents) {
        match build_views(&parents, &children) {
            Some(views) => Some(State {
                parents,
                children,
                views,
                coordinate,
            }),
            None => None,
        }
    } else {
        None
    }
}
fn view_count(v: &Views, id: &Id) -> Option<u64> {
    match v {
        Views::Nil => None,
        Views::Cons(p, n, rest) => {
            if id_eq(p, id) {
                Some(*n)
            } else {
                view_count(rest, id)
            }
        }
    }
}
fn update_views(v: &Views, owner: &Id, changed: bool) -> Views {
    match v {
        Views::Nil => Views::Nil,
        Views::Cons(p, n, rest) => {
            let value = if changed && id_eq(p, owner) {
                match n.checked_sub(1) {
                    Some(m) => m,
                    None => 0,
                }
            } else {
                *n
            };
            Views::Cons(
                copy_id(p),
                value,
                Box::new(update_views(rest, owner, changed)),
            )
        }
    }
}
fn update_children(cs: &Children, id: &Id, revision: u64, next: u64) -> Children {
    match cs {
        Children::Nil => Children::Nil,
        Children::Cons(c, rest) => {
            if id_eq(&c.id, id) {
                Children::Cons(
                    Child {
                        id: copy_id(&c.id),
                        owner: copy_id(&c.owner),
                        phase: Phase::Terminal,
                        revision,
                        created_at: next,
                        frame: c.frame,
                    },
                    Box::new(update_children(rest, id, revision, next)),
                )
            } else {
                Children::Cons(
                    copy_child(c),
                    Box::new(update_children(rest, id, revision, next)),
                )
            }
        }
    }
}

fn candidate(s: &State, c: &Child, next: u64, revision: u64, changed: bool) -> Candidate {
    let children = if changed {
        update_children(&s.children, &c.id, revision, next)
    } else {
        copy_children(&s.children)
    };
    Candidate {
        state: State {
            parents: copy_parents(&s.parents),
            children,
            views: update_views(&s.views, &c.owner, changed),
            coordinate: Coordinate {
                lineage: copy_digest(&s.coordinate.lineage),
                record: copy_digest(&s.coordinate.record),
                state: copy_digest(&s.coordinate.state),
                position: next,
            },
        },
        version_changed: changed,
    }
}
fn prepare(s: &State, c: &Child) -> Preparation {
    match s.coordinate.position.checked_add(1) {
        None => Preparation::HistoryPositionExhausted,
        Some(next) => {
            if active(&c.phase) {
                match c.revision.checked_add(1) {
                    None => Preparation::EntityRevisionExhausted,
                    Some(revision) => Preparation::Ready(candidate(s, c, next, revision, true)),
                }
            } else {
                Preparation::Ready(candidate(s, c, next, c.revision, false))
            }
        }
    }
}
fn child_entity() -> Id {
    Id::Cons(
        67,
        Box::new(Id::Cons(
            104,
            Box::new(Id::Cons(
                105,
                Box::new(Id::Cons(108, Box::new(Id::Cons(100, Box::new(Id::Nil))))),
            )),
        )),
    )
}
pub fn finish(s: &State, b: &Binding) -> Outcome {
    match b {
        Binding::Missing => Outcome::Refused(Refusal::MissingBinding),
        Binding::Requested { entity, id } => {
            if !id_eq(entity, &child_entity()) {
                Outcome::Refused(Refusal::WrongEntityType)
            } else {
                match find_child(&s.children, id) {
                    None => Outcome::Refused(Refusal::UnknownBinding),
                    Some(c) => {
                        if !active(&c.phase) { return Outcome::Refused(Refusal::UnknownBinding); }
                        let assignment = Assignment {
                            id: copy_id(&c.id),
                            old: copy_phase(&c.phase),
                            new: Phase::Terminal,
                        };
                        Outcome::Allowed {
                            assignment,
                            preparation: prepare(s, &c),
                        }
                    }
                }
            }
        }
    }
}
pub fn active_count(s: &State, id: &Id) -> Option<u64> {
    view_count(&s.views, id)
}
pub fn child(s: &State, id: &Id) -> Option<Child> {
    find_child(&s.children, id)
}
pub fn position(s: &State) -> u64 {
    s.coordinate.position
}

/// Read-only projection for normalized frame comparison; grants no authority.
pub fn coordinate(s: &State) -> Coordinate {
    Coordinate {
        lineage: copy_digest(&s.coordinate.lineage),
        record: copy_digest(&s.coordinate.record),
        state: copy_digest(&s.coordinate.state),
        position: s.coordinate.position,
    }
}
pub fn parent(s: &State, id: &Id) -> Option<Parent> {
    find_parent(&s.parents, id)
}
fn find_parent(ps: &Parents, id: &Id) -> Option<Parent> {
    match ps {
        Parents::Nil => None,
        Parents::Cons(p, rest) => {
            if id_eq(&p.id, id) {
                Some(copy_parent(p))
            } else {
                find_parent(rest, id)
            }
        }
    }
}
