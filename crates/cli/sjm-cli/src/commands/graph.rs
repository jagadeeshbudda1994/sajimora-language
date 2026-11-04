use std::fs;
use std::path::Path;

pub fn execute(paths: Vec<String>, json: bool) -> miette::Result<()> {
    let mut file_paths = Vec::new();
    for p in &paths {
        let path = Path::new(p);
        if path.is_dir() {
            if let Ok(entries) = fs::read_dir(path) {
                for entry in entries.flatten() {
                    let ep = entry.path();
                    if ep.extension().and_then(|s| s.to_str()) == Some("sjm") {
                        file_paths.push(ep.to_string_lossy().to_string());
                    }
                }
            }
        } else if path.exists() {
            file_paths.push(p.clone());
        }
    }

    file_paths.sort();
    file_paths.dedup();

    if file_paths.is_empty() {
        eprintln!(
            "No .sjm service files found in specified paths: {:?}",
            paths
        );
        std::process::exit(1);
    }

    let db = sajimora_hir::Database::default();
    let mut services = Vec::new();

    for fp in &file_paths {
        let content = fs::read_to_string(fp)
            .map_err(|e| miette::miette!("Failed to read file '{}': {}", fp, e))?;
        let sf = sajimora_hir::SourceFile::new(&db, fp.clone(), content);
        let table = sajimora_hir::lower_hir_query(&db, sf);
        services.push((fp.clone(), table));
    }

    let graph = sajimora_contract::GraphEngine::build_graph(&services);

    if json {
        println!("{}", serde_json::to_string_pretty(&graph).unwrap_or_default());
    } else {
        println!("=== Sajimora Multi-Service Graph Analysis ===\n");
        println!(
            "Discovered {} service node(s) across {} file(s):\n",
            graph.nodes.len(),
            file_paths.len()
        );

        for node in &graph.nodes {
            println!("  • Service '{}' ({})", node.name, node.file_path);
            println!(
                "    - Endpoints ({}): {}",
                node.endpoints.len(),
                node.endpoints.join(", ")
            );
            println!(
                "    - Declared Capabilities: [{}]",
                node.declared_capabilities.join(", ")
            );
            println!(
                "    - Provided Schemas: [{}]",
                node.provided_schemas.join(", ")
            );
            if !node.referenced_schemas.is_empty() {
                println!(
                    "    - Referenced Schemas: [{}]",
                    node.referenced_schemas.join(", ")
                );
            }
        }

        if !graph.edges.is_empty() {
            println!("\nInter-Service Dependencies ({}):", graph.edges.len());
            for edge in &graph.edges {
                println!(
                    "  • {} ──► {} ──► {}",
                    edge.from_service, edge.kind, edge.to_target
                );
            }
        } else {
            println!("\nInter-Service Dependencies: None (fully decoupled)");
        }

        if !graph.shared_capabilities.is_empty() {
            println!("\nShared Infrastructure Capabilities:");
            for (res, consumers) in &graph.shared_capabilities {
                println!(
                    "  • {} ({} consumers): {}",
                    res,
                    consumers.len(),
                    consumers.join(", ")
                );
            }
        }

        if graph.is_valid {
            println!("\n[OK] Cross-service mesh graph validated: 0 schema collisions, 100% sound.");
        } else {
            eprintln!("\n[FAIL] Cross-service graph violations detected:");
            for v in &graph.violations {
                eprintln!("  • {}", v);
            }
            std::process::exit(1);
        }
    }

    Ok(())
}

