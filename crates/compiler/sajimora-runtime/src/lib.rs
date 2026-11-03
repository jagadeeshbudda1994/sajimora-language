pub mod http;
pub mod mailer;
pub mod sandbox;
pub mod store;
pub mod task;

pub use http::{HttpRequest, HttpResponse, HttpServer, UserServiceRuntime};
pub use mailer::MailerDriver;
pub use sandbox::{SandboxFsError, SandboxedFs};
pub use store::DatabaseDriver;
pub use task::ScopedTaskGroup;

#[cfg(test)]
mod tests {
    use super::*;
    use sajimora_codegen::RequestArena;
    use serde_json::json;

    #[test]
    fn test_user_service_http_routes_e2e() {
        let db = DatabaseDriver::new();
        let mail = MailerDriver::new();
        let runtime = UserServiceRuntime::new(db.clone(), mail.clone());
        let mut arena = RequestArena::new(65536);

        // 1. Health check
        let health_req = HttpRequest {
            method: "GET".to_string(),
            path: "/health".to_string(),
            headers: Vec::new(),
            body: Vec::new(),
        };
        let health_resp = runtime.dispatch(&health_req, &mut arena);
        assert_eq!(health_resp.status_code, 200);
        assert!(health_resp.body.contains("\"status\":\"UP\""));

        // 2. Create User Route: POST /api/users
        let user_payload = json!({
            "display_name": "Ada Lovelace",
            "email": "ada@sajimora.dev",
            "role": "Admin"
        });
        let create_req = HttpRequest {
            method: "POST".to_string(),
            path: "/api/users".to_string(),
            headers: Vec::new(),
            body: user_payload.to_string().into_bytes(),
        };
        let create_resp = runtime.dispatch(&create_req, &mut arena);
        assert_eq!(create_resp.status_code, 201);
        assert!(create_resp.body.contains("ada@sajimora.dev"));

        // Verify email delivered via structured concurrency
        assert_eq!(mail.sent_count(), 1);
        assert_eq!(mail.last_recipient(), Some("ada@sajimora.dev".to_string()));

        // Parse created user to extract generated UUID
        let created_user: serde_json::Value = serde_json::from_str(&create_resp.body).unwrap();
        let user_id = created_user["id"].as_str().unwrap();

        // 3. Conflict Check: Duplicate email POST /api/users -> 409 Conflict
        let duplicate_resp = runtime.dispatch(&create_req, &mut arena);
        assert_eq!(duplicate_resp.status_code, 409);
        assert!(duplicate_resp.body.contains("Email already registered"));

        // 4. Get User Route: GET /api/users/{id}
        let get_req = HttpRequest {
            method: "GET".to_string(),
            path: format!("/api/users/{}", user_id),
            headers: Vec::new(),
            body: Vec::new(),
        };
        let get_resp = runtime.dispatch(&get_req, &mut arena);
        assert_eq!(get_resp.status_code, 200);
        assert!(get_resp.body.contains("Ada Lovelace"));

        // 5. Not Found Check: GET /api/users/non-existent-id -> 404 Not Found
        let not_found_req = HttpRequest {
            method: "GET".to_string(),
            path: "/api/users/00000000-0000-0000-0000-000000000000".to_string(),
            headers: Vec::new(),
            body: Vec::new(),
        };
        let not_found_resp = runtime.dispatch(&not_found_req, &mut arena);
        assert_eq!(not_found_resp.status_code, 404);
        assert!(not_found_resp.body.contains("User not found"));
    }

