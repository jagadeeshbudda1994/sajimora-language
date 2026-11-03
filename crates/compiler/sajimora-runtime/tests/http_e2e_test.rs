use sajimora_runtime::{DatabaseDriver, HttpServer, MailerDriver, UserServiceRuntime};
use serde_json::json;
use std::io::{Read, Write};
use std::net::TcpStream;
use std::time::Duration;

#[test]
fn test_live_tcp_http_server_e2e() {
    let db = DatabaseDriver::new();
    let mail = MailerDriver::new();
    let runtime = UserServiceRuntime::new(db, mail.clone());
    let server = HttpServer::new(runtime);

    let port = server.listen(0).expect("Failed to start server");

    // Give server 50ms to bind
    std::thread::sleep(Duration::from_millis(50));

    // Helper closure to send raw HTTP request
    let send_http = |req: &str| -> String {
        let mut stream =
            TcpStream::connect(format!("127.0.0.1:{}", port)).expect("Failed to connect to server");
        stream
            .set_read_timeout(Some(Duration::from_secs(2)))
            .unwrap();
        stream
            .write_all(req.as_bytes())
            .expect("Failed to write to stream");
        stream.flush().unwrap();

        let mut buffer = Vec::new();
        let _ = stream.read_to_end(&mut buffer);
        String::from_utf8_lossy(&buffer).to_string()
    };

    // 1. Health check
    let resp = send_http("GET /health HTTP/1.1\r\nHost: localhost\r\n\r\n");
    assert!(
        resp.starts_with("HTTP/1.1 200 OK"),
        "Unexpected resp: {}",
        resp
    );
    assert!(resp.contains("\"status\":\"UP\""));

    // 2. Create User: POST /api/users
    let user_json = json!({
        "display_name": "Alan Turing",
        "email": "alan@sajimora.dev",
        "role": "Admin"
    })
    .to_string();

    let post_req = format!(
        "POST /api/users HTTP/1.1\r\nHost: localhost\r\nContent-Type: application/json\r\nContent-Length: {}\r\n\r\n{}",
        user_json.len(),
        user_json
    );
    let create_resp = send_http(&post_req);
    assert!(
        create_resp.starts_with("HTTP/1.1 201 Created"),
        "Unexpected resp: {}",
        create_resp
    );
    assert!(create_resp.contains("alan@sajimora.dev"));
    assert_eq!(mail.sent_count(), 1);

    // Extract user ID from response body
    let body_part = create_resp.split("\r\n\r\n").nth(1).unwrap();
    let created: serde_json::Value = serde_json::from_str(body_part).unwrap();
    let user_id = created["id"].as_str().unwrap();

    // 3. Duplicate email: POST /api/users -> 409 Conflict
    let conflict_resp = send_http(&post_req);
    assert!(
        conflict_resp.starts_with("HTTP/1.1 409 Conflict"),
        "Unexpected resp: {}",
        conflict_resp
    );
    assert!(conflict_resp.contains("Email already registered"));

    // 4. Get User by ID: GET /api/users/{id} -> 200 OK
    let get_req = format!(
        "GET /api/users/{} HTTP/1.1\r\nHost: localhost\r\n\r\n",
        user_id
    );
    let get_resp = send_http(&get_req);
    assert!(
        get_resp.starts_with("HTTP/1.1 200 OK"),
        "Unexpected resp: {}",
        get_resp
    );
    assert!(get_resp.contains("Alan Turing"));

    // 5. Not found: GET /api/users/nonexistent -> 404 Not Found
    let not_found_req =
        "GET /api/users/00000000-0000-0000-0000-000000000000 HTTP/1.1\r\nHost: localhost\r\n\r\n";
    let not_found_resp = send_http(not_found_req);
    assert!(
        not_found_resp.starts_with("HTTP/1.1 404 Not Found"),
        "Unexpected resp: {}",
        not_found_resp
    );
    assert!(not_found_resp.contains("User not found"));

    // 6. Test Live Service Panic Isolation & Recovery: GET /panic_test -> 500 Internal Server Error
    let panic_resp = send_http("GET /panic_test HTTP/1.1\r\nHost: localhost\r\n\r\n");
    assert!(
        panic_resp.starts_with("HTTP/1.1 500 Internal Server Error"),
        "Live server must catch worker panic and return HTTP 500, got: {}",
        panic_resp
    );
    assert!(panic_resp.contains("InternalServerError"));

    // 7. Verify Live Server continues running and serves subsequent requests cleanly
    let post_panic_resp = send_http("GET /health HTTP/1.1\r\nHost: localhost\r\n\r\n");
    assert!(
        post_panic_resp.starts_with("HTTP/1.1 200 OK"),
        "Live server must continue serving healthy responses after panic recovery, got: {}",
        post_panic_resp
    );
    assert!(post_panic_resp.contains("\"status\":\"UP\""));

    server.stop();
}
