use sajimora_ai::ExpandEngine;
use sajimora_runtime::{DatabaseDriver, HttpServer, MailerDriver, UserServiceRuntime};
use std::fs;
use std::path::Path;

pub fn execute(file: String, port: u16) -> miette::Result<()> {
    let path = Path::new(&file);
    let content = fs::read_to_string(path)
        .map_err(|e| miette::miette!("Failed to read file '{}': {}", file, e))?;

    let unexpanded = ExpandEngine::find_unexpanded_intents(&content);
    if !unexpanded.is_empty() {
        eprintln!("FATAL ERROR [E042]: Cannot start server with unexpanded intent blocks!");
        std::process::exit(1);
    }

    println!("=== Starting Sajimora Native Runtime for '{}' ===", file);
    let db = DatabaseDriver::new();
    let mail = MailerDriver::new();
    let runtime = UserServiceRuntime::new(db, mail)
        .with_cranelift_jit()
        .map_err(|e| miette::miette!("Cranelift JIT initialization error: {}", e))?;

    println!("⚡ Cranelift Native JIT: Routes compiled to host x86_64 machine code.");
    let server = HttpServer::new(runtime);

    server
        .listen(port)
        .map_err(|e| miette::miette!("Server error: {}", e))?;

    println!("Endpoints:");
    println!("  • GET  http://127.0.0.1:{}/health", port);
    println!("  • POST http://127.0.0.1:{}/api/users", port);
    println!("  • GET  http://127.0.0.1:{}/api/users/{{id}}", port);
    println!("\nServer is active. Press Ctrl+C to terminate.");

    loop {
        std::thread::sleep(std::time::Duration::from_secs(3600));
    }
}