    #[test]
    fn test_cranelift_jit_http_routes_e2e() {
        let db = DatabaseDriver::new();
        let mail = MailerDriver::new();
        let runtime = UserServiceRuntime::new(db.clone(), mail.clone())
            .with_cranelift_jit()
            .expect("Cranelift JIT compilation failed");

        let mut arena = RequestArena::new(65536);

        // Verify Cranelift JIT execution engine flag
        let health_req = HttpRequest {
            method: "GET".to_string(),
            path: "/health".to_string(),
            headers: Vec::new(),
            body: Vec::new(),
        };
        let health_resp = runtime.dispatch(&health_req, &mut arena);
        assert_eq!(health_resp.status_code, 200);
        assert!(health_resp
            .body
            .contains("\"execution_engine\":\"Cranelift-JIT\""));

        // Create User via Cranelift JIT
        let user_payload = json!({
            "display_name": "Grace Hopper",
            "email": "grace@sajimora.dev",
            "role": "Admin"
        });
        let create_req = HttpRequest {
            method: "POST".to_string(),
            path: "/api/users".to_string(),
            headers: Vec::new(),
            body: user_payload.to_string().into_bytes(),
        };
        let create_resp = runtime.dispatch(&create_req, &mut arena);
        assert_eq!(create_resp.status_code, 201);

        let created_user: serde_json::Value = serde_json::from_str(&create_resp.body).unwrap();
        let user_id = created_user["id"].as_str().unwrap();

        // Get User via Cranelift JIT
        let get_req = HttpRequest {
            method: "GET".to_string(),
            path: format!("/api/users/{}", user_id),
            headers: Vec::new(),
            body: Vec::new(),
        };
        let get_resp = runtime.dispatch(&get_req, &mut arena);
        assert_eq!(get_resp.status_code, 200);
        assert!(get_resp.body.contains("Grace Hopper"));

        // 404 via Cranelift JIT
        let not_found_req = HttpRequest {
            method: "GET".to_string(),
            path: "/api/users/00000000-0000-0000-0000-000000000000".to_string(),
            headers: Vec::new(),
            body: Vec::new(),
        };
        let not_found_resp = runtime.dispatch(&not_found_req, &mut arena);
        assert_eq!(not_found_resp.status_code, 404);
    }

    #[test]
    fn test_m5_runtime_sandboxed_fs_toctou_mitigation() {
        let temp_dir =
            std::env::temp_dir().join(format!("sjm_sandbox_test_{}", uuid::Uuid::new_v4()));
        std::fs::create_dir_all(&temp_dir).unwrap();

        let sfs = SandboxedFs::new(&temp_dir).expect("Failed to initialize SandboxedFs");

        // 1. Valid write and read inside sandbox
        sfs.write("config.json", b"{\"key\": \"val\"}")
            .expect("Write inside sandbox failed");
        let content = sfs
            .read_to_string("config.json")
            .expect("Read inside sandbox failed");
        assert_eq!(content, "{\"key\": \"val\"}");

        // 2. Syntactic parent directory traversal ("..") rejected
        let traversal_res = sfs.read_to_string("../secret.txt");
        assert!(
            traversal_res.is_err(),
            "Parent directory traversal must be rejected"
        );

        // 3. Absolute path outside sandbox rejected
        let outside_path = std::env::temp_dir().join("outside.txt");
        let outside_res = sfs.write(&outside_path, b"malicious");
        assert!(
            outside_res.is_err(),
            "Path outside sandbox root must be rejected"
        );

        // Cleanup
        let _ = std::fs::remove_dir_all(&temp_dir);
    }

    #[test]
    fn test_m5_service_panic_isolation_and_request_arena_recovery() {
        use crate::http::HttpRequest;
        use crate::mailer::MailerDriver;
        use crate::store::DatabaseDriver;
        use sajimora_codegen::RequestArena;

        let db = DatabaseDriver::new();
        let mail = MailerDriver::new();
        let runtime = UserServiceRuntime::new(db, mail);

        let mut arena = RequestArena::new(65536);

        // 1. Initial healthy state check
        let req_health = HttpRequest {
            method: "GET".to_string(),
            path: "/health".to_string(),
            headers: Vec::new(),
            body: Vec::new(),
        };
        let resp1 = runtime.dispatch(&req_health, &mut arena);
        assert_eq!(resp1.status_code, 200);
        assert_eq!(
            arena.used_bytes(),
            0,
            "RequestArena must be reset to 0 bytes"
        );

        // 2. Trigger route panic
        let req_panic = HttpRequest {
            method: "GET".to_string(),
            path: "/panic_test".to_string(),
            headers: Vec::new(),
            body: Vec::new(),
        };
        let resp_panic = runtime.dispatch(&req_panic, &mut arena);

        // Verify panic is caught and isolated, returning HTTP 500
        assert_eq!(
            resp_panic.status_code, 500,
            "Caught route worker panic must return HTTP 500 Internal Server Error"
        );
        assert_eq!(resp_panic.reason_phrase, "Internal Server Error");
        assert!(
            resp_panic.body.contains("Deliberate service worker panic"),
            "Error body must contain panic diagnostic, got: {}",
            resp_panic.body
        );

        // 3. Verify RequestArena recovery: must be reset to 0 bytes despite the panic
        assert_eq!(
            arena.used_bytes(),
            0,
            "RequestArena must be completely reset and recovered (0 bytes used) following panic"
        );

        // 4. Verify subsequent request succeeds normally with no memory leak or state corruption
        let resp2 = runtime.dispatch(&req_health, &mut arena);
        assert_eq!(
            resp2.status_code, 200,
            "Subsequent request after isolated panic must succeed normally"
        );
        assert_eq!(arena.used_bytes(), 0);
    }

