pub mod db;
pub mod hir;
pub mod lower;

pub use db::{lower_hir_query, Database, HirDb, SourceFile};
pub use hir::*;
pub use lower::lower_source_file;

#[cfg(test)]
mod tests {
    use super::*;
    use salsa::Setter;

    #[test]
    fn test_salsa_lower_user_service() {
        let db = Database::default();

        let path = std::path::Path::new(env!("CARGO_MANIFEST_DIR"))
            .parent()
            .unwrap()
            .parent()
            .unwrap()
            .join("examples")
            .join("user_service.sjm");
        let content = std::fs::read_to_string(&path).expect("Failed to read user_service.sjm");

        let file = SourceFile::new(&db, "examples/user_service.sjm".to_string(), content);

        // Run Salsa query
        let table = lower_hir_query(&db, file);

        // 1. Verify choices
        assert!(table.choices.contains_key("Role"), "Missing Role enum");
        let role = &table.choices["Role"];
        assert_eq!(role.variants, vec!["Admin", "Member", "Guest"]);

        assert!(table.choices.contains_key("AccountStatus"));
        let status = &table.choices["AccountStatus"];
        assert_eq!(
            status.variants,
            vec!["Active", "Suspended", "PendingVerification"]
        );

        // 2. Verify schema User v2
        assert!(table.schemas.contains_key("User"), "Missing User schema");
        let user = &table.schemas["User"];
        assert_eq!(user.version, Some(2));
        assert_eq!(user.fields.len(), 6);

        let display_name = user
            .fields
            .iter()
            .find(|f| f.name == "display_name")
            .unwrap();
        assert_eq!(display_name.ty, HirType::Primitive(PrimitiveType::Text));
        assert!(display_name.alias.is_some());
        let alias = display_name.alias.as_ref().unwrap();
        assert_eq!(alias.previous_name, "name");
        assert_eq!(alias.in_version, 1);

        assert_eq!(user.upcasts.len(), 1);
        assert_eq!(user.upcasts[0].from_version, 1);
        assert_eq!(user.upcasts[0].as_ident, Some("v1".to_string()));

        assert_eq!(user.downcasts.len(), 1);
        assert_eq!(user.downcasts[0].to_version, 1);

        // 3. Verify Error
        assert!(table.errors.contains_key("ApiError"), "Missing ApiError");
        let api_err = &table.errors["ApiError"];
        assert_eq!(api_err.variants.len(), 3);
        assert_eq!(api_err.variants[0].name, "Conflict");
        assert_eq!(api_err.variants[0].status_code, 409);
        assert_eq!(api_err.variants[1].name, "NotFound");
        assert_eq!(api_err.variants[1].status_code, 404);
        assert_eq!(api_err.variants[2].name, "Unauthorized");
        assert_eq!(api_err.variants[2].status_code, 401);

        // 4. Verify Native Libraries
        assert!(table.native_libs.contains_key("libcrypto"));
        let libcrypto = &table.native_libs["libcrypto"];
        assert_eq!(libcrypto.isolation, IsolationKind::InProcess);
        assert!(libcrypto.capabilities.is_empty());

        assert!(table.native_libs.contains_key("libpostgres"));
        let libpostgres = &table.native_libs["libpostgres"];
        assert_eq!(libpostgres.isolation, IsolationKind::SubprocessWorker);
        assert_eq!(libpostgres.capabilities.len(), 1);
        assert_eq!(libpostgres.capabilities[0].resource, "Network");
        assert_eq!(
            libpostgres.capabilities[0].sub_resource,
            Some("Socket".to_string())
        );
        assert_eq!(
            libpostgres.capabilities[0].args,
            vec![("port".to_string(), "5432".to_string())]
        );

        // 5. Verify Service & Capabilities
        assert!(
            table.services.contains_key("UserService"),
            "Missing UserService"
        );
        let service = &table.services["UserService"];
        assert_eq!(service.using_capabilities.len(), 2);
        assert_eq!(service.using_capabilities[0].alias, Some("db".to_string()));
        assert_eq!(
            service.using_capabilities[1].alias,
            Some("mail".to_string())
        );

        assert_eq!(service.routes.len(), 2);
        let create_user = &service.routes[0];
        assert_eq!(create_user.name, "create user");
        assert_eq!(create_user.method, "POST");
        assert_eq!(create_user.path, "/api/users");
        assert!(create_user.body_param.is_some());
        assert_eq!(
            create_user.inferred_capabilities,
            vec!["db.read", "db.write", "mail.send"]
        );

        let get_user = &service.routes[1];
        assert_eq!(get_user.name, "get user");
        assert_eq!(get_user.method, "GET");
        assert_eq!(get_user.path, "/api/users/{id: UUID}");
        assert_eq!(get_user.inferred_capabilities, vec!["db.read"]);

        // 6. Verify Startup
        assert!(table.has_startup);
    }

