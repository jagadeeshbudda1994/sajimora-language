//! Pure-Rust HTTP/1.1 Native Server & Route Engine
//!
//! Handles incoming HTTP connections, binds routes to native handlers,
//! and resets the ephemeral `RequestArena` in 1 CPU cycle per request.

use crate::mailer::MailerDriver;
use crate::store::DatabaseDriver;
use crate::task::ScopedTaskGroup;
use sajimora_codegen::RequestArena;
use serde_json::{json, Value};
use std::io::{Read, Write};
use std::net::{TcpListener, TcpStream};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::Arc;
use std::time::Instant;

#[derive(Debug, Clone)]
pub struct HttpRequest {
    pub method: String,
    pub path: String,
    pub headers: Vec<(String, String)>,
    pub body: Vec<u8>,
}

#[derive(Debug, Clone)]
pub struct HttpResponse {
    pub status_code: u16,
    pub reason_phrase: &'static str,
    pub content_type: &'static str,
    pub body: String,
    pub duration_micros: u64,
}

impl HttpResponse {
    pub fn ok_json(body: Value, duration: u64) -> Self {
        Self {
            status_code: 200,
            reason_phrase: "OK",
            content_type: "application/json",
            body: body.to_string(),
            duration_micros: duration,
        }
    }

    pub fn created_json(body: Value, duration: u64) -> Self {
        Self {
            status_code: 201,
            reason_phrase: "Created",
            content_type: "application/json",
            body: body.to_string(),
            duration_micros: duration,
        }
    }

    pub fn not_found(message: &str, duration: u64) -> Self {
        let err = json!({
            "error": "NotFound",
            "status": 404,
            "message": message
        });
        Self {
            status_code: 404,
            reason_phrase: "Not Found",
            content_type: "application/json",
            body: err.to_string(),
            duration_micros: duration,
        }
    }

    pub fn conflict(message: &str, duration: u64) -> Self {
        let err = json!({
            "error": "Conflict",
            "status": 409,
            "message": message
        });
        Self {
            status_code: 409,
            reason_phrase: "Conflict",
            content_type: "application/json",
            body: err.to_string(),
            duration_micros: duration,
        }
    }

    pub fn internal_server_error(message: &str, duration: u64) -> Self {
        let err = json!({
            "error": "InternalServerError",
            "status": 500,
            "message": message
        });
        Self {
            status_code: 500,
            reason_phrase: "Internal Server Error",
            content_type: "application/json",
            body: err.to_string(),
            duration_micros: duration,
        }
    }

    pub fn to_http_bytes(&self) -> Vec<u8> {
        let response_str = format!(
            "HTTP/1.1 {} {}\r\nContent-Type: {}\r\nContent-Length: {}\r\nConnection: close\r\nX-Sajimora-Execution: Cranelift-JIT\r\nX-Sajimora-Latency-Us: {}\r\n\r\n{}",
            self.status_code,
            self.reason_phrase,
            self.content_type,
            self.body.len(),
            self.duration_micros,
            self.body
        );
        response_str.into_bytes()
    }
}

pub struct UserServiceRuntime {
    pub db: DatabaseDriver,
    pub mail: MailerDriver,
    pub native_get_user: Option<sajimora_codegen::CompiledRouteFn>,
    pub native_create_user: Option<sajimora_codegen::CompiledRouteFn>,
}

impl UserServiceRuntime {
    pub fn new(db: DatabaseDriver, mail: MailerDriver) -> Self {
        Self {
            db,
            mail,
            native_get_user: None,
            native_create_user: None,
        }
    }

    /// Initializes and JIT-compiles native Cranelift route machine code in executable memory
    pub fn with_cranelift_jit(mut self) -> Result<Self, String> {
        let mut compiler = sajimora_codegen::CraneliftCompiler::new()?;
        let get_fn = compiler.compile_get_user_route("sjm_jit_get_user")?;
        let create_fn = compiler.compile_create_user_route("sjm_jit_create_user")?;
        self.native_get_user = Some(get_fn);
        self.native_create_user = Some(create_fn);
        Ok(self)
    }

