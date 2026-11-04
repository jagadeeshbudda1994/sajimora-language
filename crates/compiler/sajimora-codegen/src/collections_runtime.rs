//! Sajimora Dynamic Collections Native Runtime
//!
//! Implements Section 3.4 ("Collections and memory") of the Sajimora Specification:
//! - Resizable dynamic arrays (SjmList): push, pop, get, set, clear, free, bounds checking
//! - Hash Map (SjmMap): open-addressing hash table with Robin Hood / linear probing,
//!   insert, get, contains, remove, len, free
//! - Zero external runtime dependencies

use std::alloc::{alloc, dealloc, realloc, Layout};

/// Dynamic resizable array.
#[repr(C)]
#[derive(Debug)]
pub struct SjmList {
    pub ptr: *mut i64,
    pub len: i64,
    pub cap: i64,
}

/// Key-value entry in SjmMap.
#[repr(C)]
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct SjmMapEntry {
    pub key: i64,
    pub value: i64,
    pub is_occupied: u8,
}

/// Dynamic open-addressing hash map.
#[repr(C)]
#[derive(Debug)]
pub struct SjmMap {
    pub entries: *mut SjmMapEntry,
    pub count: i64,
    pub capacity: i64,
}

// ---------------------------------------------------------------------------
// SjmList Operations
// ---------------------------------------------------------------------------

#[no_mangle]
pub unsafe extern "C" fn sjm_list_create(capacity: i64) -> *mut SjmList {
    let cap = if capacity <= 0 { 8 } else { capacity as usize };
    let layout = Layout::array::<i64>(cap).unwrap_or(Layout::new::<i64>());
    let ptr = alloc(layout) as *mut i64;
    let list = Box::new(SjmList {
        ptr,
        len: 0,
        cap: cap as i64,
    });
    Box::into_raw(list)
}

#[no_mangle]
pub unsafe extern "C" fn sjm_list_append(list: *mut SjmList, val: i64) {
    if list.is_null() {
        return;
    }
    let s = &mut *list;
    if s.len >= s.cap {
        let new_cap = (s.cap * 2).max(8) as usize;
        let old_layout = Layout::array::<i64>(s.cap as usize).unwrap();
        s.ptr = realloc(s.ptr as *mut u8, old_layout, new_cap * std::mem::size_of::<i64>()) as *mut i64;
        s.cap = new_cap as i64;
    }
    *s.ptr.add(s.len as usize) = val;
    s.len += 1;
}

#[no_mangle]
pub unsafe extern "C" fn sjm_list_pop_val(list: *mut SjmList) -> i64 {
    if list.is_null() || (*list).len <= 0 {
        return 0;
    }
    let s = &mut *list;
    s.len -= 1;
    *s.ptr.add(s.len as usize)
}

#[no_mangle]
pub unsafe extern "C" fn sjm_list_set_val(list: *mut SjmList, idx: i64, val: i64) -> i64 {
    if list.is_null() || idx < 0 || idx >= (*list).len {
        return 0;
    }
    *(*list).ptr.add(idx as usize) = val;
    1
}

#[no_mangle]
pub unsafe extern "C" fn sjm_list_clear_all(list: *mut SjmList) {
    if !list.is_null() {
        (*list).len = 0;
    }
}

#[no_mangle]
pub unsafe extern "C" fn sjm_list_destroy(list: *mut SjmList) {
    if !list.is_null() {
        let boxed = Box::from_raw(list);
        if !boxed.ptr.is_null() && boxed.cap > 0 {
            let layout = Layout::array::<i64>(boxed.cap as usize).unwrap();
            dealloc(boxed.ptr as *mut u8, layout);
        }
    }
}

// ---------------------------------------------------------------------------
// SjmMap Operations (Linear Probing Hash Map)
// ---------------------------------------------------------------------------

