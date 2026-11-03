pub mod admission;
pub mod authority;
pub mod canonical;
pub mod envelope;
pub mod graph;
pub mod verdict;

pub use admission::{sign_envelope, verify_envelope_signature, ENVELOPE_SIGN_DOMAIN_HEADER};
pub use authority::VerdictAuthority;
pub use canonical::{canonical_json, compute_canonical_digest};
pub use envelope::{
    ContractArtifactEnvelope, EndpointSnapshot, FieldSnapshot, ManifestContent, SchemaSnapshot,
    ServiceSnapshot, ARTIFACT_ENVELOPE_VERSION_V2, FRAMEWORK_SAJIMORA_NATIVE,
};
pub use graph::{DependencyEdge, GraphEngine, ServiceGraph, ServiceNode};
pub use verdict::{ContractViolation, Verdict};

#[cfg(test)]
mod tests {
    use super::*;
    use ed25519_dalek::SigningKey;
    use sajimora_hir::{lower_hir_query, Database, SourceFile};

    #[test]
    fn test_canonical_json_sorting_and_digest() {
        let raw = serde_json::json!({
            "zebra": 1,
            "apple": 2,
            "banana": {
                "d": 4,
                "c": 3
            }
        });
        let canonical = canonical_json(&raw);
        assert_eq!(canonical, r#"{"apple":2,"banana":{"c":3,"d":4},"zebra":1}"#);

        let digest = compute_canonical_digest(&raw);
        assert_eq!(digest.len(), 64);
    }

    #[test]
    fn test_envelope_sealing_integrity_and_signing() {
        let db = Database::default();

        let path = std::path::Path::new(env!("CARGO_MANIFEST_DIR"))
            .parent()
            .unwrap()
            .parent()
            .unwrap()
            .join("examples")
            .join("user_service.sjm");
        let content = std::fs::read_to_string(&path).expect("Failed to read user_service.sjm");

        let file = SourceFile::new(&db, "user_service.sjm".to_string(), content);
        let table = lower_hir_query(&db, file);

        let mut envelope =
            VerdictAuthority::create_envelope(&table, "repo-sajimora", "user-service", 1);
        assert!(envelope.integrity.is_some());
        assert!(
            envelope.verify_integrity(),
            "Envelope integrity verification must pass on fresh seal"
        );

        // Ed25519 signing
        let csprng = [42u8; 32];
        let signing_key = SigningKey::from_bytes(&csprng);
        let verifying_key = signing_key.verifying_key();

        let sig = sign_envelope(&signing_key, &mut envelope).expect("Signing failed");
        assert_eq!(sig.len(), 128); // 64 bytes in hex
        assert!(verify_envelope_signature(&verifying_key, &envelope));

        // Tamper test: modify service_id
        envelope.service_id = "hacked-service".to_string();
        assert!(
            !envelope.verify_integrity(),
            "Tampered envelope must fail integrity check"
        );
        assert!(
            !verify_envelope_signature(&verifying_key, &envelope),
            "Tampered envelope must fail signature check"
        );
    }

    #[test]
    fn test_valid_bidirectional_evolution_passes() {
        let db = Database::default();

        // 1. Baseline Version 1
        let v1_code = r#"
define schema User version 1:
    id is UUID
    email is Email
    name is Text
    created_at is Timestamp
"#;
        let file_v1 = SourceFile::new(&db, "user_v1.sjm".to_string(), v1_code.to_string());
        let table_v1 = lower_hir_query(&db, file_v1);
        let envelope_v1 = VerdictAuthority::create_envelope(&table_v1, "repo", "svc", 1);

        // 2. Canonical Version 2 (from user_service.sjm)
        let path = std::path::Path::new(env!("CARGO_MANIFEST_DIR"))
            .parent()
            .unwrap()
            .parent()
            .unwrap()
            .join("examples")
            .join("user_service.sjm");
        let v2_code = std::fs::read_to_string(&path).expect("Failed to read user_service.sjm");

        let file_v2 = SourceFile::new(&db, "user_v2.sjm".to_string(), v2_code);
        let table_v2 = lower_hir_query(&db, file_v2);

        // Evaluate evolution v1 -> v2
        let verdict = VerdictAuthority::evaluate_evolution(&table_v2, Some(&envelope_v1));
        assert!(
            verdict.is_pass(),
            "Expected valid bidirectional evolution to PASS, but got: {:?}",
            verdict
        );
    }

    #[test]
    fn test_breaking_inbound_evolution_fails() {
        let db = Database::default();

        let v1_code = r#"
define schema User version 1:
    id is UUID
    name is Text
"#;
        let file_v1 = SourceFile::new(&db, "user_v1.sjm".to_string(), v1_code.to_string());
        let table_v1 = lower_hir_query(&db, file_v1);
        let envelope_v1 = VerdictAuthority::create_envelope(&table_v1, "repo", "svc", 1);

        // Breaking Version 2: adds required 'phone' without default and without upcast!
        let breaking_v2 = r#"
define schema User version 2:
    id is UUID
    name is Text
    phone is Text
"#;
        let file_v2 = SourceFile::new(&db, "user_v2.sjm".to_string(), breaking_v2.to_string());
        let table_v2 = lower_hir_query(&db, file_v2);

        let verdict = VerdictAuthority::evaluate_evolution(&table_v2, Some(&envelope_v1));
        match verdict {
            Verdict::Fail(violations) => {
                let has_inbound = violations.iter().any(|v| matches!(v, ContractViolation::MissingInboundUpcast { field, .. } if field == "phone"));
                assert!(
                    has_inbound,
                    "Expected MissingInboundUpcast for phone, got: {:?}",
                    violations
                );
            }
            other => panic!("Expected Verdict::Fail, got {:?}", other),
        }
    }

    #[test]
    fn test_breaking_outbound_evolution_fails() {
        let db = Database::default();

        let v1_code = r#"
define schema User version 1:
    id is UUID
    name is Text
"#;
        let file_v1 = SourceFile::new(&db, "user_v1.sjm".to_string(), v1_code.to_string());
        let table_v1 = lower_hir_query(&db, file_v1);
        let envelope_v1 = VerdictAuthority::create_envelope(&table_v1, "repo", "svc", 1);

        // Breaking Version 2: renames 'name' to 'display_name' but forgets downcast!
        let breaking_v2 = r#"
define schema User version 2:
    id is UUID
    display_name is Text (previously "name" in version 1)
"#;
        let file_v2 = SourceFile::new(&db, "user_v2.sjm".to_string(), breaking_v2.to_string());
        let table_v2 = lower_hir_query(&db, file_v2);

        let verdict = VerdictAuthority::evaluate_evolution(&table_v2, Some(&envelope_v1));
        match verdict {
            Verdict::Fail(violations) => {
                let has_outbound = violations.iter().any(|v| matches!(v, ContractViolation::MissingOutboundDowncast { field, .. } if field == "name"));
                assert!(
                    has_outbound,
                    "Expected MissingOutboundDowncast for name, got: {:?}",
                    violations
                );
            }
            other => panic!("Expected Verdict::Fail, got {:?}", other),
        }
    }

    #[test]
    fn test_cross_service_dependency_graph() {
        let db = Database::default();

        let user_code = r#"
define schema User version 1:
    id is UUID
    email is Email

define service UserService using database as db (read, write):
    to get user from GET "/api/users/{id: UUID}" -> returns User:
        return body
"#;

        let order_code = r#"
define service OrderService using database as db (read, write):
    to create order from POST "/api/orders" with body as User -> returns User:
        return body
"#;

        let user_file = SourceFile::new(&db, "user_service.sjm".to_string(), user_code.to_string());
        let order_file =
            SourceFile::new(&db, "order_service.sjm".to_string(), order_code.to_string());

        let user_table = lower_hir_query(&db, user_file);
        let order_table = lower_hir_query(&db, order_file);

        let services = vec![
            ("user_service.sjm".to_string(), user_table),
            ("order_service.sjm".to_string(), order_table),
        ];

        let graph = GraphEngine::build_graph(&services);
        assert!(graph.is_valid);
        assert_eq!(graph.nodes.len(), 2);
        assert_eq!(graph.edges.len(), 1);

        let edge = &graph.edges[0];
        assert_eq!(edge.from_service, "OrderService");
        assert_eq!(edge.to_target, "UserService");
        assert_eq!(edge.kind, "SchemaReference(User)");

        // Shared database capability
        assert!(graph.shared_capabilities.contains_key("database"));
        assert_eq!(graph.shared_capabilities["database"].len(), 2);
    }
}
