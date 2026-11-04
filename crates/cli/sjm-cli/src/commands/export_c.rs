use std::fs;
use std::path::Path;

pub fn execute(file: String, output: Option<String>) -> miette::Result<()> {
    let path = Path::new(&file);
    let content = fs::read_to_string(path)
        .map_err(|e| miette::miette!("Failed to read file '{}': {}", file, e))?;

    let db = sajimora_hir::Database::default();
    let source_file = sajimora_hir::SourceFile::new(&db, file.clone(), content);
    let table = sajimora_hir::lower_hir_query(&db, source_file);

    let guard = path
        .file_stem()
        .and_then(|s| s.to_str())
        .unwrap_or("sajimora");
    let header = sajimora_ffi::CHeaderGenerator::generate_header(&table, guard);

    let out_file = output.unwrap_or_else(|| format!("target/{}.h", guard));

    if let Some(parent) = Path::new(&out_file).parent() {
        fs::create_dir_all(parent).ok();
    }

    fs::write(&out_file, header)
        .map_err(|e| miette::miette!("Failed to write C header to '{}': {}", out_file, e))?;

    println!(
        "[OK] Generated ANSI C-ABI header for {} schemas and {} services into '{}'",
        table.schemas.len(),
        table.services.len(),
        out_file
    );

    Ok(())
}