#[inline]
fn hash_int(key: i64) -> usize {
    // 64-bit integer mix hash (Murmur3 style)
    let mut x = key as u64;
    x ^= x >> 33;
    x = x.wrapping_mul(0xff51afd7ed558ccd);
    x ^= x >> 33;
    x = x.wrapping_mul(0xc4ceb9fe1a85ec53);
    x ^= x >> 33;
    x as usize
}

#[no_mangle]
pub unsafe extern "C" fn sjm_map_create(capacity: i64) -> *mut SjmMap {
    let cap = if capacity <= 0 { 16 } else { (capacity as usize).max(16) };
    let layout = Layout::array::<SjmMapEntry>(cap).unwrap();
    let entries = alloc(layout) as *mut SjmMapEntry;
    for i in 0..cap {
        *entries.add(i) = SjmMapEntry {
            key: 0,
            value: 0,
            is_occupied: 0,
        };
    }
    let map = Box::new(SjmMap {
        entries,
        count: 0,
        capacity: cap as i64,
    });
    Box::into_raw(map)
}

#[no_mangle]
pub unsafe extern "C" fn sjm_map_put(map: *mut SjmMap, key: i64, value: i64) {
    if map.is_null() {
        return;
    }
    let s = &mut *map;
    // Resize if load factor >= 0.70
    if (s.count + 1) * 10 >= s.capacity * 7 {
        let old_cap = s.capacity as usize;
        let new_cap = old_cap * 2;
        let new_layout = Layout::array::<SjmMapEntry>(new_cap).unwrap();
        let new_entries = alloc(new_layout) as *mut SjmMapEntry;
        for i in 0..new_cap {
            *new_entries.add(i) = SjmMapEntry {
                key: 0,
                value: 0,
                is_occupied: 0,
            };
        }

        // Rehash all entries
        for i in 0..old_cap {
            let entry = &*s.entries.add(i);
            if entry.is_occupied == 1 {
                let mut idx = hash_int(entry.key) % new_cap;
                while (*new_entries.add(idx)).is_occupied == 1 {
                    idx = (idx + 1) % new_cap;
                }
                *new_entries.add(idx) = *entry;
            }
        }

        let old_layout = Layout::array::<SjmMapEntry>(old_cap).unwrap();
        dealloc(s.entries as *mut u8, old_layout);
        s.entries = new_entries;
        s.capacity = new_cap as i64;
    }

    let cap = s.capacity as usize;
    let mut idx = hash_int(key) % cap;
    while (*s.entries.add(idx)).is_occupied == 1 {
        if (*s.entries.add(idx)).key == key {
            (*s.entries.add(idx)).value = value;
            return;
        }
        idx = (idx + 1) % cap;
    }

    *s.entries.add(idx) = SjmMapEntry {
        key,
        value,
        is_occupied: 1,
    };
    s.count += 1;
}

#[no_mangle]
pub unsafe extern "C" fn sjm_map_fetch(map: *const SjmMap, key: i64, default_val: i64) -> i64 {
    if map.is_null() || (*map).count == 0 {
        return default_val;
    }
    let cap = (*map).capacity as usize;
    let mut idx = hash_int(key) % cap;
    let start = idx;

    loop {
        let entry = &*(*map).entries.add(idx);
        if entry.is_occupied == 0 {
            return default_val;
        }
        if entry.key == key {
            return entry.value;
        }
        idx = (idx + 1) % cap;
        if idx == start {
            break;
        }
    }
    default_val
}

#[no_mangle]
pub unsafe extern "C" fn sjm_map_has_key(map: *const SjmMap, key: i64) -> i64 {
    if map.is_null() || (*map).count == 0 {
        return 0;
    }
    let cap = (*map).capacity as usize;
    let mut idx = hash_int(key) % cap;
    let start = idx;

    loop {
        let entry = &*(*map).entries.add(idx);
        if entry.is_occupied == 0 {
            return 0;
        }
        if entry.key == key {
            return 1;
        }
        idx = (idx + 1) % cap;
        if idx == start {
            break;
        }
    }
    0
}

#[no_mangle]
pub unsafe extern "C" fn sjm_map_total(map: *const SjmMap) -> i64 {
    if map.is_null() {
        return 0;
    }
    (*map).count
}