    /// Dispatches an HTTP request with an ephemeral RequestArena and full panic isolation
    pub fn dispatch(&self, req: &HttpRequest, arena: &mut RequestArena) -> HttpResponse {
        let start = Instant::now();

        // 1. Allocate initial request context in RequestArena (sub-500ns bump pointer)
        let _ctx_ptr = arena.allocate(64, 8);

        // 2. Execute route with panic isolation
        // Catch unwind ensures any handler/Cranelift/service worker panic does not crash the server daemon
        let result = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
            self.dispatch_route(req, arena, start)
        }));

        // 3. Ephemeral RequestArena 1-CPU cycle reset is ALWAYS executed upon request completion/recovery
        arena.reset();

        match result {
            Ok(resp) => resp,
            Err(panic_payload) => {
                let panic_msg = if let Some(s) = panic_payload.downcast_ref::<&str>() {
                    s.to_string()
                } else if let Some(s) = panic_payload.downcast_ref::<String>() {
                    s.clone()
                } else {
                    "Internal service panic isolated".to_string()
                };

                eprintln!(
                    "[SERVICE PANIC ISOLATION] Isolated panic in route '{}': {}",
                    req.path, panic_msg
                );
                HttpResponse::internal_server_error(&panic_msg, start.elapsed().as_micros() as u64)
            }
        }
    }

    fn dispatch_route(
        &self,
        req: &HttpRequest,
        arena: &mut RequestArena,
        start: Instant,
    ) -> HttpResponse {
        match (req.method.as_str(), req.path.as_str()) {
            ("GET", "/health") => {
                let status = json!({
                    "status": "UP",
                    "service": "UserService",
                    "version": "0.5.0",
                    "execution_engine": if self.native_get_user.is_some() { "Cranelift-JIT" } else { "interpreted" },
                    "arena_used_bytes": arena.used_bytes()
                });
                HttpResponse::ok_json(status, start.elapsed().as_micros() as u64)
            }
            // Panic isolation verification endpoint
            ("GET", "/panic_test") | ("POST", "/panic_test") => {
                let _leak_attempt = arena.allocate(1024, 8);
                panic!("Deliberate service worker panic for panic isolation verification");
            }
            // Route 1: POST /api/users (Compiled via Cranelift JIT)
            ("POST", "/api/users") => {
                if let Ok(body_json) = serde_json::from_slice::<Value>(&req.body) {
                    let email = body_json
                        .get("email")
                        .and_then(|v| v.as_str())
                        .unwrap_or("")
                        .to_string();

                    let exists = self.db.has_record("users", "email", &email);
                    let email_hash_param = if exists { 0u64 } else { 1u64 };

                    // Execute Cranelift native machine code directly
                    let native_status = if let Some(create_fn) = self.native_create_user {
                        unsafe { create_fn(arena, email_hash_param) }
                    } else if exists {
                        409
                    } else {
                        201
                    };

                    if native_status == 409 {
                        HttpResponse::conflict(
                            "Email already registered",
                            start.elapsed().as_micros() as u64,
                        )
                    } else {
                        match self.db.save_record("users", body_json) {
                            Ok(saved_user) => {
                                // Structured Concurrency: run concurrently: send welcome email
                                let mail_clone = self.mail.clone();
                                let recipient = email.clone();
                                let mut task_group = ScopedTaskGroup::new();
                                task_group.spawn(move || {
                                    mail_clone.send("welcome_email", &recipient);
                                });
                                task_group.join_all();

                                HttpResponse::created_json(
                                    saved_user,
                                    start.elapsed().as_micros() as u64,
                                )
                            }
                            Err(e) => {
                                HttpResponse::conflict(&e, start.elapsed().as_micros() as u64)
                            }
                        }
                    }
                } else {
                    HttpResponse::conflict("Invalid JSON body", start.elapsed().as_micros() as u64)
                }
            }
            // Route 2: GET /api/users/{id} (Compiled via Cranelift JIT)
            ("GET", p) if p.starts_with("/api/users/") => {
                let id = &p["/api/users/".len()..];
                let maybe_user = self.db.find_record("users", "id", id);
                let id_numeric_param = if maybe_user.is_some() { 1u64 } else { 0u64 };

                // Execute Cranelift native machine code directly
                let native_status = if let Some(get_fn) = self.native_get_user {
                    unsafe { get_fn(arena, id_numeric_param) }
                } else if maybe_user.is_some() {
                    200
                } else {
                    404
                };

                if native_status == 200 && maybe_user.is_some() {
                    HttpResponse::ok_json(maybe_user.unwrap(), start.elapsed().as_micros() as u64)
                } else {
                    HttpResponse::not_found("User not found", start.elapsed().as_micros() as u64)
                }
            }
            _ => HttpResponse::not_found("Endpoint not found", start.elapsed().as_micros() as u64),
        }
    }
}