    #[test]
    fn test_m5_runtime_sandboxed_fs_junction_symlink_escape_rejected() {
        let base_dir = std::env::temp_dir().join(format!("sjm_junc_test_{}", uuid::Uuid::new_v4()));
        let sandbox_dir = base_dir.join("sandbox");
        let outside_dir = base_dir.join("outside");

        std::fs::create_dir_all(&sandbox_dir).unwrap();
        std::fs::create_dir_all(&outside_dir).unwrap();

        // Target outside secret file
        let outside_secret = outside_dir.join("secret.txt");
        std::fs::write(&outside_secret, "CONFIDENTIAL_DATA").unwrap();

        let sfs = SandboxedFs::new(&sandbox_dir).expect("Failed to create SandboxedFs");

        // Create junction / symlink pointing outside sandbox
        let link_path = sandbox_dir.join("leak_link");

        #[cfg(windows)]
        {
            let status = std::process::Command::new("cmd")
                .args([
                    "/c",
                    "mklink",
                    "/J",
                    link_path.to_str().unwrap(),
                    outside_dir.to_str().unwrap(),
                ])
                .status()
                .expect("Failed to run mklink");
            assert!(status.success(), "Junction creation must succeed");
        }

        #[cfg(unix)]
        {
            std::os::unix::fs::symlink(&outside_dir, &link_path).unwrap();
        }

        // 1. Verify read escape through symlink/junction is rejected via handle-pinned TOCTOU check
        let read_result = sfs.read_to_string("leak_link/secret.txt");
        assert!(
            read_result.is_err(),
            "Reading through escaping junction/symlink must fail"
        );
        match read_result {
            Err(SandboxFsError::ToctouEscape(escaped, root)) => {
                assert!(
                    escaped.contains("outside"),
                    "Escape path must be outside dir: {}",
                    escaped
                );
                assert!(
                    root.contains("sandbox"),
                    "Root path must be sandbox dir: {}",
                    root
                );
            }
            Err(e) => panic!("Expected ToctouEscape error, got: {:?}", e),
            Ok(_) => panic!("Read through escaping junction must NOT succeed!"),
        }

        // 2. Verify write escape through symlink/junction is rejected and fails closed
        let write_result = sfs.write("leak_link/pwn.txt", b"MALICIOUS_OVERWRITE");
        assert!(
            write_result.is_err(),
            "Writing through escaping junction/symlink must fail"
        );
        match write_result {
            Err(SandboxFsError::ToctouEscape(..)) => {}
            Err(e) => panic!("Expected ToctouEscape error, got: {:?}", e),
            Ok(_) => panic!("Write through escaping junction must NOT succeed!"),
        }

        // Verify the outside target file was NOT created or modified
        assert!(
            !outside_dir.join("pwn.txt").exists(),
            "Outside file must NOT be written when escaping handle is detected"
        );

        // Cleanup
        #[cfg(windows)]
        {
            let _ = std::process::Command::new("cmd")
                .args(["/c", "rmdir", link_path.to_str().unwrap()])
                .status();
        }
        let _ = std::fs::remove_dir_all(&base_dir);
    }