    #[test]
    fn test_salsa_incremental_recomputation_sub_50ms() {
        let mut db = Database::default();

        let path = std::path::Path::new(env!("CARGO_MANIFEST_DIR"))
            .parent()
            .unwrap()
            .parent()
            .unwrap()
            .join("examples")
            .join("user_service.sjm");
        let content = std::fs::read_to_string(&path).expect("Failed to read user_service.sjm");

        let file = SourceFile::new(
            &db,
            "examples/user_service.sjm".to_string(),
            content.clone(),
        );

        // Warm up / initial computation
        let initial_table = lower_hir_query(&db, file);
        assert_eq!(initial_table.schemas["User"].fields.len(), 6);

        // Mutate input: simulate a single-file edit in IDE (adding a 7th field)
        let edited_content = content.replace(
            "created_at is Timestamp",
            "created_at is Timestamp\n    updated_at is Timestamp",
        );

        file.set_text(&mut db).to(edited_content);

        // Measure incremental recomputation latency
        let start = std::time::Instant::now();
        let updated_table = lower_hir_query(&db, file);
        let elapsed = start.elapsed();

        println!("Salsa Incremental Recomputation Latency: {:?}", elapsed);
        assert_eq!(updated_table.schemas["User"].fields.len(), 7);
        assert!(
            elapsed.as_millis() < 50,
            "Incremental update took {:?}, exceeding the 50ms SLA guarantee!",
            elapsed
        );
    }

    #[test]
    fn test_lower_m2_functions_records_and_statements() {
        let db = Database::default();

        let code = r#"
define record Point:
    x as Int
    y as Int

to public compute distance with p1 as Point, p2 as Point -> returns Int:
    let dx as Int be p2.x - p1.x
    let dy as Int be p2.y - p1.y
    return dx + dy

to test mutability:
    let mutable counter be 0
    set counter to counter + 1
    return counter
"#;
        let file = SourceFile::new(&db, "test_m2.sjm".to_string(), code.to_string());
        let table = lower_hir_query(&db, file);

        // 1. Verify internal record Point
        assert!(table.records.contains_key("Point"), "Missing Point record");
        let point = &table.records["Point"];
        assert_eq!(point.fields.len(), 2);
        assert_eq!(point.fields[0].name, "x");
        assert_eq!(point.fields[0].ty, HirType::Primitive(PrimitiveType::Int));
        assert_eq!(point.fields[1].name, "y");
        assert_eq!(point.fields[1].ty, HirType::Primitive(PrimitiveType::Int));

        // 2. Verify Function "compute distance"
        assert!(
            table.functions.contains_key("compute distance"),
            "Missing compute distance function"
        );
        let func = &table.functions["compute distance"];
        assert!(func.is_public);
        assert_eq!(func.params.len(), 2);
        assert_eq!(func.params[0].0, "p1");
        assert_eq!(func.params[0].1, HirType::Custom("Point".to_string()));
        assert_eq!(func.return_type, HirType::Primitive(PrimitiveType::Int));

        let body = func.body.as_ref().expect("Function body missing");
        assert_eq!(body.stmts.len(), 3);
        match &body.stmts[0] {
            StmtDef::Let {
                name,
                is_mutable,
                ty,
                ..
            } => {
                assert_eq!(name, "dx");
                assert!(!is_mutable);
                assert_eq!(*ty, Some(HirType::Primitive(PrimitiveType::Int)));
            }
            other => panic!("Expected StmtDef::Let, got {:?}", other),
        }

        // 3. Verify Function "test mutability"
        assert!(table.functions.contains_key("test mutability"));
        let mut_func = &table.functions["test mutability"];
        let mut_body = mut_func.body.as_ref().unwrap();
        assert_eq!(mut_body.stmts.len(), 3);
        match &mut_body.stmts[0] {
            StmtDef::Let {
                name, is_mutable, ..
            } => {
                assert_eq!(name, "counter");
                assert!(*is_mutable);
            }
            other => panic!("Expected StmtDef::Let mutable, got {:?}", other),
        }
        match &mut_body.stmts[1] {
            StmtDef::Assign { target, .. } => {
                assert_eq!(target, "counter");
            }
            other => panic!("Expected StmtDef::Assign, got {:?}", other),
        }
    }

