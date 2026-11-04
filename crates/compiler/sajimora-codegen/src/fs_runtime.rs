// =========================================================================
// Sajimora Compiler Core - Filesystem & Module Loading Runtime Primitives
// Section 5.2: Handle-based TOCTOU-resistant Filesystem Primitives
// =========================================================================

use std::fs::{File, OpenOptions};
use std::io::{Read, Write};
use std::os::windows::io::{FromRawHandle, IntoRawHandle, RawHandle};
use std::path::{Component, Path};

/// Checks if a path string is safe from directory traversal (TOCTOU/jail escape).
/// Fails closed (returns false) if path contains `..`, root escapes, or null bytes.
#[no_mangle]
pub extern "C" fn sjm_path_is_safe(path_ptr: *const u8, len: usize) -> i32 {
    if path_ptr.is_null() || len == 0 || len > 4096 {
        return 0;
    }
    let slice = unsafe { std::slice::from_raw_parts(path_ptr, len) };
    let path_str = match std::str::from_utf8(slice) {
        Ok(s) => s,
        Err(_) => return 0,
    };

    // Reject null bytes
    if path_str.contains('\0') {
        return 0;
    }

    let p = Path::new(path_str);
    for comp in p.components() {
        match comp {
            Component::ParentDir => return 0, // Traversal ".." forbidden
            Component::Prefix(_) => return 0, // Drive prefixes (e.g. C:) forbidden in sandboxed paths
            Component::RootDir => return 0,   // Root slash forbidden
            Component::CurDir | Component::Normal(_) => {}
        }
    }

    // Reject reserved Windows names
    let stem = p.file_stem().and_then(|s| s.to_str()).unwrap_or("");
    let upper = stem.to_ascii_uppercase();
    let reserved = [
        "CON", "PRN", "AUX", "NUL", "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7",
        "COM8", "COM9", "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9",
    ];
    if reserved.contains(&upper.as_str()) {
        return 0;
    }

    1
}

/// Opens a file for reading in binary mode.
/// Returns a raw handle (isize) or -1 on error.
#[no_mangle]
pub extern "C" fn sjm_file_open_read(path_ptr: *const u8, len: usize) -> isize {
    if sjm_path_is_safe(path_ptr, len) == 0 {
        return -1;
    }
    let slice = unsafe { std::slice::from_raw_parts(path_ptr, len) };
    let path_str = match std::str::from_utf8(slice) {
        Ok(s) => s,
        Err(_) => return -1,
    };

    match File::open(path_str) {
        Ok(f) => f.into_raw_handle() as isize,
        Err(_) => -1,
    }
}

/// Opens or creates a file for writing, truncating existing contents.
/// Returns a raw handle (isize) or -1 on error.
#[no_mangle]
pub extern "C" fn sjm_file_open_write(path_ptr: *const u8, len: usize) -> isize {
    if sjm_path_is_safe(path_ptr, len) == 0 {
        return -1;
    }
    let slice = unsafe { std::slice::from_raw_parts(path_ptr, len) };
    let path_str = match std::str::from_utf8(slice) {
        Ok(s) => s,
        Err(_) => return -1,
    };

    match OpenOptions::new()
        .write(true)
        .create(true)
        .truncate(true)
        .open(path_str)
    {
        Ok(f) => f.into_raw_handle() as isize,
        Err(_) => -1,
    }
}

/// Reads up to `max_bytes` into `buf_ptr`.
/// Returns the number of bytes read, or -1 on error.
#[no_mangle]
pub extern "C" fn sjm_file_read(handle: isize, buf_ptr: *mut u8, max_bytes: usize) -> isize {
    if handle <= 0 || buf_ptr.is_null() || max_bytes == 0 {
        return -1;
    }

    let mut file = unsafe { File::from_raw_handle(handle as RawHandle) };
    let buf = unsafe { std::slice::from_raw_parts_mut(buf_ptr, max_bytes) };
    let res = match file.read(buf) {
        Ok(n) => n as isize,
        Err(_) => -1,
    };
    // Relinquish ownership back to raw handle so file is not closed prematurely
    let _ = file.into_raw_handle();
    res
}

