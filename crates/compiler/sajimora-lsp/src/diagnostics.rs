//! Incremental Diagnostic Engine
//!
//! Evaluates syntax, type, capability, and memory escape invariants in < 5ms.

use crate::protocol::{Diagnostic, Range};
use sajimora_ai::ExpandEngine;
use sajimora_parser::parse;

pub struct DiagnosticEngine;

impl DiagnosticEngine {
    pub fn compute_diagnostics(source: &str, uri: &str) -> Vec<Diagnostic> {
        let mut diagnostics = Vec::new();

        // 1. Syntax Parsing Diagnostics
        let (_tree, parse_errors) = parse(source);
        for err in parse_errors {
            let (span_offset, span_len) = match &err {
                sajimora_parser::ParseError::UnexpectedToken { span, .. } => {
                    (span.offset(), span.len())
                }
                sajimora_parser::ParseError::UnclosedBlock { span } => (span.offset(), span.len()),
                sajimora_parser::ParseError::General { span, .. } => (span.offset(), span.len()),
            };
            let (line, col) = byte_offset_to_line_col(source, span_offset);
            let len = span_len.max(1);
            diagnostics.push(Diagnostic {
                range: Range::new(line as u32, col as u32, line as u32, (col + len) as u32),
                severity: 1, // Error
                code: Some("E001".to_string()),
                source: Some("sajimora-parser".to_string()),
                message: format!("{:?}", err),
            });
        }

        // 2. Unexpanded Inline Intent Blocks [E042]
        let unexpanded = ExpandEngine::find_unexpanded_intents(source);
        for (line_1_based, line_text) in unexpanded {
            let line_0_based = (line_1_based - 1) as u32;
            let len = line_text.len() as u32;
            diagnostics.push(Diagnostic {
                range: Range::entire_line(line_0_based, len),
                severity: 2, // Warning
                code: Some("E042".to_string()),
                source: Some("sajimora-ai".to_string()),
                message: format!(
                    "Unexpanded intent block [E042]: '{}'. Run code action to expand.",
                    line_text.trim()
                ),
            });
        }

        // 3. Salsa HIR & Type Diagnostics
        let db = sajimora_hir::Database::default();
        let source_file = sajimora_hir::SourceFile::new(&db, uri.to_string(), source.to_string());
        let table = sajimora_hir::lower_hir_query(&db, source_file);

        let type_errors = sajimora_types::check_types(&table);
        for err in type_errors {
            let (code, msg) = match &err {
                sajimora_types::TypeError::MemoryEscapeViolation { variable, .. } => (
                    "E031".to_string(),
                    format!("Memory region violation [E031]: ephemeral value '{}' from Request Arena cannot escape without 'detach()'", variable),
                ),
                sajimora_types::TypeError::UndeclaredCapability { capability, service, .. } => (
                    "E021".to_string(),
                    format!("Undeclared capability: service '{}' requires capability '{}'", service, capability),
                ),
                other => ("E010".to_string(), format!("{}", other)),
            };

            // Locate first line of file or symbol declaration
            diagnostics.push(Diagnostic {
                range: Range::new(0, 0, 0, 1),
                severity: 1, // Error
                code: Some(code),
                source: Some("sajimora-types".to_string()),
                message: msg,
            });
        }

        diagnostics
    }
}

fn byte_offset_to_line_col(text: &str, target_offset: usize) -> (usize, usize) {
    let mut current_offset = 0;
    for (line_idx, line) in text.lines().enumerate() {
        let line_len = line.len() + 1; // +1 for newline
        if current_offset + line_len > target_offset {
            let col = target_offset.saturating_sub(current_offset);
            return (line_idx, col);
        }
        current_offset += line_len;
    }
    (0, 0)
}
