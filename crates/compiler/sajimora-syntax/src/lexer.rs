use crate::raw_token::RawToken;
use crate::syntax_kind::SyntaxKind;
use logos::Logos;

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Token<'a> {
    pub kind: SyntaxKind,
    pub text: &'a str,
    pub range: std::ops::Range<usize>,
}

pub struct Lexer<'a> {
    tokens: Vec<Token<'a>>,
}

impl<'a> Lexer<'a> {
    pub fn new(source: &'a str) -> Self {
        let tokens = tokenize(source);
        Self { tokens }
    }

    pub fn tokens(&self) -> &[Token<'a>] {
        &self.tokens
    }
}

pub fn tokenize(source: &str) -> Vec<Token<'_>> {
    let mut raw_lexer = RawToken::lexer(source);
    let mut raw_tokens = Vec::new();

    while let Some(res) = raw_lexer.next() {
        let span = raw_lexer.span();
        let text = &source[span.clone()];
        let kind = match res {
            Ok(tok) => tok.to_syntax_kind(),
            Err(_) => SyntaxKind::Error,
        };
        raw_tokens.push((kind, text, span));
    }

    // Now process lines for INDENT / DEDENT insertion
    let mut result = Vec::new();
    let mut indent_stack: Vec<usize> = vec![0];
    let mut at_line_start = true;
    let mut i = 0;

    while i < raw_tokens.len() {
        if at_line_start {
            // Check if there is leading whitespace
            let (leading_col, ws_token) = if raw_tokens[i].0 == SyntaxKind::Whitespace {
                let ws = &raw_tokens[i];
                let col = compute_indent(ws.1);
                (col, Some(ws))
            } else {
                (0, None)
            };

            // Check what follows the leading whitespace
            let next_idx = if ws_token.is_some() { i + 1 } else { i };

            // If we are at end of tokens, or next token is Newline or Comment, this is a blank/comment-only line
            let is_blank_or_comment = if next_idx >= raw_tokens.len() {
                true
            } else {
                matches!(
                    raw_tokens[next_idx].0,
                    SyntaxKind::Newline | SyntaxKind::Comment
                )
            };

            if is_blank_or_comment {
                // Do not change indent level on blank lines or comments
                if let Some(ws) = ws_token {
                    result.push(Token {
                        kind: ws.0,
                        text: ws.1,
                        range: ws.2.clone(),
                    });
                    i += 1;
                }
                at_line_start = false;
                continue;
            }

            // This is a line with real code! Compare indent
            let current_indent = *indent_stack.last().unwrap_or(&0);
            let code_start_offset = if let Some(ws) = ws_token {
                ws.2.start
            } else {
                raw_tokens[i].2.start
            };

            if leading_col > current_indent {
                indent_stack.push(leading_col);
                result.push(Token {
                    kind: SyntaxKind::Indent,
                    text: "",
                    range: code_start_offset..code_start_offset,
                });
            } else if leading_col < current_indent {
                while let Some(&top) = indent_stack.last() {
                    if top <= leading_col {
                        break;
                    }
                    indent_stack.pop();
                    result.push(Token {
                        kind: SyntaxKind::Dedent,
                        text: "",
                        range: code_start_offset..code_start_offset,
                    });
                }
            }

            // Emit the whitespace token if present
            if let Some(ws) = ws_token {
                result.push(Token {
                    kind: ws.0,
                    text: ws.1,
                    range: ws.2.clone(),
                });
                i += 1;
            }

            at_line_start = false;
        } else {
            let (kind, text, range) = &raw_tokens[i];
            result.push(Token {
                kind: *kind,
                text,
                range: range.clone(),
            });

            if *kind == SyntaxKind::Newline {
                at_line_start = true;
            }

            i += 1;
        }
    }

    // At EOF, unwind any remaining indentations
    let eof_offset = source.len();
    while indent_stack.len() > 1 {
        indent_stack.pop();
        result.push(Token {
            kind: SyntaxKind::Dedent,
            text: "",
            range: eof_offset..eof_offset,
        });
    }

    result
}

fn compute_indent(s: &str) -> usize {
    let mut col = 0;
    for ch in s.chars() {
        if ch == '\t' {
            col = (col + 4) / 4 * 4;
        } else {
            col += 1;
        }
    }
    col
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_indent_dedent_basic() {
        let code = "define choices for Role:\n    Admin, Member\n";
        let tokens = tokenize(code);
        let kinds: Vec<SyntaxKind> = tokens.iter().map(|t| t.kind).collect();

        assert!(kinds.contains(&SyntaxKind::Indent));
        assert!(kinds.contains(&SyntaxKind::Dedent));
    }

    #[test]
    fn test_tokenize_user_service() {
        let path = std::path::Path::new(env!("CARGO_MANIFEST_DIR"))
            .parent()
            .unwrap()
            .parent()
            .unwrap()
            .join("examples")
            .join("user_service.sjm");
        let content = std::fs::read_to_string(&path).expect("Failed to read user_service.sjm");
        let tokens = tokenize(&content);
        assert!(!tokens.is_empty());
        let error_tokens: Vec<_> = tokens
            .iter()
            .filter(|t| t.kind == SyntaxKind::Error)
            .collect();
        assert!(
            error_tokens.is_empty(),
            "Found lexical error tokens: {:?}",
            error_tokens
        );
    }
}
