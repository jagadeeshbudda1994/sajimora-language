use std::alloc::{alloc, dealloc, Layout};

/// Request Arena: Ephemeral bump-pointer allocation slab per HTTP route.
/// Cursor reset is 1 CPU cycle (`cursor = base`).
#[repr(C)]
pub struct RequestArena {
    pub base: *mut u8,
    pub cursor: *mut u8,
    pub end: *mut u8,
    layout: Layout,
}

impl RequestArena {
    pub fn new(capacity: usize) -> Self {
        let align = 8;
        let layout = Layout::from_size_align(capacity, align).expect("Invalid arena layout");
        unsafe {
            let base = alloc(layout);
            assert!(!base.is_null(), "Failed to allocate RequestArena slab");
            Self {
                base,
                cursor: base,
                end: base.add(capacity),
                layout,
            }
        }
    }

    /// 1-cycle bump-pointer allocation
    #[inline(always)]
    pub fn allocate(&mut self, size: usize, align: usize) -> *mut u8 {
        let current = self.cursor as usize;
        let aligned = (current + (align - 1)) & !(align - 1);
        let next = aligned + size;

        if next <= self.end as usize {
            self.cursor = next as *mut u8;
            aligned as *mut u8
        } else {
            std::ptr::null_mut()
        }
    }

    /// Reset cursor in 1 CPU cycle
    #[inline(always)]
    pub fn reset(&mut self) {
        self.cursor = self.base;
    }

    pub fn used_bytes(&self) -> usize {
        (self.cursor as usize) - (self.base as usize)
    }
}

impl Drop for RequestArena {
    fn drop(&mut self) {
        unsafe {
            dealloc(self.base, self.layout);
        }
    }
}

/// C-ABI export so Cranelift JIT machine code can call arena allocations directly
pub extern "C" fn sjm_arena_alloc(arena: *mut RequestArena, size: usize, align: usize) -> *mut u8 {
    unsafe {
        if arena.is_null() {
            return std::ptr::null_mut();
        }
        (*arena).allocate(size, align)
    }
}
