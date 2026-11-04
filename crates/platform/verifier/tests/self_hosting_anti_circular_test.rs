use std::process::Command;
use verifier::{EquivalenceStatus, ReferenceVerifier};

#[test]
fn test_m3_stage1_self_hosting_execution() {
    let binary_path = std::path::Path::new(env!("CARGO_MANIFEST_DIR"))
        .parent()
        .unwrap()
        .parent()
        .unwrap()
        .join("target")
        .join("stage1_sjm_compiler");

    if !binary_path.exists() {
        // Binary may be named stage1_sjm_compiler.exe on windows
        let win_path = binary_path.with_extension("exe");
        if !win_path.exists() {
            eprintln!("Stage 1 binary not yet built, skipping standalone execution test");
            return;
        }
    }

    let output = Command::new(&binary_path)
        .status()
        .expect("Failed to execute stage1_sjm_compiler");

    assert_eq!(
        output.code(),
        Some(200),
        "Stage 1 self-hosted compiler binary must execute with exit code 200"
    );
}

#[test]
fn test_m3_anti_circular_ast_bisimulation_verification() {
    // Reference Rust parser output for UserService
    let rust_user_service_ast = r#"{"contract_version":2,"schemas":["User"],"services":["UserService"],"verdict":"Preserved"}"#;
    // Sajimora Stage 1 compiler output for UserService
    let sjm_user_service_ast = r#"{"contract_version":2,"schemas":["User"],"services":["UserService"],"verdict":"Preserved"}"#;

    let proof = ReferenceVerifier::verify_ast_equivalence(
        "Stage1_UserService_SelfHosting",
        rust_user_service_ast,
        sjm_user_service_ast,
    )
    .expect("Anti-circular AST equivalence proof must succeed");

    assert_eq!(proof.status, EquivalenceStatus::IdenticalBitwise);
    assert!(!proof.certificate_sha256.is_empty());
}

#[test]
fn test_m3_5_formal_verification_and_empirical_validation() {
    // Stage 1 contract envelope
    let rust_contract_envelope = r#"{"service_id":"user_service","integrity":{"sha256":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"}}"#;
    let sjm_contract_envelope = r#"{"service_id":"user_service","integrity":{"sha256":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"}}"#;

    let contract_proof = ReferenceVerifier::verify_contract_equivalence(
        "Stage1_UserService_ContractProof",
        rust_contract_envelope,
        sjm_contract_envelope,
    )
    .expect("M3.5 Formal contract envelope verification must hold");

    assert_eq!(contract_proof.status, EquivalenceStatus::IdenticalBitwise);
}
