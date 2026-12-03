#![allow(clippy::unwrap_used, clippy::expect_used)]

mod common;

use behavior_store::conformance::FaultInjector;
use behavior_store::{Backend, InMemoryBackend, Store};
use std::alloc::{GlobalAlloc, Layout, System};
use std::cell::Cell;
use std::sync::Arc;

thread_local! {
    static MEASURING: Cell<bool> = const { Cell::new(false) };
    static ALLOCATIONS: Cell<usize> = const { Cell::new(0) };
}

struct CountAllocations;
#[global_allocator]
static ALLOCATOR: CountAllocations = CountAllocations;

fn note_allocation() {
    let _ = MEASURING.try_with(|active| {
        if active.get() {
            ALLOCATIONS.with(|count| count.set(count.get() + 1));
        }
    });
}

// Every operation forwards the original pointer/layout to System. The observer
// uses constant-initialized thread-local Cells and performs no allocation.
unsafe impl GlobalAlloc for CountAllocations {
    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
        let pointer = unsafe { System.alloc(layout) };
        if !pointer.is_null() {
            note_allocation();
        }
        pointer
    }
    unsafe fn alloc_zeroed(&self, layout: Layout) -> *mut u8 {
        let pointer = unsafe { System.alloc_zeroed(layout) };
        if !pointer.is_null() {
            note_allocation();
        }
        pointer
    }
    unsafe fn dealloc(&self, pointer: *mut u8, layout: Layout) {
        unsafe { System.dealloc(pointer, layout) };
    }
    unsafe fn realloc(&self, pointer: *mut u8, layout: Layout, size: usize) -> *mut u8 {
        let next = unsafe { System.realloc(pointer, layout, size) };
        if !next.is_null() {
            note_allocation();
        }
        next
    }
}

fn measured<T>(body: impl FnOnce() -> T) -> (T, usize) {
    struct Reset;
    impl Drop for Reset {
        fn drop(&mut self) {
            MEASURING.with(|active| active.set(false));
        }
    }
    ALLOCATIONS.with(|count| count.set(0));
    MEASURING.with(|active| assert!(!active.replace(true)));
    let reset = Reset;
    let result = body();
    drop(reset);
    (result, ALLOCATIONS.with(Cell::get))
}

fn committed_store() -> Store<InMemoryBackend> {
    let mut store = common::store();
    let evaluated = common::transfer(&store, "a1", "a2", "1.00", common::T0);
    common::commit(&mut store, evaluated.bundle.as_ref().unwrap());
    store
}

#[test]
fn repeated_immutable_record_reads_do_not_allocate_nested_copies() {
    let store = committed_store();
    let expected = store.backend().record(1).unwrap().unwrap();
    let (_, canary) = measured(|| std::hint::black_box(vec![1u8; 4096]));
    assert!(canary > 0, "allocation observer must detect actual work");
    for _ in 0..32 {
        let (actual, allocations) =
            measured(|| std::hint::black_box(store.backend().record_shared(1).unwrap().unwrap()));
        assert_eq!(*actual, expected);
        assert_eq!(allocations, 0, "immutable record read copied owned data");
    }
}

#[test]
fn owned_and_shared_consumer_mutation_cannot_change_retained_history() {
    let store = committed_store();
    let expected = store.backend().record(1).unwrap().unwrap();
    let history = store.current_history().unwrap();
    let mut owned = store.backend().record(1).unwrap().unwrap();
    owned.previous_record = "changed owned consumer".into();
    let mut shared = store.backend().record_shared(1).unwrap().unwrap();
    let held = Arc::clone(&shared);
    Arc::make_mut(&mut shared).previous_record = "changed shared consumer".into();
    assert_eq!(*held, expected);
    assert_eq!(store.backend().record(1).unwrap().unwrap(), expected);
    assert_eq!(store.current_history().unwrap(), history);
}

#[test]
fn unchanged_host_default_observes_each_fresh_record_read() {
    let store = committed_store();
    // This existing wrapper implements only record(), exercising the default
    // new method without changing a host's implementation or interceptors.
    let mut legacy = FaultInjector::new(store.backend().clone());
    let old = legacy.record_shared(1).unwrap().unwrap();
    assert_eq!(*old, store.backend().record(1).unwrap().unwrap());
    assert!(legacy.record_shared(0).unwrap().is_none());
    legacy.inner = InMemoryBackend::new();
    assert!(legacy.record_shared(1).unwrap().is_none());
    assert_eq!(*old, store.backend().record(1).unwrap().unwrap());
}
