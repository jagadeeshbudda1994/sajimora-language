// =========================================================================
// Sajimora Compiler Core - Networking & Socket Runtime Primitives
// Section 6.1: TCP Client/Server & Network Foundation
// =========================================================================

use std::io::{Read, Write};
use std::net::{TcpListener, TcpStream};
use std::sync::Mutex;
use std::time::Duration;

pub struct SocketEntry {
    stream: Option<TcpStream>,
    listener: Option<TcpListener>,
}

static SOCKET_TABLE: Mutex<Vec<Option<SocketEntry>>> = Mutex::new(Vec::new());

fn allocate_fd(entry: SocketEntry) -> isize {
    let mut table = SOCKET_TABLE.lock().unwrap();
    for (i, slot) in table.iter_mut().enumerate() {
        if slot.is_none() {
            *slot = Some(entry);
            return (i + 1) as isize;
        }
    }
    table.push(Some(entry));
    table.len() as isize
}

/// Connects to a remote TCP host:port with a timeout.
/// Returns a socket descriptor (> 0) or -1 on failure.
#[no_mangle]
pub extern "C" fn sjm_net_tcp_connect(
    host_ptr: *const u8,
    host_len: usize,
    port: u16,
    timeout_ms: u32,
) -> isize {
    if host_ptr.is_null() || host_len == 0 || host_len > 256 {
        return -1;
    }
    let slice = unsafe { std::slice::from_raw_parts(host_ptr, host_len) };
    let host_str = match std::str::from_utf8(slice) {
        Ok(s) => s,
        Err(_) => return -1,
    };

    let addr = format!("{}:{}", host_str, port);
    let timeout = Duration::from_millis(timeout_ms as u64);

    let stream = match host_str.parse::<std::net::IpAddr>() {
        Ok(ip) => {
            let socket_addr = std::net::SocketAddr::new(ip, port);
            TcpStream::connect_timeout(&socket_addr, timeout)
        }
        Err(_) => {
            // Resolve hostname
            use std::net::ToSocketAddrs;
            match addr.to_socket_addrs() {
                Ok(mut iter) => match iter.next() {
                    Some(sa) => TcpStream::connect_timeout(&sa, timeout),
                    None => return -1,
                },
                Err(_) => return -1,
            }
        }
    };

    match stream {
        Ok(s) => {
            let _ = s.set_read_timeout(Some(timeout));
            let _ = s.set_write_timeout(Some(timeout));
            let _ = s.set_nodelay(true);
            allocate_fd(SocketEntry {
                stream: Some(s),
                listener: None,
            })
        }
        Err(_) => -1,
    }
}

/// Binds and listens on a local address and port.
/// Returns a listener descriptor (> 0) or -1 on failure.
#[no_mangle]
pub extern "C" fn sjm_net_tcp_listen(
    addr_ptr: *const u8,
    addr_len: usize,
    port: u16,
) -> isize {
    let addr_str = if addr_ptr.is_null() || addr_len == 0 {
        "127.0.0.1"
    } else {
        let slice = unsafe { std::slice::from_raw_parts(addr_ptr, addr_len) };
        match std::str::from_utf8(slice) {
            Ok(s) => s,
            Err(_) => return -1,
        }
    };

    let bind_target = format!("{}:{}", addr_str, port);
    match TcpListener::bind(&bind_target) {
        Ok(l) => allocate_fd(SocketEntry {
            stream: None,
            listener: Some(l),
        }),
        Err(_) => -1,
    }
}

/// Accepts an incoming connection on a listener.
/// Returns a new stream descriptor (> 0) or -1 on failure.
#[no_mangle]
pub extern "C" fn sjm_net_tcp_accept(listener_fd: isize) -> isize {
    if listener_fd <= 0 {
        return -1;
    }
    let listener = {
        let table = SOCKET_TABLE.lock().unwrap();
        let idx = (listener_fd - 1) as usize;
        match table.get(idx).and_then(|opt| opt.as_ref()) {
            Some(entry) => match &entry.listener {
                Some(l) => match l.try_clone() {
                    Ok(cloned) => cloned,
                    Err(_) => return -1,
                },
                None => return -1,
            },
            None => return -1,
        }
    };

    match listener.accept() {
        Ok((stream, _)) => {
            let _ = stream.set_nodelay(true);
            allocate_fd(SocketEntry {
                stream: Some(stream),
                listener: None,
            })
        }
        Err(_) => -1,
    }
}

