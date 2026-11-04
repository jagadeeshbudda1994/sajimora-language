use std::fs;
use std::path::Path;

pub fn execute(file: String) -> miette::Result<()> {
    let path = Path::new(&file);
    let content = fs::read_to_string(path)
        .map_err(|e| miette::miette!("Failed to read file '{}': {}", file, e))?;

    let db = sajimora_hir::Database::default();
    let source_file = sajimora_hir::SourceFile::new(&db, file.clone(), content);
    let table = sajimora_hir::lower_hir_query(&db, source_file);

    println!(
        "=== High-level Intermediate Representation (HIR) for {} ===\n",
        file
    );

    println!("Enums & Choices ({}):", table.choices.len());
    for (name, ch) in &table.choices {
        println!("  • {} -> [{}]", name, ch.variants.join(", "));
    }

    println!("\nSchemas ({}):", table.schemas.len());
    for (name, sc) in &table.schemas {
        let ver_str = sc.version.map(|v| format!(" (v{})", v)).unwrap_or_default();
        println!(
            "  • {}{}: {} field(s), {} upcast(s), {} downcast(s)",
            name,
            ver_str,
            sc.fields.len(),
            sc.upcasts.len(),
            sc.downcasts.len()
        );
        for f in &sc.fields {
            let alias_str = f
                .alias
                .as_ref()
                .map(|a| format!(" [alias: \"{}\" in v{}]", a.previous_name, a.in_version))
                .unwrap_or_default();
            let def_str = f
                .default_val
                .as_ref()
                .map(|d| format!(" (default: {})", d))
                .unwrap_or_default();
            println!("    - {}: {:?}{}{}", f.name, f.ty, def_str, alias_str);
        }
    }

    println!("\nError Variants ({}):", table.errors.len());
    for (name, err) in &table.errors {
        println!("  • {}:", name);
        for v in &err.variants {
            println!("    - {} (status: {})", v.name, v.status_code);
        }
    }

    println!("\nNative Libraries ({}):", table.native_libs.len());
    for (name, lib) in &table.native_libs {
        println!(
            "  • {} [isolation: {:?}]: source \"{}\"",
            name, lib.isolation, lib.source
        );
    }

    println!(
        "\nServices & Inferred Capabilities ({}):",
        table.services.len()
    );
    for (name, svc) in &table.services {
        println!("  • {}:", name);
        for r in &svc.routes {
            println!(
                "    - Route '{}': {} {} -> {:?}",
                r.name, r.method, r.path, r.return_type
            );
            println!(
                "      Inferred Capabilities: [{}]",
                r.inferred_capabilities.join(", ")
            );
        }
    }

    Ok(())
}

