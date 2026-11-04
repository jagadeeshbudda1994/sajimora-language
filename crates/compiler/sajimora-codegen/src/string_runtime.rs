//! Sajimora String and Byte-Buffer Native Runtime Primitives
//!
//! Implements Section 3.3 ("Strings and text are a compiler prerequisite")
//! of the Sajimora Specification:
//! - UTF-8 string representation with explicit byte capacity and length
//! - String literals, concatenation, slicing, search, equality, integer conversion
//! - Dynamic byte buffers with push, indexing, and conversion to/from strings
//! - Zero external runtime dependencies

use std::alloc::{alloc, dealloc, realloc, Layout};
use std::slice;

/// Native UTF-8 string layout.
#[repr(C)]
#[derive(Debug)]
pub struct SjmString {
    pub ptr: *mut u8,
    pub len: i64,
    pub cap: i64,
}

/// Native raw byte buffer layout.
#[repr(C)]
#[derive(Debug)]
pub struct SjmBytes {
    pub ptr: *mut u8,
    pub len: i64,
    pub cap: i64,
}

#[inline]
unsafe fn alloc_buffer(capacity: usize) -> *mut u8 {
    let layout = Layout::array::<u8>(capacity).unwrap_or(Layout::new::<u8>());
    alloc(layout)
}

#[inline]
unsafe fn dealloc_buffer(ptr: *mut u8, capacity: usize) {
    if !ptr.is_null() && capacity > 0 {
        let layout = Layout::array::<u8>(capacity).unwrap_or(Layout::new::<u8>());
        dealloc(ptr, layout);
    }
}

// ---------------------------------------------------------------------------
// SjmString C-ABI Functions
// ---------------------------------------------------------------------------

#[no_mangle]
pub unsafe extern "C" fn sjm_string_new(capacity: i64) -> *mut SjmString {
    let cap = if capacity <= 0 { 16 } else { capacity as usize };
    let ptr = alloc_buffer(cap);
    let s = Box::new(SjmString {
        ptr,
        len: 0,
        cap: cap as i64,
    });
    Box::into_raw(s)
}

#[no_mangle]
pub unsafe extern "C" fn sjm_string_from_utf8(raw_ptr: *const u8, byte_len: i64) -> *mut SjmString {
    if raw_ptr.is_null() || byte_len <= 0 {
        return sjm_string_new(16);
    }
    let len = byte_len as usize;
    let cap = (len + 1).max(16);
    let ptr = alloc_buffer(cap);
    std::ptr::copy_nonoverlapping(raw_ptr, ptr, len);
    *ptr.add(len) = 0; // null-terminate for C compatibility
    let s = Box::new(SjmString {
        ptr,
        len: byte_len,
        cap: cap as i64,
    });
    Box::into_raw(s)
}

#[no_mangle]
pub unsafe extern "C" fn sjm_string_len(s: *const SjmString) -> i64 {
    if s.is_null() {
        return 0;
    }
    (*s).len
}

#[no_mangle]
pub unsafe extern "C" fn sjm_string_get_byte(s: *const SjmString, index: i64) -> i64 {
    if s.is_null() || index < 0 || index >= (*s).len {
        return -1;
    }
    *(*s).ptr.add(index as usize) as i64
}

#[no_mangle]
pub unsafe extern "C" fn sjm_string_concat(s1: *const SjmString, s2: *const SjmString) -> *mut SjmString {
    let len1 = if s1.is_null() { 0 } else { (*s1).len as usize };
    let len2 = if s2.is_null() { 0 } else { (*s2).len as usize };
    let total_len = len1 + len2;
    let cap = (total_len + 1).max(16);
    let ptr = alloc_buffer(cap);

    if len1 > 0 {
        std::ptr::copy_nonoverlapping((*s1).ptr, ptr, len1);
    }
    if len2 > 0 {
        std::ptr::copy_nonoverlapping((*s2).ptr, ptr.add(len1), len2);
    }
    *ptr.add(total_len) = 0;

    let s = Box::new(SjmString {
        ptr,
        len: total_len as i64,
        cap: cap as i64,
    });
    Box::into_raw(s)
}

