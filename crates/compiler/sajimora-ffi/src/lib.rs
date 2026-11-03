pub mod c_header;
pub mod isolation;

pub use c_header::CHeaderGenerator;
pub use isolation::{NativeExecutionPlan, NativeLibraryManager};

#[cfg(test)]
mod tests {
    use super::*;
    use sajimora_hir::{lower_hir_query, Database, SourceFile};
    use std::collections::HashSet;

    #[test]
    fn test_c_header_generation_user_service() {
        let code = r#"
define choices for Role:
    Admin, Member, Guest

define choices for AccountStatus:
    Active, Suspended

define schema User version 2:
    id is UUID
    email is Email
    display_name is Text
    role is Role, default Member
    status is AccountStatus, default Active
    created_at is Timestamp

define service UserService using database as db (read, write), mailer as mail (send):
    to get user from GET "/api/users/{id: UUID}" -> returns User:
        return body
"#;

        let db = Database::default();
        let source_file = SourceFile::new(&db, "user_service.sjm".to_string(), code.to_string());
        let table = lower_hir_query(&db, source_file);

        let header = CHeaderGenerator::generate_header(&table, "user_service");
        assert!(header.contains("#ifndef SJM_USER_SERVICE_H"));
        assert!(header.contains("typedef struct sjm_uuid_t"));
        assert!(header.contains("typedef enum sjm_role_t {"));
        assert!(header.contains("SJM_ROLE_ADMIN = 0"));
        assert!(header.contains("typedef struct sjm_user_t {"));
        assert!(header.contains("sjm_uuid_t id;"));
        assert!(header.contains("sjm_string_t email;"));
        assert!(header.contains("sjm_role_t role;"));
        assert!(header.contains("int32_t sjm_user_service_get_user("));
    }

    #[test]
    fn test_two_tier_native_library_isolation() {
        let code = r#"
define native library libcrypto:
    source is "crates/crypto"
    isolation is InProcess
    requires capabilities: []

define native library libpostgres:
    source is "crates/pg_driver"
    isolation is SubprocessWorker
    requires capabilities: [Network.Socket(port: 5432)]
"#;

        let db = Database::default();
        let source_file = SourceFile::new(&db, "native.sjm".to_string(), code.to_string());
        let table = lower_hir_query(&db, source_file);

        let mut granted = HashSet::new();
        granted.insert("Network.Socket".to_string());

        let plans = NativeLibraryManager::plan_native_libraries(&table, &granted)
            .expect("Planning should succeed");

        assert_eq!(plans.len(), 2);
        assert!(plans.iter().any(|p| matches!(p, NativeExecutionPlan::InProcessDirect { lib_name, .. } if lib_name == "libcrypto")));
        assert!(plans.iter().any(|p| matches!(p, NativeExecutionPlan::SubprocessIsolated { lib_name, sandbox_port: Some(5432), .. } if lib_name == "libpostgres")));
    }
}
