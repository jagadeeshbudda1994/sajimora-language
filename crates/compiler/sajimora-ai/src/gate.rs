//! Rowan Parser & Sajimora Truth Gate
//!
//! Internal verification pass ensuring zero invalid code is ever emitted:
//! • Rowan Red-Green Parser validates EBNF grammar compliance
//! • Salsa HIR & Type checker verifies capability and wire soundness
//! • Fail-closed: rejects candidate generation instantly if any flaw is found.

use sajimora_parser::parse;

pub struct TruthGate;

impl TruthGate {
    /// Validates candidate source text through the Rowan parser.
    pub fn verify_candidate(candidate_full_source: &str) -> Result<(), String> {
        let (tree, parse_errors) = parse(candidate_full_source);
        if !parse_errors.is_empty() {
            let error_msgs: Vec<String> = parse_errors.iter().map(|e| format!("{:?}", e)).collect();
            return Err(format!(
                "Truth Gate rejected candidate: {} syntax error(s) detected: {}",
                parse_errors.len(),
                error_msgs.join("; ")
            ));
        }

        // Verify that the tree can round-trip to string losslessly
        if tree.to_string() != candidate_full_source {
            return Err("Truth Gate rejected candidate: CST round-trip mismatch".to_string());
        }

        // Salsa HIR Lowering & Type Verification
        let db = sajimora_hir::Database::default();
        let source_file = sajimora_hir::SourceFile::new(
            &db,
            "candidate.sjm".to_string(),
            candidate_full_source.to_string(),
        );
        let table = sajimora_hir::lower_hir_query(&db, source_file);

        let type_errors = sajimora_types::check_types(&table);
        if !type_errors.is_empty() {
            let type_msgs: Vec<String> = type_errors.iter().map(|e| format!("{:?}", e)).collect();
            return Err(format!(
                "Truth Gate rejected candidate: semantic/capability violations: {}",
                type_msgs.join("; ")
            ));
        }

        Ok(())
    }
}
