use miette::{Diagnostic, SourceSpan};
use thiserror::Error;

#[derive(Error, Debug, Diagnostic, Clone, PartialEq, Eq)]
pub enum ParseError {
    #[error("Expected {expected}, found {found}")]
    #[diagnostic(code(sjm::syntax::unexpected_token))]
    UnexpectedToken {
        expected: String,
        found: String,
        #[label("here")]
        span: SourceSpan,
    },

    #[error("Unclosed indentation block")]
    #[diagnostic(code(sjm::syntax::unclosed_block))]
    UnclosedBlock {
        #[label("block started here")]
        span: SourceSpan,
    },

    #[error("Syntax error: {message}")]
    #[diagnostic(code(sjm::syntax::general))]
    General {
        message: String,
        #[label("here")]
        span: SourceSpan,
    },
}