#[no_mangle]
pub unsafe extern "C" fn sjm_string_slice(s: *const SjmString, start: i64, end: i64) -> *mut SjmString {
    if s.is_null() {
        return sjm_string_new(16);
    }
    let total_len = (*s).len;
    let clamped_start = start.clamp(0, total_len) as usize;
    let clamped_end = end.clamp(clamped_start as i64, total_len) as usize;
    let slice_len = clamped_end - clamped_start;

    let cap = (slice_len + 1).max(16);
    let ptr = alloc_buffer(cap);
    if slice_len > 0 {
        std::ptr::copy_nonoverlapping((*s).ptr.add(clamped_start), ptr, slice_len);
    }
    *ptr.add(slice_len) = 0;

    let res = Box::new(SjmString {
        ptr,
        len: slice_len as i64,
        cap: cap as i64,
    });
    Box::into_raw(res)
}

#[no_mangle]
pub unsafe extern "C" fn sjm_string_eq(s1: *const SjmString, s2: *const SjmString) -> i64 {
    if s1 == s2 {
        return 1;
    }
    if s1.is_null() || s2.is_null() {
        return 0;
    }
    let len1 = (*s1).len as usize;
    let len2 = (*s2).len as usize;
    if len1 != len2 {
        return 0;
    }
    let slice1 = slice::from_raw_parts((*s1).ptr, len1);
    let slice2 = slice::from_raw_parts((*s2).ptr, len2);
    if slice1 == slice2 {
        1
    } else {
        0
    }
}

#[no_mangle]
pub unsafe extern "C" fn sjm_string_find(s: *const SjmString, needle: *const SjmString) -> i64 {
    if s.is_null() || needle.is_null() {
        return -1;
    }
    let s_len = (*s).len as usize;
    let n_len = (*needle).len as usize;
    if n_len == 0 {
        return 0;
    }
    if n_len > s_len {
        return -1;
    }
    let s_slice = slice::from_raw_parts((*s).ptr, s_len);
    let n_slice = slice::from_raw_parts((*needle).ptr, n_len);

    for i in 0..=(s_len - n_len) {
        if &s_slice[i..i + n_len] == n_slice {
            return i as i64;
        }
    }
    -1
}

#[no_mangle]
pub unsafe extern "C" fn sjm_string_parse_int(s: *const SjmString) -> i64 {
    if s.is_null() || (*s).len == 0 {
        return 0;
    }
    let bytes = slice::from_raw_parts((*s).ptr, (*s).len as usize);
    if let Ok(text) = std::str::from_utf8(bytes) {
        text.trim().parse::<i64>().unwrap_or(0)
    } else {
        0
    }
}

#[no_mangle]
pub unsafe extern "C" fn sjm_string_from_int(val: i64) -> *mut SjmString {
    let text = val.to_string();
    sjm_string_from_utf8(text.as_ptr(), text.len() as i64)
}

#[no_mangle]
pub unsafe extern "C" fn sjm_string_free(s: *mut SjmString) {
    if !s.is_null() {
        let boxed = Box::from_raw(s);
        dealloc_buffer(boxed.ptr, boxed.cap as usize);
    }
}

// ---------------------------------------------------------------------------
// SjmBytes C-ABI Functions
// ---------------------------------------------------------------------------

#[no_mangle]
pub unsafe extern "C" fn sjm_bytes_new(capacity: i64) -> *mut SjmBytes {
    let cap = if capacity <= 0 { 32 } else { capacity as usize };
    let ptr = alloc_buffer(cap);
    let b = Box::new(SjmBytes {
        ptr,
        len: 0,
        cap: cap as i64,
    });
    Box::into_raw(b)
}

#[no_mangle]
pub unsafe extern "C" fn sjm_bytes_push(b: *mut SjmBytes, byte_val: i64) {
    if b.is_null() {
        return;
    }
    let s = &mut *b;
    if s.len >= s.cap {
        let new_cap = (s.cap * 2).max(32) as usize;
        let old_layout = Layout::array::<u8>(s.cap as usize).unwrap();
        s.ptr = realloc(s.ptr, old_layout, new_cap);
        s.cap = new_cap as i64;
    }
    *s.ptr.add(s.len as usize) = (byte_val & 0xFF) as u8;
    s.len += 1;
}

#[no_mangle]
pub unsafe extern "C" fn sjm_bytes_get(b: *const SjmBytes, index: i64) -> i64 {
    if b.is_null() || index < 0 || index >= (*b).len {
        return -1;
    }
    *(*b).ptr.add(index as usize) as i64
}

#[no_mangle]
pub unsafe extern "C" fn sjm_bytes_len(b: *const SjmBytes) -> i64 {
    if b.is_null() {
        return 0;
    }
    (*b).len
}

