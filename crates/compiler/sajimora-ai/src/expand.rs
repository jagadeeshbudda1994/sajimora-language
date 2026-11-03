//! Inline Intent Expansion Engine (`sjm expand`)
//!
//! Replaces inline `?>` intent blocks in-place with grounded, verified Sajimora code.

use crate::gate::TruthGate;
use crate::grounding::Grounder;
use crate::slot_tagger::SlotTagger;

pub struct ExpandEngine;

impl ExpandEngine {
    /// Expands all inline `?>` blocks in the given source text.
    /// Returns the updated source text and the number of expanded blocks.
    pub fn expand_source(source: &str, file_name: &str) -> Result<(String, usize), String> {
        // First check if there are any `?>` blocks
        if !source.contains("?>") {
            return Ok((source.to_string(), 0));
        }

        // Build SymbolTable from the source (without the unexpanded lines if needed or as-is)
        let db = sajimora_hir::Database::default();
        let source_file =
            sajimora_hir::SourceFile::new(&db, file_name.to_string(), source.to_string());
        let table = sajimora_hir::lower_hir_query(&db, source_file);

        let lines: Vec<&str> = source.lines().collect();
        let mut new_lines = Vec::new();
        let mut expanded_count = 0;

        for line in lines {
            let trimmed = line.trim_start();
            if trimmed.starts_with("?>") {
                // Determine indent prefix
                let indent_len = line.len() - trimmed.len();
                let indent_str = &line[..indent_len];

                let prompt = trimmed.to_string();
                let slots = SlotTagger::extract_slots(&prompt);
                let synthesized_raw = Grounder::ground_and_synthesize(&slots, &table)?;

                // Indent each synthesized line
                let indented_synthesized: Vec<String> = synthesized_raw
                    .lines()
                    .map(|l| {
                        if l.is_empty() {
                            String::new()
                        } else {
                            format!("{}{}", indent_str, l)
                        }
                    })
                    .collect();

                new_lines.extend(indented_synthesized);
                expanded_count += 1;
            } else {
                new_lines.push(line.to_string());
            }
        }

        let expanded_source = new_lines.join("\n");

        // Verify full candidate document through Truth Gate
        TruthGate::verify_candidate(&expanded_source)?;

        Ok((expanded_source, expanded_count))
    }

    /// Detects if source text contains any unexpanded `?>` intent blocks.
    /// Returns a list of (line_number, line_content).
    pub fn find_unexpanded_intents(source: &str) -> Vec<(usize, String)> {
        let mut unexpanded = Vec::new();
        for (idx, line) in source.lines().enumerate() {
            let trimmed = line.trim_start();
            if trimmed.starts_with("?>") {
                unexpanded.push((idx + 1, line.to_string()));
            }
        }
        unexpanded
    }
}
