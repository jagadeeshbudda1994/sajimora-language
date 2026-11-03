//! Permanent v0.5 Backward-Compatibility Golden Regression Test Suite
//!
//! Asserts that all future language updates in v1.0 strictly preserve v0.5
//! microservice parsing, HIR lowering, capability security, and Ed25519 contract sealing.

use ed25519_dalek::SigningKey;
use sajimora_contract::{sign_envelope, verify_envelope_signature, VerdictAuthority};
use sajimora_hir::{lower_hir_query, Database, SourceFile};
use sajimora_parser::parse;

#[test]
fn test_golden_v05_user_service_regression() {
    let manifest_dir = std::path::Path::new(env!("CARGO_MANIFEST_DIR"));
    let root = manifest_dir.parent().unwrap().parent().unwrap();
    let user_service_path = root.join("examples").join("user_service.sjm");

    let source = std::fs::read_to_string(&user_service_path)
        .expect("Failed to read golden v0.5 fixture: examples/user_service.sjm");

    // 1. Lossless CST Parsing
    let (_tree, errors) = parse(&source);
    assert!(
        errors.is_empty(),
        "Golden v0.5 fixture must parse with 0 errors: {:?}",
        errors
    );

    // 2. Salsa HIR Lowering
    let db = Database::default();
    let file = SourceFile::new(&db, "user_service.sjm".to_string(), source.clone());
    let table = lower_hir_query(&db, file);

    // Assert v0.5 structure
    assert!(
        table.schemas.contains_key("User"),
        "Must contain User schema"
    );
    assert!(
        table.services.contains_key("UserService"),
        "Must contain UserService"
    );

    let user_service = &table.services["UserService"];
    assert_eq!(
        user_service.routes.len(),
        2,
        "Must contain exactly 2 HTTP routes"
    );

    // 3. Sealed Contract Envelope & RFC 8785 Digest
    let mut envelope =
        VerdictAuthority::create_envelope(&table, "repo-sajimora", "user-service", 2);
    assert!(
        envelope.verify_integrity(),
        "Envelope integrity must match RFC 8785 canonical hash"
    );

    // 4. Ed25519 Signature Admission
    let signing_key = SigningKey::from_bytes(&[7u8; 32]);
    let sign_res = sign_envelope(&signing_key, &mut envelope);
    assert!(sign_res.is_ok(), "Signing envelope must succeed");

    let verified = verify_envelope_signature(&signing_key.verifying_key(), &envelope);
    assert!(verified, "Golden envelope signature must verify");
}

#[test]
fn test_golden_v05_order_service_regression() {
    let manifest_dir = std::path::Path::new(env!("CARGO_MANIFEST_DIR"));
    let root = manifest_dir.parent().unwrap().parent().unwrap();
    let order_service_path = root.join("examples").join("order_service.sjm");

    let source = std::fs::read_to_string(&order_service_path)
        .expect("Failed to read golden v0.5 fixture: examples/order_service.sjm");

    let (_tree, errors) = parse(&source);
    assert!(
        errors.is_empty(),
        "Golden order_service.sjm must parse with 0 errors: {:?}",
        errors
    );

    let db = Database::default();
    let file = SourceFile::new(&db, "order_service.sjm".to_string(), source);
    let table = lower_hir_query(&db, file);

    assert!(table.schemas.contains_key("Order"));
    assert!(table.services.contains_key("OrderService"));
}
