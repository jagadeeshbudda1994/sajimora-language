//! Hover & Code Action Analysis Engine

use crate::protocol::{CodeAction, Hover, MarkupContent, Position, Range, TextEdit, WorkspaceEdit};
use sajimora_ai::ExpandEngine;
use std::collections::HashMap;

pub struct AnalysisEngine;

impl AnalysisEngine {
    /// Computes Hover information for the token at the given cursor position
    pub fn compute_hover(source: &str, uri: &str, pos: Position) -> Option<Hover> {
        let lines: Vec<&str> = source.lines().collect();
        let line = lines.get(pos.line as usize)?;
        let word = extract_word_at_col(line, pos.character as usize)?;

        let db = sajimora_hir::Database::default();
        let source_file = sajimora_hir::SourceFile::new(&db, uri.to_string(), source.to_string());
        let table = sajimora_hir::lower_hir_query(&db, source_file);

        // 1. Schema Match
        if let Some(schema) = table.schemas.get(&word) {
            let ver = schema
                .version
                .map(|v| format!(" (version {})", v))
                .unwrap_or_default();
            let mut md = format!("### Schema `{}`{}\n\n**Fields:**\n", schema.name, ver);
            for f in &schema.fields {
                let def = f
                    .default_val
                    .as_ref()
                    .map(|d| format!(" (default: `{}`)", d))
                    .unwrap_or_default();
                md.push_str(&format!("- `{}`: `{:?}`{}\n", f.name, f.ty, def));
            }
            if !schema.upcasts.is_empty() {
                md.push_str(&format!(
                    "\n**Inbound Upcasts:** {}\n",
                    schema.upcasts.len()
                ));
            }
            if !schema.downcasts.is_empty() {
                md.push_str(&format!(
                    "**Outbound Downcasts:** {}\n",
                    schema.downcasts.len()
                ));
            }
            return Some(Hover {
                contents: MarkupContent {
                    kind: "markdown".to_string(),
                    value: md,
                },
                range: None,
            });
        }

        // 2. Choice / Enum Match
        if let Some(choice) = table.choices.get(&word) {
            let md = format!(
                "### Choice `{}`\n\n**Variants:**\n{}",
                choice.name,
                choice
                    .variants
                    .iter()
                    .map(|v| format!("- `{}`", v))
                    .collect::<Vec<_>>()
                    .join("\n")
            );
            return Some(Hover {
                contents: MarkupContent {
                    kind: "markdown".to_string(),
                    value: md,
                },
                range: None,
            });
        }

        // 3. Error Match
        if let Some(err) = table.errors.get(&word) {
            let mut md = format!("### Error `{}`\n\n**Status Code Variants:**\n", err.name);
            for v in &err.variants {
                md.push_str(&format!("- `{}` (HTTP {})\n", v.name, v.status_code));
            }
            return Some(Hover {
                contents: MarkupContent {
                    kind: "markdown".to_string(),
                    value: md,
                },
                range: None,
            });
        }

        // 4. Service Match
        if let Some(svc) = table.services.get(&word) {
            let mut md = format!("### Service `{}`\n\n**Capabilities:**\n", svc.name);
            for cap in &svc.using_capabilities {
                let alias = cap
                    .alias
                    .as_ref()
                    .map(|a| format!(" as {}", a))
                    .unwrap_or_default();
                md.push_str(&format!(
                    "- `using {}{}` ({})\n",
                    cap.resource,
                    alias,
                    cap.actions.join(", ")
                ));
            }
            md.push_str(&format!("\n**Declared Routes:** {}\n", svc.routes.len()));
            for r in &svc.routes {
                md.push_str(&format!("- `{}` {} `{}`\n", r.method, r.path, r.name));
            }
            return Some(Hover {
                contents: MarkupContent {
                    kind: "markdown".to_string(),
                    value: md,
                },
                range: None,
            });
        }

        None
    }

    /// Computes Code Actions (e.g. Quick Fix for inline `?>` intent blocks)
    pub fn compute_code_actions(source: &str, uri: &str, range: Range) -> Vec<CodeAction> {
        let mut actions = Vec::new();
        let lines: Vec<&str> = source.lines().collect();

        if let Some(line) = lines.get(range.start.line as usize) {
            let trimmed = line.trim_start();
            if trimmed.starts_with("?>") {
                if let Ok((expanded, _count)) = ExpandEngine::expand_source(source, uri) {
                    let mut changes = HashMap::new();
                    changes.insert(
                        uri.to_string(),
                        vec![TextEdit {
                            range: Range::new(0, 0, lines.len() as u32, 0),
                            new_text: expanded,
                        }],
                    );

                    actions.push(CodeAction {
                        title: format!(
                            "⚡ Sajimora: Expand Intent '{}'",
                            trimmed.trim_start_matches("?>").trim()
                        ),
                        kind: "quickfix".to_string(),
                        edit: Some(WorkspaceEdit {
                            changes: Some(changes),
                        }),
                    });
                }
            }
        }

        actions
    }
}

fn extract_word_at_col(line: &str, col: usize) -> Option<String> {
    if col >= line.len() {
        return None;
    }
    let chars: Vec<char> = line.chars().collect();
    if !chars
        .get(col)
        .map(|c| c.is_alphanumeric() || *c == '_')
        .unwrap_or(false)
    {
        return None;
    }

    let mut start = col;
    while start > 0 && (chars[start - 1].is_alphanumeric() || chars[start - 1] == '_') {
        start -= 1;
    }

    let mut end = col;
    while end < chars.len() && (chars[end].is_alphanumeric() || chars[end] == '_') {
        end += 1;
    }

    Some(chars[start..end].iter().collect())
}