    #[test]
    fn test_m3_lower_collections_and_loops() {
        let db = Database::default();

        let code = r#"
to test loops:
    let nums be List of Int [10, 20, 30]
    let map be Map of Text to Int {"x": 100}
    for each n in nums:
        if n == 20:
            break
        otherwise:
            continue
    for i from 0 to 10:
        let elem be nums[i]
    return
"#;
        let file = SourceFile::new(&db, "test_loops.sjm".to_string(), code.to_string());
        let table = lower_hir_query(&db, file);

        assert!(table.functions.contains_key("test loops"));
        let func = &table.functions["test loops"];
        let body = func.body.as_ref().unwrap();
        assert_eq!(body.stmts.len(), 5);

        // Stmt 0: let nums
        match &body.stmts[0] {
            StmtDef::Let { name, init, .. } => {
                assert_eq!(name, "nums");
                match init {
                    ExprDef::ListLit {
                        element_type,
                        elements,
                    } => {
                        assert_eq!(*element_type, Some(HirType::Primitive(PrimitiveType::Int)));
                        assert_eq!(elements.len(), 3);
                    }
                    other => panic!("Expected ListLit, got {:?}", other),
                }
            }
            other => panic!("Expected StmtDef::Let, got {:?}", other),
        }

        // Stmt 2: for each n in nums
        match &body.stmts[2] {
            StmtDef::ForIn {
                item,
                collection,
                body,
            } => {
                assert_eq!(item, "n");
                assert_eq!(*collection, ExprDef::Var("nums".to_string()));
                assert_eq!(body.stmts.len(), 1);
            }
            other => panic!("Expected StmtDef::ForIn, got {:?}", other),
        }

        // Stmt 3: for i from 0 to 10
        match &body.stmts[3] {
            StmtDef::ForRange {
                index,
                start,
                end,
                body,
            } => {
                assert_eq!(index, "i");
                assert_eq!(*start, ExprDef::LiteralInt(0));
                assert_eq!(*end, ExprDef::LiteralInt(10));
                assert_eq!(body.stmts.len(), 1);
                match &body.stmts[0] {
                    StmtDef::Let { name, init, .. } => {
                        assert_eq!(name, "elem");
                        match init {
                            ExprDef::Index { target, index } => {
                                assert_eq!(**target, ExprDef::Var("nums".to_string()));
                                assert_eq!(**index, ExprDef::Var("i".to_string()));
                            }
                            other => panic!("Expected Index, got {:?}", other),
                        }
                    }
                    other => panic!("Expected Let in ForRange, got {:?}", other),
                }
            }
            other => panic!("Expected StmtDef::ForRange, got {:?}", other),
        }
    }

    #[test]
    fn test_m3_cst_driven_range_lowering_robustness() {
        let db = Database::default();

        let code = r#"
to test_robust_range with base as Int, limit as Int -> returns Void:
    for idx from base + 1 to limit * 2:
        let val be idx
    return
"#;
        let file = SourceFile::new(&db, "test_robust_range.sjm".to_string(), code.to_string());
        let table = lower_hir_query(&db, file);

        let func = &table.functions["test_robust_range"];
        let body = func.body.as_ref().expect("Expected function body");
        match &body.stmts[0] {
            StmtDef::ForRange {
                index,
                start,
                end,
                body,
            } => {
                assert_eq!(index, "idx");
                assert_eq!(
                    start,
                    &ExprDef::Binary {
                        op: BinaryOp::Add,
                        left: Box::new(ExprDef::Var("base".to_string())),
                        right: Box::new(ExprDef::LiteralInt(1)),
                    }
                );
                assert_eq!(
                    end,
                    &ExprDef::Binary {
                        op: BinaryOp::Mul,
                        left: Box::new(ExprDef::Var("limit".to_string())),
                        right: Box::new(ExprDef::LiteralInt(2)),
                    }
                );
                assert_eq!(body.stmts.len(), 1);
            }
            other => panic!("Expected StmtDef::ForRange, got {:?}", other),
        }
    }

    #[test]
    fn test_m4_salsa_query_invalidation_on_capability_change() {
        let mut db = Database::default();

        let initial_code = r#"
to public process_data requires io.stdout -> returns Void:
    print("hello")
    return
"#;
        let file = SourceFile::new(
            &db,
            "test_salsa_cap.sjm".to_string(),
            initial_code.to_string(),
        );
        let initial_table = lower_hir_query(&db, file);

        let func = &initial_table.functions["process_data"];
        assert_eq!(func.required_capabilities, vec!["io.stdout"]);

        // Mutate input file to add write_file (which introduces io.fs.write effect)
        let updated_code = r#"
to public process_data requires io.stdout -> returns Void:
    print("hello")
    write_file("output.txt")
    return
"#;
        file.set_text(&mut db).to(updated_code.to_string());

        let updated_table = lower_hir_query(&db, file);
        let updated_func = &updated_table.functions["process_data"];
        assert_eq!(updated_func.name, "process_data");
        // Body has 2 statements now (print and write_file)
        assert_eq!(updated_func.body.as_ref().unwrap().stmts.len(), 3); // 2 exprs + 1 return
    }
}
