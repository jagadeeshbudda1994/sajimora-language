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
        "=== Two-Tier Native Library Verification for {} ===\n",
        file
    );

    let mut granted = std::collections::HashSet::new();
    granted.insert("Network.Socket".to_string());

    let plans = sajimora_ffi::NativeLibraryManager::plan_native_libraries(&table, &granted)
        .map_err(|e| miette::miette!("Native isolation error: {}", e))?;

    for plan in &plans {
        match plan {
            sajimora_ffi::NativeExecutionPlan::InProcessDirect {
                lib_name,
                source_path,
            } => {
                println!(
                    "  • [Tier 1: InProcess]       '{}' (source: \"{}\") -> Trusted C-ABI execution in host memory",
                    lib_name, source_path
                );
            }
            sajimora_ffi::NativeExecutionPlan::SubprocessIsolated {
                lib_name,
                source_path,
                sandbox_port,
            } => {
                let port_info = sandbox_port
                    .map(|p| format!(" (Sandboxed Socket Port: {})", p))
                    .unwrap_or_default();
                println!(
                    "  • [Tier 2: SubprocessWorker] '{}' (source: \"{}\") -> Isolated worker sandbox{}",
                    lib_name, source_path, port_info
                );
            }
        }
    }

    println!(
        "\n[OK] All {} native library isolation boundaries and capabilities verified.",
        plans.len()
    );

    Ok(())
}

