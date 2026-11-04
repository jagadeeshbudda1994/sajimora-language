use sajimora_ai::ExpandEngine;
use std::fs;
use std::path::Path;
use std::time::Instant;

pub fn execute(file: String) -> miette::Result<()> {
    let path = Path::new(&file);
    let content = fs::read_to_string(path)
        .map_err(|e| miette::miette!("Failed to read file '{}': {}", file, e))?;

    let unexpanded = ExpandEngine::find_unexpanded_intents(&content);
    if unexpanded.is_empty() {
        println!("[OK] {}: No unexpanded intent blocks found.", file);
        return Ok(());
    }

    println!(
        "=== Expanding {} intent block(s) in {} ===",
        unexpanded.len(),
        file
    );
    let start = Instant::now();
    let (expanded, count) = ExpandEngine::expand_source(&content, &file)
        .map_err(|e| miette::miette!("Failed to expand intent: {}", e))?;
    let elapsed = start.elapsed();

    fs::write(path, expanded)
        .map_err(|e| miette::miette!("Failed to write updated file '{}': {}", file, e))?;

    println!(
        "[OK] Successfully expanded {} intent block(s) into verified Sajimora code in {:?}.",
        count, elapsed
    );

    Ok(())
}

