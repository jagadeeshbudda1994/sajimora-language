use sajimora_contract::VerdictAuthority;
use std::fs;
use std::path::Path;

pub fn execute(file: String, output: Option<String>) -> miette::Result<()> {
    let path = Path::new(&file);
    let content = fs::read_to_string(path)
        .map_err(|e| miette::miette!("Failed to read file '{}': {}", file, e))?;

    let db = sajimora_hir::Database::default();
    let source_file = sajimora_hir::SourceFile::new(&db, file.clone(), content);
    let table = sajimora_hir::lower_hir_query(&db, source_file);

    let envelope = VerdictAuthority::create_envelope(&table, "repo-local", "user-service", 1);
    let out_path = output.unwrap_or_else(|| ".sajimora/contract.lock".to_string());
    let out_dir = Path::new(&out_path).parent();
    if let Some(dir) = out_dir {
        fs::create_dir_all(dir).ok();
    }

    let json = envelope.to_canonical_json();
    fs::write(&out_path, json)
        .map_err(|e| miette::miette!("Failed to write lockfile '{}': {}", out_path, e))?;

    println!(
        "[OK] Generated canonical sealed contract envelope for {} schemas into '{}' (SHA-256: {})",
        envelope.manifest.schemas.len(),
        out_path,
        envelope
            .integrity
            .as_ref()
            .map(|i| &i.sha256)
            .unwrap_or(&"unknown".to_string())
    );

    Ok(())
}

