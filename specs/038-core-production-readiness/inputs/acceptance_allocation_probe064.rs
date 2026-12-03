// Diagnostic process-wide allocation requests; not live memory or copied bytes.
use std::alloc::{GlobalAlloc, Layout, System};
use std::sync::atomic::{AtomicU64, Ordering::Relaxed};

static CORE064_ALLOCS: AtomicU64 = AtomicU64::new(0);
static CORE064_BYTES: AtomicU64 = AtomicU64::new(0);
static CORE064_REALLOCS: AtomicU64 = AtomicU64::new(0);
static CORE064_REALLOC_BYTES: AtomicU64 = AtomicU64::new(0);
struct Core064Allocator;
#[global_allocator]
static CORE064_ALLOCATOR: Core064Allocator = Core064Allocator;

unsafe impl GlobalAlloc for Core064Allocator {
    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
        let pointer = unsafe { System.alloc(layout) };
        if !pointer.is_null() {
            CORE064_ALLOCS.fetch_add(1, Relaxed);
            CORE064_BYTES.fetch_add(layout.size() as u64, Relaxed);
        }
        pointer
    }
    unsafe fn alloc_zeroed(&self, layout: Layout) -> *mut u8 {
        let pointer = unsafe { System.alloc_zeroed(layout) };
        if !pointer.is_null() {
            CORE064_ALLOCS.fetch_add(1, Relaxed);
            CORE064_BYTES.fetch_add(layout.size() as u64, Relaxed);
        }
        pointer
    }
    unsafe fn dealloc(&self, pointer: *mut u8, layout: Layout) {
        unsafe { System.dealloc(pointer, layout) };
    }
    unsafe fn realloc(&self, pointer: *mut u8, layout: Layout, size: usize) -> *mut u8 {
        let next = unsafe { System.realloc(pointer, layout, size) };
        if !next.is_null() {
            CORE064_REALLOCS.fetch_add(1, Relaxed);
            CORE064_REALLOC_BYTES.fetch_add(size as u64, Relaxed);
        }
        next
    }
}

#[derive(Clone, Copy, serde::Serialize)]
struct Core064Allocations {
    allocation_calls: u64,
    allocated_bytes: u64,
    reallocation_calls: u64,
    reallocation_requested_bytes: u64,
}
fn core064_allocations() -> Core064Allocations {
    Core064Allocations {
        allocation_calls: CORE064_ALLOCS.load(Relaxed),
        allocated_bytes: CORE064_BYTES.load(Relaxed),
        reallocation_calls: CORE064_REALLOCS.load(Relaxed),
        reallocation_requested_bytes: CORE064_REALLOC_BYTES.load(Relaxed),
    }
}
fn core064_since(before: Core064Allocations) -> Core064Allocations {
    let after = core064_allocations();
    Core064Allocations {
        allocation_calls: after.allocation_calls - before.allocation_calls,
        allocated_bytes: after.allocated_bytes - before.allocated_bytes,
        reallocation_calls: after.reallocation_calls - before.reallocation_calls,
        reallocation_requested_bytes: after.reallocation_requested_bytes - before.reallocation_requested_bytes,
    }
}
fn core064_allocation_canary() {
    let before = core064_allocations();
    let mut bytes = std::hint::black_box(Vec::<u8>::with_capacity(16));
    bytes.push(1);
    bytes.reserve_exact(4096);
    std::hint::black_box(&bytes);
    let delta = core064_since(before);
    assert!(delta.allocation_calls >= 1 && delta.allocated_bytes >= 16);
    assert!(delta.reallocation_calls >= 1 && delta.reallocation_requested_bytes >= 4097);
}
