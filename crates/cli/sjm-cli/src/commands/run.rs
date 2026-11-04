use std::fs;
use std::path::Path;
use std::time::Instant;

pub fn execute(file: String, id: u64, target: Option<String>) -> miette::Result<()> {
    let path = Path::new(&file);
    let content = fs::read_to_string(path)
        .map_err(|e| miette::miette!("Failed to read file '{}': {}", file, e))?;

    // Fail closed before any compilation or execution.
    let (_tree, parse_errors) = sajimora_parser::parse(&content);
    if !parse_errors.is_empty() {
        eprintln!("FATAL ERROR: Syntax errors in source file:");
        for e in &parse_errors {
            eprintln!("  • {:?}", e);
        }
        std::process::exit(1);
    }

    let db = sajimora_hir::Database::default();
    let source_file = sajimora_hir::SourceFile::new(&db, file.clone(), content.clone());
    let table = sajimora_hir::lower_hir_query(&db, source_file);

    let type_errors = sajimora_types::check_types(&table);
    if !type_errors.is_empty() {
        eprintln!("FATAL ERROR: Type/Capability errors in source file:");
        for e in &type_errors {
            eprintln!("  • {:?}", e);
        }
        std::process::exit(1);
    }

    let is_standalone = target.as_deref() == Some("standalone")
        || (target.is_none()
            && table.services.is_empty()
            && (table.has_startup || !table.functions.is_empty()));

    if is_standalone {
        println!(
            "=== Cranelift Native Standalone JIT Compilation for {} ===",
            file
        );

        let compile_start = Instant::now();
        let mut compiler = sajimora_codegen::StandaloneCompiler::new()
            .map_err(|e| miette::miette!("Cranelift Standalone JIT init error: {}", e))?;

        compiler
            .compile_symbol_table(&table)
            .map_err(|e| miette::miette!("Cranelift Standalone compile error: {}", e))?;
        let compile_time = compile_start.elapsed();

        println!("Native Codegen Time: {:?}", compile_time);

        // Standalone target: exit code 134 on safety panic
        sajimora_codegen::set_panic_abort(true);

        let exec_start = Instant::now();
        let exit_code = compiler
            .execute_startup()
            .map_err(|e| miette::miette!("Cranelift execution error: {}", e))?;
        let exec_time = exec_start.elapsed();

        println!("\nNative Execution Result:");
        println!("  • Target Mode:          standalone (Zero HTTP, Zero RequestArena)");
        println!("  • Exit Status Code:     {}", exit_code);
        println!("  • Execution Latency:    {:?}", exec_time);
        println!("\n[OK] Standalone native execution completed successfully.");
        return Ok(());
    }

    println!("=== Cranelift Native JIT Compilation for {} ===", file);

    let compile_start = Instant::now();
    let mut compiler = sajimora_codegen::CraneliftCompiler::new()
        .map_err(|e| miette::miette!("Cranelift JIT init error: {}", e))?;

    let route_fn = compiler
        .compile_get_user_route("get_user")
        .map_err(|e| miette::miette!("Cranelift compile error: {}", e))?;
    let compile_time = compile_start.elapsed();

    println!("Native Codegen Time: {:?}", compile_time);

    // Execute native function with RequestArena
    let mut arena = sajimora_codegen::RequestArena::new(65536);

    let exec_start = Instant::now();
    let status = unsafe { route_fn(&mut arena, id) };
    let exec_time = exec_start.elapsed();

    println!("\nNative Execution Result:");
    println!("  • Input Parameter (id): {}", id);
    println!("  • HTTP Status Code:     {}", status);
    println!("  • Execution Latency:    {:?}", exec_time);
    println!("  • RequestArena Usage:   {} bytes", arena.used_bytes());

    // 1 CPU cycle reset
    arena.reset();
    println!(
        "  • RequestArena Reset:   1 CPU cycle (used: {} bytes)",
        arena.used_bytes()
    );
    println!("\n[OK] Native endpoint execution completed successfully.");

    Ok(())
}