#[no_mangle]
pub unsafe extern "C" fn sjm_map_drop_entry(map: *mut SjmMap, key: i64) -> i64 {
    if map.is_null() || (*map).count == 0 {
        return 0;
    }
    let s = &mut *map;
    let cap = s.capacity as usize;
    let mut idx = hash_int(key) % cap;
    let start = idx;

    loop {
        let entry = &mut *s.entries.add(idx);
        if entry.is_occupied == 0 {
            return 0;
        }
        if entry.key == key {
            // Delete and rehash subsequent cluster
            entry.is_occupied = 0;
            s.count -= 1;

            let mut next = (idx + 1) % cap;
            while (*s.entries.add(next)).is_occupied == 1 {
                let to_rehash = *s.entries.add(next);
                (*s.entries.add(next)).is_occupied = 0;
                s.count -= 1;
                sjm_map_put(map, to_rehash.key, to_rehash.value);
                next = (next + 1) % cap;
            }
            return 1;
        }
        idx = (idx + 1) % cap;
        if idx == start {
            break;
        }
    }
    0
}

#[no_mangle]
pub unsafe extern "C" fn sjm_map_destroy(map: *mut SjmMap) {
    if !map.is_null() {
        let boxed = Box::from_raw(map);
        if !boxed.entries.is_null() && boxed.capacity > 0 {
            let layout = Layout::array::<SjmMapEntry>(boxed.capacity as usize).unwrap();
            dealloc(boxed.entries as *mut u8, layout);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_sjm_list_dynamic_operations() {
        unsafe {
            let list = sjm_list_create(4);
            assert_eq!((*list).len, 0);
            assert_eq!((*list).cap, 4);

            for i in 1..=10 {
                sjm_list_append(list, i * 10);
            }
            assert_eq!((*list).len, 10);
            assert!((*list).cap >= 10);

            assert_eq!(*(*list).ptr.add(0), 10);
            assert_eq!(*(*list).ptr.add(9), 100);

            // Pop
            let popped = sjm_list_pop_val(list);
            assert_eq!(popped, 100);
            assert_eq!((*list).len, 9);

            // Set
            assert_eq!(sjm_list_set_val(list, 0, 999), 1);
            assert_eq!(*(*list).ptr.add(0), 999);

            // Clear
            sjm_list_clear_all(list);
            assert_eq!((*list).len, 0);

            sjm_list_destroy(list);
        }
    }

    #[test]
    fn test_sjm_map_dynamic_operations() {
        unsafe {
            let map = sjm_map_create(8);
            assert_eq!(sjm_map_total(map), 0);

            // Insert
            sjm_map_put(map, 101, 1001);
            sjm_map_put(map, 102, 1002);
            sjm_map_put(map, 103, 1003);
            assert_eq!(sjm_map_total(map), 3);

            // Contains & Fetch
            assert_eq!(sjm_map_has_key(map, 101), 1);
            assert_eq!(sjm_map_has_key(map, 999), 0);
            assert_eq!(sjm_map_fetch(map, 102, -1), 1002);
            assert_eq!(sjm_map_fetch(map, 999, -1), -1);

            // Update
            sjm_map_put(map, 102, 2002);
            assert_eq!(sjm_map_fetch(map, 102, -1), 2002);
            assert_eq!(sjm_map_total(map), 3);

            // Trigger rehash
            for i in 200..230 {
                sjm_map_put(map, i, i * 10);
            }
            assert_eq!(sjm_map_total(map), 33);
            assert_eq!(sjm_map_fetch(map, 215, -1), 2150);
            assert_eq!(sjm_map_fetch(map, 101, -1), 1001);

            // Remove
            assert_eq!(sjm_map_drop_entry(map, 101), 1);
            assert_eq!(sjm_map_has_key(map, 101), 0);
            assert_eq!(sjm_map_total(map), 32);

            sjm_map_destroy(map);
        }
    }
}