/// Sends `len` bytes from `buf` to the open socket.
/// Returns the number of bytes written, or -1 on error.
#[no_mangle]
pub extern "C" fn sjm_net_tcp_send(socket_fd: isize, buf: *const u8, len: usize) -> isize {
    if socket_fd <= 0 || buf.is_null() {
        return -1;
    }
    let data = unsafe { std::slice::from_raw_parts(buf, len) };
    let mut stream = {
        let table = SOCKET_TABLE.lock().unwrap();
        let idx = (socket_fd - 1) as usize;
        match table.get(idx).and_then(|opt| opt.as_ref()) {
            Some(entry) => match &entry.stream {
                Some(s) => match s.try_clone() {
                    Ok(cloned) => cloned,
                    Err(_) => return -1,
                },
                None => return -1,
            },
            None => return -1,
        }
    };

    match stream.write_all(data) {
        Ok(()) => len as isize,
        Err(_) => -1,
    }
}

/// Receives up to `max_len` bytes into `buf` from the open socket.
/// Returns the number of bytes read, 0 on EOF, or -1 on error.
#[no_mangle]
pub extern "C" fn sjm_net_tcp_recv(socket_fd: isize, buf: *mut u8, max_len: usize) -> isize {
    if socket_fd <= 0 || buf.is_null() || max_len == 0 {
        return -1;
    }
    let data = unsafe { std::slice::from_raw_parts_mut(buf, max_len) };
    let mut stream = {
        let table = SOCKET_TABLE.lock().unwrap();
        let idx = (socket_fd - 1) as usize;
        match table.get(idx).and_then(|opt| opt.as_ref()) {
            Some(entry) => match &entry.stream {
                Some(s) => match s.try_clone() {
                    Ok(cloned) => cloned,
                    Err(_) => return -1,
                },
                None => return -1,
            },
            None => return -1,
        }
    };

    match stream.read(data) {
        Ok(n) => n as isize,
        Err(_) => -1,
    }
}

/// Closes the socket or listener.
/// Returns 1 on success, 0 on invalid descriptor.
#[no_mangle]
pub extern "C" fn sjm_net_tcp_close(socket_fd: isize) -> i32 {
    if socket_fd <= 0 {
        return 0;
    }
    let mut table = SOCKET_TABLE.lock().unwrap();
    let idx = (socket_fd - 1) as usize;
    if idx < table.len() && table[idx].is_some() {
        table[idx] = None;
        1
    } else {
        0
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_tcp_loopback_roundtrip() {
        // Start listener on ephemeral loopback port
        let l_fd = sjm_net_tcp_listen(std::ptr::null(), 0, 0);
        assert!(l_fd > 0, "Failed to create listener");

        let port = {
            let table = SOCKET_TABLE.lock().unwrap();
            let entry = table[(l_fd - 1) as usize].as_ref().unwrap();
            entry.listener.as_ref().unwrap().local_addr().unwrap().port()
        };

        // Spawn client thread
        let handle = std::thread::spawn(move || {
            let host = b"127.0.0.1";
            let c_fd = sjm_net_tcp_connect(host.as_ptr(), host.len(), port, 10000);
            assert!(c_fd > 0, "Client failed to connect");

            let msg = b"Sajimora Protocol Pilot Test";
            let sent = sjm_net_tcp_send(c_fd, msg.as_ptr(), msg.len());
            assert_eq!(sent, msg.len() as isize);

            let mut echo_buf = vec![0u8; 64];
            let n = sjm_net_tcp_recv(c_fd, echo_buf.as_mut_ptr(), echo_buf.len());
            assert_eq!(n, msg.len() as isize);
            assert_eq!(&echo_buf[..n as usize], msg);

            sjm_net_tcp_close(c_fd);
        });

        // Server accepts
        let s_fd = sjm_net_tcp_accept(l_fd);
        assert!(s_fd > 0, "Server failed to accept");

        let mut s_buf = vec![0u8; 64];
        let bytes_read = sjm_net_tcp_recv(s_fd, s_buf.as_mut_ptr(), s_buf.len());
        assert!(bytes_read > 0);

        // Echo back
        let echoed = sjm_net_tcp_send(s_fd, s_buf.as_ptr(), bytes_read as usize);
        assert_eq!(echoed, bytes_read);

        sjm_net_tcp_close(s_fd);
        sjm_net_tcp_close(l_fd);

        handle.join().unwrap();
    }
}
