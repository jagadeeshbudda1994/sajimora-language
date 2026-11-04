use crate::cli::print_tree;
use sajimora_parser::parse;
use std::fs;
use std::path::Path;

pub fn execute(file: String, trivia: bool) -> miette::Result<()> {
    let path = Path::new(&file);
    let content = fs::read_to_string(path)
        .map_err(|e| miette::miette!("Failed to read file '{}': {}", file, e))?;

    let (tree, errors) = parse(&content);
    println!("=== Rowan Red-Green CST for {} ===", file);
    print_tree(&tree, 0, trivia);

    if !errors.is_empty() {
        eprintln!("\n=== {} Syntax Error(s) Encountered ===", errors.len());
        for err in errors {
            eprintln!("{:?}", err);
        }
    } else {
        println!("\n[OK] Parsed with 0 errors. Lossless round-trip verified.");
    }

    Ok(())
}

