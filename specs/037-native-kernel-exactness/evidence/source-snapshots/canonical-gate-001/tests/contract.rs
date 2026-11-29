use core037_kernel::*;
fn id(s: &[u8]) -> Id {
    match s.split_first() {
        None => Id::Nil,
        Some((h, t)) => Id::Cons(*h, Box::new(id(t))),
    }
}
fn digest(n: u64) -> Digest {
    Digest {
        a: n,
        b: n + 1,
        c: n + 2,
        d: n + 3,
    }
}
fn coord(n: u64) -> Coordinate {
    Coordinate {
        lineage: digest(1),
        record: digest(10),
        state: digest(20),
        position: n,
    }
}
fn p(name: &[u8], phase: ParentPhase) -> Parent {
    Parent {
        id: id(name),
        phase,
        revision: 3,
        created_at: 1,
        frame: 77,
    }
}
fn c(name: &[u8], owner: &[u8], phase: Phase, r: u64) -> Child {
    Child {
        id: id(name),
        owner: id(owner),
        phase,
        revision: r,
        created_at: 2,
        frame: 91,
    }
}
fn world(phase: Phase, r: u64, h: u64, pp: ParentPhase) -> State {
    match initialize(
        Parents::Cons(
            p(b"p", pp),
            Box::new(Parents::Cons(
                p(b"q", ParentPhase::Open),
                Box::new(Parents::Nil),
            )),
        ),
        Children::Cons(c(b"c", b"p", phase, r), Box::new(Children::Nil)),
        coord(h),
    ) {
        Some(s) => s,
        None => panic!("valid initialization refused"),
    }
}
fn binding() -> Binding {
    Binding::Requested {
        entity: id(b"Child"),
        id: id(b"c"),
    }
}
#[test]
fn byte_identity() {
    assert!(id_eq(&id(b"\xc3\xa5/long"), &id(b"\xc3\xa5/long")));
    assert!(!id_eq(&id(b"x"), &id(b"xy")));
    assert!(!id_eq(&id(b"ab"), &id(b"ac")));
}
#[test]
fn changed_finish() {
    let s = world(Phase::Active, 4, 8, ParentPhase::Open);
    match finish(&s, &binding()) {
        Outcome::Allowed {
            assignment,
            preparation: Preparation::Ready(ca),
        } => {
            assert!(matches!(assignment.old, Phase::Active));
            assert!(matches!(assignment.new, Phase::Terminal));
            assert!(ca.version_changed);
            assert_eq!(position(&ca.state), 9);
            assert_eq!(active_count(&ca.state, &id(b"p")), Some(0));
            let ch = child(&ca.state, &id(b"c")).unwrap();
            assert_eq!(ch.revision, 5);
            assert_eq!(ch.created_at, 9);
            assert_eq!(ch.frame, 91);
            assert!(id_eq(&ch.owner, &id(b"p")));
        }
        _ => panic!("wrong outcome"),
    };
    assert_eq!(active_count(&s, &id(b"p")), Some(1));
    assert_eq!(position(&s), 8);
}
#[test]
fn unchanged_assignment_and_no_version() {
    let s = world(Phase::Terminal, u64::MAX, 8, ParentPhase::Open);
    match finish(&s, &binding()) {
        Outcome::Allowed {
            assignment,
            preparation: Preparation::Ready(ca),
        } => {
            assert!(matches!(assignment.old, Phase::Terminal));
            assert!(matches!(assignment.new, Phase::Terminal));
            assert!(!ca.version_changed);
            let ch = child(&ca.state, &id(b"c")).unwrap();
            assert_eq!(ch.revision, u64::MAX);
            assert_eq!(ch.created_at, 2);
            assert_eq!(position(&ca.state), 9);
        }
        _ => panic!("wrong unchanged outcome"),
    }
}
#[test]
fn ordered_exhaustion() {
    for phase in [Phase::Active, Phase::Terminal] {
        let s = world(phase, u64::MAX, u64::MAX, ParentPhase::Open);
        assert!(matches!(
            finish(&s, &binding()),
            Outcome::Allowed {
                preparation: Preparation::HistoryPositionExhausted,
                ..
            }
        ));
    }
    let s = world(Phase::Active, u64::MAX, 8, ParentPhase::Open);
    assert!(matches!(
        finish(&s, &binding()),
        Outcome::Allowed {
            preparation: Preparation::EntityRevisionExhausted,
            ..
        }
    ));
    assert_eq!(active_count(&s, &id(b"p")), Some(1));
}
#[test]
fn binding_precedes_overflow() {
    let s = world(Phase::Active, u64::MAX, u64::MAX, ParentPhase::Open);
    assert!(matches!(
        finish(&s, &Binding::Missing),
        Outcome::Refused(Refusal::MissingBinding)
    ));
    assert!(matches!(
        finish(
            &s,
            &Binding::Requested {
                entity: id(b"Parent"),
                id: id(b"p")
            }
        ),
        Outcome::Refused(Refusal::WrongEntityType)
    ));
    assert!(matches!(
        finish(
            &s,
            &Binding::Requested {
                entity: id(b"Child"),
                id: id(b"absent")
            }
        ),
        Outcome::Refused(Refusal::UnknownBinding)
    ));
}
#[test]
fn closed_owner_has_no_finish_guard() {
    for phase in [ParentPhase::Gone, ParentPhase::Abandoned] {
        let s = world(Phase::Active, 4, 8, phase);
        assert!(matches!(
            finish(&s, &binding()),
            Outcome::Allowed {
                preparation: Preparation::Ready(_),
                ..
            }
        ));
    }
}
#[test]
fn buckets_zero_and_unknown() {
    let s = world(Phase::Active, 4, 8, ParentPhase::Open);
    assert_eq!(active_count(&s, &id(b"q")), Some(0));
    assert_eq!(active_count(&s, &id(b"unknown")), None);
}
#[test]
fn namespace_separation() {
    let s = initialize(
        Parents::Cons(p(b"same", ParentPhase::Open), Box::new(Parents::Nil)),
        Children::Cons(
            c(b"same", b"same", Phase::Active, 0),
            Box::new(Children::Nil),
        ),
        coord(0),
    )
    .unwrap();
    let b = Binding::Requested {
        entity: id(b"Child"),
        id: id(b"same"),
    };
    assert!(matches!(
        finish(&s, &b),
        Outcome::Allowed {
            preparation: Preparation::Ready(_),
            ..
        }
    ));
}
#[test]
fn structural_rejection() {
    assert!(
        initialize(
            Parents::Nil,
            Children::Cons(
                c(b"c", b"missing", Phase::Active, 0),
                Box::new(Children::Nil)
            ),
            coord(0)
        )
        .is_none()
    );
    assert!(
        initialize(
            Parents::Cons(
                p(b"p", ParentPhase::Open),
                Box::new(Parents::Cons(
                    p(b"p", ParentPhase::Gone),
                    Box::new(Parents::Nil)
                ))
            ),
            Children::Nil,
            coord(0)
        )
        .is_none()
    );
    let ps = Parents::Cons(p(b"p", ParentPhase::Open), Box::new(Parents::Nil));
    assert!(
        initialize(
            ps,
            Children::Cons(
                c(b"c", b"p", Phase::Active, 0),
                Box::new(Children::Cons(
                    c(b"c", b"p", Phase::Terminal, 0),
                    Box::new(Children::Nil)
                ))
            ),
            coord(0)
        )
        .is_none()
    );
}
#[test]
fn other_owner_and_repeat() {
    let ps = Parents::Cons(
        p(b"p", ParentPhase::Open),
        Box::new(Parents::Cons(
            p(b"q", ParentPhase::Open),
            Box::new(Parents::Nil),
        )),
    );
    let cs = Children::Cons(
        c(b"c", b"p", Phase::Active, 4),
        Box::new(Children::Cons(
            c(b"other", b"q", Phase::Active, 5),
            Box::new(Children::Nil),
        )),
    );
    let s = initialize(ps, cs, coord(8)).unwrap();
    if let Outcome::Allowed {
        preparation: Preparation::Ready(a),
        ..
    } = finish(&s, &binding())
    {
        assert_eq!(active_count(&a.state, &id(b"p")), Some(0));
        assert_eq!(active_count(&a.state, &id(b"q")), Some(1));
        assert!(matches!(
            child(&a.state, &id(b"other")).unwrap().phase,
            Phase::Active
        ));
        if let Outcome::Allowed {
            preparation: Preparation::Ready(b),
            ..
        } = finish(&a.state, &binding())
        {
            assert_eq!(active_count(&b.state, &id(b"p")), Some(0));
            assert_eq!(active_count(&b.state, &id(b"q")), Some(1));
        } else {
            panic!("repeat failed")
        }
    } else {
        panic!("finish failed")
    }
}