/// Writes `byte_count` bytes from `buf_ptr` to the file handle.
/// Returns the number of bytes written, or -1 on error.
#[no_mangle]
pub extern "C" fn sjm_file_write(handle: isize, buf_ptr: *const u8, byte_count: usize) -> isize {
    if handle <= 0 || buf_ptr.is_null() {
        return -1;
    }

    let mut file = unsafe { File::from_raw_handle(handle as RawHandle) };
    let buf = unsafe { std::slice::from_raw_parts(buf_ptr, byte_count) };
    let res = match file.write_all(buf) {
        Ok(()) => byte_count as isize,
        Err(_) => -1,
    };
    let _ = file.into_raw_handle();
    res
}

/// Returns the size in bytes of an opened file handle, or -1 on error.
#[no_mangle]
pub extern "C" fn sjm_file_size(handle: isize) -> isize {
    if handle <= 0 {
        return -1;
    }
    let file = unsafe { File::from_raw_handle(handle as RawHandle) };
    let res = match file.metadata() {
        Ok(m) => m.len() as isize,
        Err(_) => -1,
    };
    let _ = file.into_raw_handle();
    res
}

/// Closes the file handle.
/// Returns 1 on success, 0 on error.
#[no_mangle]
pub extern "C" fn sjm_file_close(handle: isize) -> i32 {
    if handle <= 0 {
        return 0;
    }
    let file = unsafe { File::from_raw_handle(handle as RawHandle) };
    drop(file); // Dropping File closes the underlying OS handle safely
    1
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_path_safety_check() {
        // Safe relative paths
        let safe1 = b"src/module.sjm";
        assert_eq!(sjm_path_is_safe(safe1.as_ptr(), safe1.len()), 1);

        let safe2 = b"config/sub/data.json";
        assert_eq!(sjm_path_is_safe(safe2.as_ptr(), safe2.len()), 1);

        // Path traversal attempts
        let trav1 = b"../secret.txt";
        assert_eq!(sjm_path_is_safe(trav1.as_ptr(), trav1.len()), 0);

        let trav2 = b"modules/../../root.txt";
        assert_eq!(sjm_path_is_safe(trav2.as_ptr(), trav2.len()), 0);

        // Root escapes
        let root1 = b"/etc/passwd";
        assert_eq!(sjm_path_is_safe(root1.as_ptr(), root1.len()), 0);

        let win_dev = b"CON";
        assert_eq!(sjm_path_is_safe(win_dev.as_ptr(), win_dev.len()), 0);
    }

    #[test]
    fn test_file_io_roundtrip() {
        let test_path = b"target/test_file_io.tmp";
        let handle_w = sjm_file_open_write(test_path.as_ptr(), test_path.len());
        assert!(handle_w > 0, "Failed to open write handle");

        let test_data = b"Hello, Sajimora Native Filesystem!";
        let written = sjm_file_write(handle_w, test_data.as_ptr(), test_data.len());
        assert_eq!(written, test_data.len() as isize);

        let sz = sjm_file_size(handle_w);
        assert_eq!(sz, test_data.len() as isize);

        let closed_w = sjm_file_close(handle_w);
        assert_eq!(closed_w, 1);

        // Reopen for read
        let handle_r = sjm_file_open_read(test_path.as_ptr(), test_path.len());
        assert!(handle_r > 0, "Failed to open read handle");

        let mut read_buf = vec![0u8; 64];
        let bytes_read = sjm_file_read(handle_r, read_buf.as_mut_ptr(), read_buf.len());
        assert_eq!(bytes_read, test_data.len() as isize);
        assert_eq!(&read_buf[..bytes_read as usize], test_data);

        let closed_r = sjm_file_close(handle_r);
        assert_eq!(closed_r, 1);

        let _ = std::fs::remove_file("target/test_file_io.tmp");
    }
}