#[no_mangle]
pub unsafe extern "C" fn sjm_bytes_to_string(b: *const SjmBytes) -> *mut SjmString {
    if b.is_null() {
        return sjm_string_new(16);
    }
    sjm_string_from_utf8((*b).ptr, (*b).len)
}

#[no_mangle]
pub unsafe extern "C" fn sjm_bytes_from_string(s: *const SjmString) -> *mut SjmBytes {
    if s.is_null() {
        return sjm_bytes_new(32);
    }
    let len = (*s).len as usize;
    let cap = len.max(32);
    let ptr = alloc_buffer(cap);
    if len > 0 {
        std::ptr::copy_nonoverlapping((*s).ptr, ptr, len);
    }
    let b = Box::new(SjmBytes {
        ptr,
        len: (*s).len,
        cap: cap as i64,
    });
    Box::into_raw(b)
}

#[no_mangle]
pub unsafe extern "C" fn sjm_bytes_free(b: *mut SjmBytes) {
    if !b.is_null() {
        let boxed = Box::from_raw(b);
        dealloc_buffer(boxed.ptr, boxed.cap as usize);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_sjm_string_lifecycle_and_ops() {
        unsafe {
            let s1 = sjm_string_from_utf8(b"Hello, ".as_ptr(), 7);
            let s2 = sjm_string_from_utf8(b"Sajimora!".as_ptr(), 9);
            assert_eq!(sjm_string_len(s1), 7);
            assert_eq!(sjm_string_len(s2), 9);

            // Concat
            let s3 = sjm_string_concat(s1, s2);
            assert_eq!(sjm_string_len(s3), 16);

            // Equality
            let expected = sjm_string_from_utf8(b"Hello, Sajimora!".as_ptr(), 16);
            assert_eq!(sjm_string_eq(s3, expected), 1);
            assert_eq!(sjm_string_eq(s1, s2), 0);

            // Slice
            let sliced = sjm_string_slice(s3, 7, 15);
            let sajimora = sjm_string_from_utf8(b"Sajimora".as_ptr(), 8);
            assert_eq!(sjm_string_eq(sliced, sajimora), 1);

            // Find
            let needle = sjm_string_from_utf8(b"Sajimora".as_ptr(), 8);
            assert_eq!(sjm_string_find(s3, needle), 7);
            let not_found = sjm_string_from_utf8(b"Rust".as_ptr(), 4);
            assert_eq!(sjm_string_find(s3, not_found), -1);

            // Integer parse and formatting
            let num_str = sjm_string_from_utf8(b"4242".as_ptr(), 4);
            assert_eq!(sjm_string_parse_int(num_str), 4242);
            let formatted = sjm_string_from_int(12345);
            assert_eq!(sjm_string_parse_int(formatted), 12345);

            sjm_string_free(s1);
            sjm_string_free(s2);
            sjm_string_free(s3);
            sjm_string_free(expected);
            sjm_string_free(sliced);
            sjm_string_free(sajimora);
            sjm_string_free(needle);
            sjm_string_free(not_found);
            sjm_string_free(num_str);
            sjm_string_free(formatted);
        }
    }

    #[test]
    fn test_sjm_bytes_lifecycle_and_conversion() {
        unsafe {
            let b = sjm_bytes_new(8);
            sjm_bytes_push(b, b'S' as i64);
            sjm_bytes_push(b, b'j' as i64);
            sjm_bytes_push(b, b'm' as i64);
            assert_eq!(sjm_bytes_len(b), 3);
            assert_eq!(sjm_bytes_get(b, 0), b'S' as i64);
            assert_eq!(sjm_bytes_get(b, 1), b'j' as i64);
            assert_eq!(sjm_bytes_get(b, 2), b'm' as i64);
            assert_eq!(sjm_bytes_get(b, 3), -1);

            // Convert to string
            let s = sjm_bytes_to_string(b);
            assert_eq!(sjm_string_len(s), 3);
            let expected = sjm_string_from_utf8(b"Sjm".as_ptr(), 3);
            assert_eq!(sjm_string_eq(s, expected), 1);

            // Convert string back to bytes
            let b2 = sjm_bytes_from_string(s);
            assert_eq!(sjm_bytes_len(b2), 3);
            assert_eq!(sjm_bytes_get(b2, 0), b'S' as i64);

            sjm_bytes_free(b);
            sjm_bytes_free(b2);
            sjm_string_free(s);
            sjm_string_free(expected);
        }
    }
}