#[test]
fn complete_normalized_frame() {
    let s = world(Phase::Active, 4, 8, ParentPhase::Abandoned);
    if let Outcome::Allowed {
        assignment,
        preparation: Preparation::Ready(ca),
    } = finish(&s, &binding())
    {
        assert!(id_eq(&assignment.id, &id(b"c")));
        let p = parent(&ca.state, &id(b"p")).unwrap();
        assert!(matches!(p.phase, ParentPhase::Abandoned));
        assert_eq!((p.revision, p.created_at, p.frame), (3, 1, 77));
        let x = coordinate(&ca.state);
        assert_eq!(
            (x.lineage.a, x.lineage.b, x.lineage.c, x.lineage.d),
            (1, 2, 3, 4)
        );
        assert_eq!(
            (x.record.a, x.record.b, x.record.c, x.record.d),
            (10, 11, 12, 13)
        );
        assert_eq!(
            (x.state.a, x.state.b, x.state.c, x.state.d),
            (20, 21, 22, 23)
        );
    } else {
        panic!("finish refused")
    }
}
#[test]
fn empty_world_and_zero_bucket() {
    let empty = initialize(Parents::Nil, Children::Nil, coord(0)).unwrap();
    assert_eq!(active_count(&empty, &id(b"p")), None);
    let zero = initialize(
        Parents::Cons(p(b"p", ParentPhase::Open), Box::new(Parents::Nil)),
        Children::Nil,
        coord(0),
    )
    .unwrap();
    assert_eq!(active_count(&zero, &id(b"p")), Some(0));
}
#[test]
fn repeated_local_updates_match_independent_recount() {
    let mut cs = Children::Nil;
    for n in (0u8..64).rev() {
        cs = Children::Cons(
            c(
                &[n + 1],
                if n % 2 == 0 { b"p" } else { b"q" },
                Phase::Active,
                n as u64,
            ),
            Box::new(cs),
        );
    }
    let ps = Parents::Cons(
        p(b"p", ParentPhase::Open),
        Box::new(Parents::Cons(
            p(b"q", ParentPhase::Open),
            Box::new(Parents::Nil),
        )),
    );
    let mut s = initialize(ps, cs, coord(128)).unwrap();
    for n in 0u8..64 {
        let b = Binding::Requested {
            entity: id(b"Child"),
            id: id(&[n + 1]),
        };
        match finish(&s, &b) {
            Outcome::Allowed {
                preparation: Preparation::Ready(ca),
                ..
            } => s = ca.state,
            _ => panic!("finish failed"),
        }
        let mut p_count = 0;
        let mut q_count = 0;
        for k in 0u8..64 {
            let ch = child(&s, &id(&[k + 1])).unwrap();
            if matches!(ch.phase, Phase::Active) {
                if id_eq(&ch.owner, &id(b"p")) {
                    p_count += 1
                } else {
                    q_count += 1
                }
            }
        }
        assert_eq!(active_count(&s, &id(b"p")), Some(p_count));
        assert_eq!(active_count(&s, &id(b"q")), Some(q_count));
        assert_eq!(position(&s), 129 + n as u64);
    }
}
