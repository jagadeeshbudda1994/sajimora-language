use miette::Diagnostic;
use serde::{Deserialize, Serialize};
use thiserror::Error;

#[derive(Error, Debug, Diagnostic, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub enum ContractViolation {
    #[error("Contravariant Request Invariant Violated: field '{field}' was added to '{schema}' without a default value or an 'upcast from version {previous_version}' block.")]
    #[diagnostic(
        code(sjm::contract::missing_upcast),
        help("Add an 'upcast from version {previous_version}: set {field} to ...' block or provide a default value.")
    )]
    MissingInboundUpcast {
        schema: String,
        field: String,
        previous_version: u32,
    },

    #[error("Covariant Response Invariant Violated: field '{field}' was removed or renamed in '{schema}' without a 'downcast to version {previous_version}' block.")]
    #[diagnostic(
        code(sjm::contract::missing_downcast),
        help("Add a 'downcast to version {previous_version}: set {field} to self....' block so older consumers do not break.")
    )]
    MissingOutboundDowncast {
        schema: String,
        field: String,
        previous_version: u32,
    },
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub enum Verdict {
    Pass,
    Fail(Vec<ContractViolation>),
    Inconclusive(String),
}

impl Verdict {
    pub fn is_pass(&self) -> bool {
        matches!(self, Verdict::Pass)
    }
}