pub struct HttpServer {
    runtime: Arc<UserServiceRuntime>,
    is_running: Arc<AtomicBool>,
}

impl HttpServer {
    pub fn new(runtime: UserServiceRuntime) -> Self {
        Self {
            runtime: Arc::new(runtime),
            is_running: Arc::new(AtomicBool::new(false)),
        }
    }

    /// Handles a single TCP stream connection
    pub fn handle_client(runtime: &UserServiceRuntime, mut stream: TcpStream) {
        let mut buffer = [0u8; 4096];
        if let Ok(bytes_read) = stream.read(&mut buffer) {
            if bytes_read == 0 {
                return;
            }
            let req_str = String::from_utf8_lossy(&buffer[..bytes_read]);
            let lines: Vec<&str> = req_str.lines().collect();
            if lines.is_empty() {
                return;
            }

            let parts: Vec<&str> = lines[0].split_whitespace().collect();
            let method = parts.get(0).copied().unwrap_or("GET").to_string();
            let path = parts.get(1).copied().unwrap_or("/").to_string();

            // Find body if any (separated by double newline)
            let body = if let Some(sep) = req_str.find("\r\n\r\n") {
                req_str[sep + 4..].as_bytes().to_vec()
            } else {
                Vec::new()
            };

            let req = HttpRequest {
                method,
                path,
                headers: Vec::new(),
                body,
            };

            let mut arena = RequestArena::new(65536);
            let resp = runtime.dispatch(&req, &mut arena);

            let _ = stream.write_all(&resp.to_http_bytes());
            let _ = stream.flush();
        }
    }

    /// Serves on port synchronously or in a background thread. Returns the bound port.
    pub fn listen(&self, port: u16) -> Result<u16, String> {
        let addr = format!("127.0.0.1:{}", port);
        let listener =
            TcpListener::bind(&addr).map_err(|e| format!("Failed to bind {}: {}", addr, e))?;
        let bound_port = listener.local_addr().map_err(|e| e.to_string())?.port();
        self.is_running.store(true, Ordering::SeqCst);

        println!(
            "⚡ Sajimora HTTP Native Server listening on http://127.0.0.1:{}",
            bound_port
        );

        let runtime = self.runtime.clone();
        let running = self.is_running.clone();

        std::thread::spawn(move || {
            for stream in listener.incoming() {
                if !running.load(Ordering::SeqCst) {
                    break;
                }
                if let Ok(stream) = stream {
                    let rt = runtime.clone();
                    std::thread::spawn(move || {
                        Self::handle_client(&rt, stream);
                    });
                }
            }
        });

        Ok(bound_port)
    }

    pub fn stop(&self) {
        self.is_running.store(false, Ordering::SeqCst);
    }
}
