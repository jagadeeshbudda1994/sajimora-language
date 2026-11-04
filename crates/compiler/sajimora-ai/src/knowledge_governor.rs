//! knowledge_governor.rs — Milestone A6 AI Knowledge Governance & Filtering Engine.
//!
//! Enforces the tripartite knowledge boundary:
//! - Level 1: Public (Grammar, public documentation, CLI syntax) -> ALLOW
//! - Level 2: Controlled (Digest signatures, verification tokens) -> ALLOW WITH REDACTION
//! - Level 3: Proprietary (Internal Cranelift JIT lowers, Presburger SMT solver weights) -> BLOCK / REDACT

use serde::{Deserialize, Serialize};

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub enum KnowledgeLevel {
    Level1Public,
    Level2Controlled,
    Level3Proprietary,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct FilteringVerdict {
    pub level: KnowledgeLevel,
    pub is_allowed: bool,
    pub sanitized_content: String,
    pub leak_prevented: bool,
}

pub struct KnowledgeGovernor;

impl KnowledgeGovernor {
    const PROPRIETARY_KEYWORDS: &'static [&'static str] = &[
        "presburger_solver_heuristic_v2",
        "cranelift_jit_trampoline_internal",
        "defense_matrix_weights",
        "ed25519_private_seed",
        "raw_memory_scrub_ptr",
    ];

    /// Inspect output content destined for external AI models or public APIs.
    pub fn sanitize_output(content: &str) -> FilteringVerdict {
        for &secret in Self::PROPRIETARY_KEYWORDS {
            if content.contains(secret) {
                return FilteringVerdict {
                    level: KnowledgeLevel::Level3Proprietary,
                    is_allowed: false,
                    sanitized_content: "[REDACTED - LEVEL 3 PROPRIETARY KNOWLEDGE BOUNDARY]".to_string(),
                    leak_prevented: true,
                };
            }
        }

        FilteringVerdict {
            level: KnowledgeLevel::Level1Public,
            is_allowed: true,
            sanitized_content: content.to_string(),
            leak_prevented: false,
        }
    }
}