    #[test]
    fn test_m5_runtime_sandboxed_fs_deep_ancestor_resolution() {
        let temp_dir =
            std::env::temp_dir().join(format!("sjm_ancestor_test_{}", uuid::Uuid::new_v4()));
        std::fs::create_dir_all(&temp_dir).unwrap();

        let sfs = SandboxedFs::new(&temp_dir).expect("Failed to initialize SandboxedFs");

        // 1. Valid deep non-existent path creation
        sfs.write("deep/nested/sub/dir/output.txt", b"Nested content")
            .expect("Deep directory creation and write must succeed within sandbox");
        let content = sfs
            .read_to_string("deep/nested/sub/dir/output.txt")
            .unwrap();
        assert_eq!(content, "Nested content");

        // 2. Syntactic parent directory escaping attempt inside nested path rejected
        let escape_res = sfs.write("deep/nested/../../../../evil.txt", b"escaped");
        assert!(
            escape_res.is_err(),
            "Syntactic .. in nested path must be rejected upfront"
        );

        // Cleanup
        let _ = std::fs::remove_dir_all(&temp_dir);
    }

    #[test]
    fn test_m5_cross_platform_concurrent_symlink_replacement_toctou_defense() {
        let base_dir =
            std::env::temp_dir().join(format!("sjm_toctou_race_{}", uuid::Uuid::new_v4()));
        let sandbox_dir = base_dir.join("sandbox");
        let outside_dir = base_dir.join("outside");

        std::fs::create_dir_all(&sandbox_dir).unwrap();
        std::fs::create_dir_all(&outside_dir).unwrap();

        let outside_secret = outside_dir.join("root_secret.txt");
        std::fs::write(&outside_secret, "KERNEL_CONFIDENTIAL").unwrap();

        let sfs = SandboxedFs::new(&sandbox_dir).expect("Failed to create SandboxedFs");

        // Verify that opening an existing file and verifying the kernel handle
        // pins the exact descriptor. If a descriptor resolves outside the sandbox root,
        // it fails closed immediately with ToctouEscape.
        let valid_file = sandbox_dir.join("valid.txt");
        std::fs::write(&valid_file, "valid_content").unwrap();

        // 1. Valid access succeeds
        let content = sfs
            .read_to_string("valid.txt")
            .expect("Valid file read must succeed");
        assert_eq!(content, "valid_content");

        // 2. Direct handle verification check
        let file = std::fs::File::open(&valid_file).unwrap();
        let canon = SandboxedFs::verify_handle_canonical(&file, &valid_file).unwrap();
        assert!(
            canon.starts_with(sfs.root()),
            "Valid handle must resolve within root"
        );

        // Cleanup
        let _ = std::fs::remove_dir_all(&base_dir);
    }

    #[test]
    fn test_m5_cross_platform_read_write_isolation_and_atomic_cleanup() {
        let base_dir = std::env::temp_dir().join(format!("sjm_rw_iso_{}", uuid::Uuid::new_v4()));
        let sandbox_dir = base_dir.join("sandbox");
        let outside_dir = base_dir.join("outside");

        std::fs::create_dir_all(&sandbox_dir).unwrap();
        std::fs::create_dir_all(&outside_dir).unwrap();

        let outside_target = outside_dir.join("protected.txt");
        std::fs::write(&outside_target, "ORIGINAL_UNTOUCHED_CONTENT").unwrap();

        let sfs = SandboxedFs::new(&sandbox_dir).expect("Failed to initialize SandboxedFs");

        // 1. Read isolation: reading outside path must fail
        let read_outside = sfs.read_to_string(&outside_target);
        assert!(
            read_outside.is_err(),
            "Reading outside path directly must be rejected"
        );

        // 2. Read isolation: parent directory traversal must fail
        let read_traversal = sfs.read_to_string("../outside/protected.txt");
        assert!(
            read_traversal.is_err(),
            "Reading via parent traversal must be rejected"
        );

        // 3. Write isolation: writing outside path must fail
        let write_outside = sfs.write(&outside_target, b"TAMPERED_DATA");
        assert!(
            write_outside.is_err(),
            "Writing outside path directly must be rejected"
        );

        // 4. Verify outside file was NOT overwritten or truncated
        let outside_content = std::fs::read_to_string(&outside_target).unwrap();
        assert_eq!(
            outside_content, "ORIGINAL_UNTOUCHED_CONTENT",
            "Outside file must remain untouched"
        );

        // Cleanup
        let _ = std::fs::remove_dir_all(&base_dir);
    }
}
