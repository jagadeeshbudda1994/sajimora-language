use sajimora_parser::parse;
use std::fs;
use std::path::Path;
use std::time::Instant;

#[derive(Debug, Clone, serde::Serialize)]
struct StatDist {
    min: f64,
    p50: f64,
    avg: f64,
    p95: f64,
    max: f64,
}

fn compute_stats(mut samples: Vec<f64>) -> StatDist {
    samples.sort_by(|a, b| a.partial_cmp(b).unwrap_or(std::cmp::Ordering::Equal));
    let count = samples.len();
    let sum: f64 = samples.iter().sum();
    let avg = sum / count as f64;
    let min = samples[0];
    let max = samples[count - 1];
    let p50 = samples[(count as f64 * 0.50) as usize];
    let p95 = samples[(count as f64 * 0.95).min(count as f64 - 1.0) as usize];
    StatDist {
        min,
        p50,
        avg,
        p95,
        max,
    }
}

pub fn execute(file: String, json: bool) -> miette::Result<()> {
    let path = Path::new(&file);
    let content = fs::read_to_string(path)
        .map_err(|e| miette::miette!("Failed to read file '{}': {}", file, e))?;

    println!("============================================================");
    println!("  Sajimora Architectural Performance Benchmark Suite        ");
    println!(
        "  Target: {} ({} bytes)                                     ",
        file,
        content.len()
    );
    println!("  Methodology: Warmup Cycles + black_box + Distribution Stats");
    println!("============================================================\n");

    // 1. Lossless Rowan CST Parser Throughput
    for _ in 0..50 {
        let _ = std::hint::black_box(parse(std::hint::black_box(&content)));
    }

    let num_batches = 50;
    let iters_per_batch = 20;
    let mut parse_samples_us = Vec::with_capacity(num_batches);
    for _ in 0..num_batches {
        let start = Instant::now();
        for _ in 0..iters_per_batch {
            let tree = parse(std::hint::black_box(&content));
            std::hint::black_box(tree);
        }
        let elapsed = start.elapsed();
        parse_samples_us.push((elapsed.as_micros() as f64) / iters_per_batch as f64);
    }
    let parse_stats = compute_stats(parse_samples_us);
    let avg_parse_us = parse_stats.avg;
    let parse_mb_sec = (content.len() as f64) / (avg_parse_us * 1e-6 * 1024.0 * 1024.0);

    // 2. Salsa Incremental Query Engine Latency
    let db = sajimora_hir::Database::default();
    let sf = sajimora_hir::SourceFile::new(&db, file.clone(), content.clone());

    let cold_start = Instant::now();
    let cold_table = sajimora_hir::lower_hir_query(&db, sf);
    let cold_latency_ms = cold_start.elapsed().as_secs_f64() * 1000.0;
    std::hint::black_box(cold_table);

    // Warmup cached query
    for _ in 0..100 {
        let _ = std::hint::black_box(sajimora_hir::lower_hir_query(&db, sf));
    }

    let mut cache_samples_us = Vec::with_capacity(num_batches);
    for _ in 0..num_batches {
        let start = Instant::now();
        for _ in 0..100 {
            let t = sajimora_hir::lower_hir_query(&db, sf);
            std::hint::black_box(t);
        }
        let elapsed = start.elapsed();
        cache_samples_us.push((elapsed.as_nanos() as f64) / (100.0 * 1000.0));
    }
    let cache_stats = compute_stats(cache_samples_us);
    let avg_cache_us = cache_stats.avg;

    // 3. RequestArena Allocation & 1-CPU-Cycle Reset
    let mut arena = sajimora_codegen::RequestArena::new(65536);
    // Warmup arena
    for _ in 0..1_000 {
        let ptr = arena.allocate(std::hint::black_box(32), std::hint::black_box(8));
        std::hint::black_box(ptr);
        arena.reset();
    }

    let arena_batch_size = 1_000;
    let mut arena_samples_ns = Vec::with_capacity(num_batches);
    for _ in 0..num_batches {
        let start = Instant::now();
        for _ in 0..arena_batch_size {
            let ptr = arena.allocate(std::hint::black_box(32), std::hint::black_box(8));
            // Memory touch to guarantee non-elimination
            unsafe {
                std::ptr::write_volatile(ptr as *mut u64, std::hint::black_box(0xDEAD_BEEF));
            }
            std::hint::black_box(ptr);
            arena.reset();
            std::hint::black_box(&arena);
        }
        let elapsed = start.elapsed();
        arena_samples_ns.push((elapsed.as_nanos() as f64) / arena_batch_size as f64);
    }
    let arena_stats = compute_stats(arena_samples_ns);
    let avg_arena_ns = arena_stats.avg;

    // 4. Cranelift JIT Native Route Latency
    let mut compiler = sajimora_codegen::CraneliftCompiler::new()
        .map_err(|e| miette::miette!("JIT error: {}", e))?;
    let route_fn = compiler
        .compile_get_user_route("bench_route")
        .map_err(|e| miette::miette!("Codegen error: {}", e))?;

    // Warmup route
    for _ in 0..500 {
        let _ = unsafe { route_fn(&mut arena, std::hint::black_box(42)) };
        arena.reset();
    }

    let jit_batch_size = 500;
    let mut jit_samples_ns = Vec::with_capacity(num_batches);
    for _ in 0..num_batches {
        let start = Instant::now();
        for _ in 0..jit_batch_size {
            let res = unsafe { route_fn(&mut arena, std::hint::black_box(42)) };
            std::hint::black_box(res);
            arena.reset();
        }
        let elapsed = start.elapsed();
        jit_samples_ns.push((elapsed.as_nanos() as f64) / jit_batch_size as f64);
    }
    let jit_stats = compute_stats(jit_samples_ns);
    let avg_jit_ns = jit_stats.avg;

    // 5. Cranelift Standalone JIT Execution Latency (M5)
    let mut standalone_compiler = sajimora_codegen::StandaloneCompiler::new()
        .map_err(|e| miette::miette!("Standalone JIT error: {}", e))?;
    let mut bench_table = sajimora_hir::SymbolTable::default();
    bench_table.functions.insert(
        "compute_dynamic_loop".to_string(),
        sajimora_hir::FunctionDef {
            name: "compute_dynamic_loop".to_string(),
            is_public: false,
            params: vec![(
                "n".to_string(),
                sajimora_hir::HirType::Primitive(sajimora_hir::PrimitiveType::Int),
            )],
            return_type: sajimora_hir::HirType::Primitive(sajimora_hir::PrimitiveType::Int),
            required_capabilities: Vec::new(),
            body: Some(sajimora_hir::BlockDef {
                stmts: vec![
                    sajimora_hir::StmtDef::Let {
                        name: "total".to_string(),
                        is_mutable: true,
                        ty: Some(sajimora_hir::HirType::Primitive(
                            sajimora_hir::PrimitiveType::Int,
                        )),
                        init: sajimora_hir::ExprDef::LiteralInt(0),
                    },
                    sajimora_hir::StmtDef::ForRange {
                        index: "i".to_string(),
                        start: sajimora_hir::ExprDef::LiteralInt(0),
                        end: sajimora_hir::ExprDef::Var("n".to_string()),
                        body: sajimora_hir::BlockDef {
                            stmts: vec![sajimora_hir::StmtDef::Assign {
                                target: "total".to_string(),
                                expr: sajimora_hir::ExprDef::Binary {
                                    op: sajimora_hir::BinaryOp::Add,
                                    left: Box::new(sajimora_hir::ExprDef::Var("total".to_string())),
                                    right: Box::new(sajimora_hir::ExprDef::Var("i".to_string())),
                                },
                            }],
                        },
                    },
                    sajimora_hir::StmtDef::Return {
                        expr: Some(sajimora_hir::ExprDef::Var("total".to_string())),
                    },
                ],
            }),
        },
    );
    bench_table.has_startup = true;
    bench_table.startup = Some(sajimora_hir::StartDeclDef {
        is_service: false,
        permissions: Vec::new(),
        return_type: sajimora_hir::HirType::Primitive(sajimora_hir::PrimitiveType::Int),
        body: Some(sajimora_hir::BlockDef {
            stmts: vec![sajimora_hir::StmtDef::Return {
                expr: Some(sajimora_hir::ExprDef::LiteralInt(42)),
            }],
        }),
    });
    standalone_compiler
        .compile_symbol_table(&bench_table)
        .map_err(|e| miette::miette!("Standalone compile error: {}", e))?;

    let loop_fn: unsafe extern "C" fn(i64) -> i64 = standalone_compiler
        .get_fn_ptr("compute_dynamic_loop")
        .ok_or_else(|| miette::miette!("compute_dynamic_loop function not found"))?;

    // Warmup standalone dynamic loop
    for _ in 0..500 {
        let _ = std::hint::black_box(unsafe { loop_fn(std::hint::black_box(20)) });
    }

    let standalone_batch_size = 500;
    let mut standalone_samples_ns = Vec::with_capacity(num_batches);
    for _ in 0..num_batches {
        let start = Instant::now();
        for _ in 0..standalone_batch_size {
            let sum = unsafe { loop_fn(std::hint::black_box(20)) };
            std::hint::black_box(sum);
        }
        let elapsed = start.elapsed();
        standalone_samples_ns.push((elapsed.as_nanos() as f64) / standalone_batch_size as f64);
    }
    let standalone_stats = compute_stats(standalone_samples_ns);
    let avg_standalone_ns = standalone_stats.avg;

    // 6. Embedded AI Intent Synthesis Engine
    let intent_prompt = "?> get user by id from \"/api/users/{id}\" or fail with 404";
    // Warmup AI
    for _ in 0..10 {
        let slots = sajimora_ai::SlotTagger::extract_slots(std::hint::black_box(intent_prompt));
        let _ = sajimora_ai::Grounder::ground_and_synthesize(
            &slots,
            &sajimora_hir::lower_hir_query(&db, sf),
        );
    }

    let mut intent_samples_ms = Vec::with_capacity(50);
    for _ in 0..50 {
        let start = Instant::now();
        let slots = sajimora_ai::SlotTagger::extract_slots(std::hint::black_box(intent_prompt));
        let synth = sajimora_ai::Grounder::ground_and_synthesize(
            &slots,
            &sajimora_hir::lower_hir_query(&db, sf),
        );
        let _ = std::hint::black_box(synth);
        intent_samples_ms.push(start.elapsed().as_secs_f64() * 1000.0);
    }
    let intent_stats = compute_stats(intent_samples_ms);
    let avg_intent_ms = intent_stats.avg;

    let m1_pass = parse_mb_sec >= 10.0;
    let m2_pass = avg_parse_us <= 500.0;
    let m3_pass = cold_latency_ms <= 50.0;
    let m4_pass = avg_cache_us <= 1000.0;
    let m5_pass = avg_arena_ns <= 5.0;
    let m6_pass = avg_jit_ns <= 25.0;
    let m7_pass = avg_standalone_ns <= 50.0;
    let m8_pass = avg_intent_ms <= 5.0;

    let all_pass = m1_pass
        && m2_pass
        && m3_pass
        && m4_pass
        && m5_pass
        && m6_pass
        && m7_pass
        && m8_pass;
    let pass_count = [
        m1_pass, m2_pass, m3_pass, m4_pass, m5_pass, m6_pass, m7_pass, m8_pass,
    ]
    .iter()
    .filter(|&&p| p)
    .count();

    if json {
        let report = serde_json::json!({
            "target_file": file,
            "all_pass": all_pass,
            "passed": pass_count,
            "total": 8,
            "metrics": {
                "parser_throughput_mb_sec": { "measured": parse_mb_sec, "target_sla": "> 10.0 MB/s", "pass": m1_pass },
                "parser_avg_latency_us": { "stats": parse_stats, "target_sla": "< 500.0 µs", "pass": m2_pass },
                "salsa_cold_lowering_ms": { "measured": cold_latency_ms, "target_sla": "< 50.0 ms", "pass": m3_pass },
                "salsa_cached_query_us": { "stats": cache_stats, "target_sla": "< 1000.0 µs", "pass": m4_pass },
                "request_arena_alloc_reset_ns": { "stats": arena_stats, "target_sla": "< 5.0 ns", "pass": m5_pass },
                "cranelift_jit_route_latency_ns": { "stats": jit_stats, "target_sla": "< 25.0 ns", "pass": m6_pass },
                "cranelift_standalone_jit_latency_ns": { "stats": standalone_stats, "target_sla": "< 50.0 ns", "pass": m7_pass },
                "ai_intent_synthesis_ms": { "stats": intent_stats, "target_sla": "< 5.0 ms", "pass": m8_pass }
            }
        });
        println!(
            "{}",
            serde_json::to_string_pretty(&report).unwrap_or_default()
        );
    } else {
        let status_tag = |p: bool| if p { "[PASS]" } else { "[FAIL]" };
        println!("┌────────────────────────────────────┬──────────────┬──────────────┬───────────────────────────────┬────────┐");
        println!("│ Performance Metric                 │ Target SLA   │ Measured Avg │ Min / P50 / P95 / Max         │ Status │");
        println!("├────────────────────────────────────┼──────────────┼──────────────┼───────────────────────────────┼────────┤");
        println!(
            "│ Rowan CST Parser Throughput        │ > 10 MB/s    │ {:>8.2} MB/s │ {:>6.1} / {:>5.1} / {:>5.1} MB/s    │ {} │",
            parse_mb_sec,
            (content.len() as f64) / (parse_stats.max * 1e-6 * 1024.0 * 1024.0),
            (content.len() as f64) / (parse_stats.p50 * 1e-6 * 1024.0 * 1024.0),
            (content.len() as f64) / (parse_stats.min * 1e-6 * 1024.0 * 1024.0),
            status_tag(m1_pass)
        );
        println!(
            "│ Rowan Average Parse Latency        │ < 500 µs     │ {:>8.2} µs   │ {:>5.1} / {:>5.1} / {:>5.1} / {:>5.1} µs │ {} │",
            avg_parse_us,
            parse_stats.min,
            parse_stats.p50,
            parse_stats.p95,
            parse_stats.max,
            status_tag(m2_pass)
        );
        println!(
            "│ Salsa Incremental Lowering (Cold)  │ < 50.0 ms    │ {:>8.2} ms   │ Single Cold Query Run         │ {} │",
            cold_latency_ms,
            status_tag(m3_pass)
        );
        println!(
            "│ Salsa Cached Query Recomputation   │ < 1.0 ms     │ {:>8.2} µs   │ {:>5.2} / {:>5.2} / {:>5.2} / {:>5.2} µs │ {} │",
            avg_cache_us,
            cache_stats.min,
            cache_stats.p50,
            cache_stats.p95,
            cache_stats.max,
            status_tag(m4_pass)
        );
        println!(
            "│ RequestArena Alloc + 1-Cycle Reset │ < 5.0 ns     │ {:>8.2} ns   │ {:>5.1} / {:>5.1} / {:>5.1} / {:>5.1} ns │ {} │",
            avg_arena_ns,
            arena_stats.min,
            arena_stats.p50,
            arena_stats.p95,
            arena_stats.max,
            status_tag(m5_pass)
        );
        println!(
            "│ Cranelift Service JIT Route Exec   │ < 25.0 ns    │ {:>8.2} ns   │ {:>5.1} / {:>5.1} / {:>5.1} / {:>5.1} ns │ {} │",
            avg_jit_ns,
            jit_stats.min,
            jit_stats.p50,
            jit_stats.p95,
            jit_stats.max,
            status_tag(m6_pass)
        );
        println!(
            "│ Cranelift Standalone JIT Loop Exec │ < 50.0 ns    │ {:>8.2} ns   │ {:>5.1} / {:>5.1} / {:>5.1} / {:>5.1} ns │ {} │",
            avg_standalone_ns,
            standalone_stats.min,
            standalone_stats.p50,
            standalone_stats.p95,
            standalone_stats.max,
            status_tag(m7_pass)
        );
        println!(
            "│ Single-Pass AI Intent Synthesis    │ < 5.0 ms     │ {:>8.2} ms   │ {:>5.2} / {:>5.2} / {:>5.2} / {:>5.2} ms │ {} │",
            avg_intent_ms,
            intent_stats.min,
            intent_stats.p50,
            intent_stats.p95,
            intent_stats.max,
            status_tag(m8_pass)
        );
        println!("└────────────────────────────────────┴──────────────┴──────────────┴───────────────────────────────┴────────┘");
        if all_pass {
            println!(
                "\n[OK] All 8 architectural SLA targets satisfied with 100% compliance."
            );
        } else {
            eprintln!(
                "\n[FAIL] {} of 8 architectural SLA targets failed compliance.",
                8 - pass_count
            );
            std::process::exit(1);
        }
    }

    Ok(())
}

