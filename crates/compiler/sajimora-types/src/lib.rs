pub mod capability;
pub mod checker;
pub mod diagnostic;
pub mod memory;
pub mod ownership;
pub mod scope;

pub use capability::{
    is_capability_satisfied, verify_sandbox_operation, verify_sandbox_path, CapabilityChecker,
};
pub use checker::{check_types, TypeChecker};
pub use diagnostic::{TypeError, TypeWarning};
pub use memory::{MemoryRegion, MemoryScopeTracker};
pub use ownership::{BorrowRecord, OwnershipState, OwnershipTracker};
pub use scope::{Scope, ScopeManager, VariableBinding};

#[cfg(test)]
mod tests {
    use super::*;
    use sajimora_hir::{
        lower_hir_query, Database, HirType, PrimitiveType, SourceFile, SymbolTable,
    };

    #[test]
    fn test_type_check_user_service_passes() {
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
        let table = lower_hir_query(&db, file);

        let errors = check_types(&table);
        assert!(
            errors.is_empty(),
            "Expected user_service.sjm to pass type checking with 0 errors, got: {:?}",
            errors
        );
    }

    #[test]
    fn test_undeclared_capability_rejected() {
        let db = Database::default();

        let code = r#"
define service BadService using database as db (read):
    to create user from POST "/api/users" with body as User -> returns User:
        save body into db.users as saved_user
        return saved_user
"#;
        let file = SourceFile::new(&db, "test.sjm".to_string(), code.to_string());
        let table = lower_hir_query(&db, file);

        let errors = check_types(&table);
        let has_cap_err = errors
            .iter()
            .any(|e| matches!(e, TypeError::UndeclaredCapability { .. }));
        assert!(
            has_cap_err,
            "Expected UndeclaredCapability error, but got: {:?}",
            errors
        );
    }

    #[test]
    fn test_memory_escape_violation_rejected() {
        let mut tracker = MemoryScopeTracker::new();
        tracker.bind("request_dto", MemoryRegion::RequestArena);

        let res = tracker.verify_assignment("request_dto", MemoryRegion::ApplicationStore, false);
        assert!(res.is_err());
        assert!(matches!(
            res.unwrap_err(),
            TypeError::MemoryEscapeViolation { .. }
        ));

        let res_detached =
            tracker.verify_assignment("request_dto", MemoryRegion::ApplicationStore, true);
        assert!(res_detached.is_ok());
    }

    // -------------------------------------------------------------------------
    // Milestone M2 Semantic Tests
    // -------------------------------------------------------------------------

    #[test]
    fn test_m2_same_scope_shadowing_rejection_e101() {
        let db = Database::default();

        let code = r#"
to test duplicate:
    let x be 10
    let x be 20
    return
"#;
        let file = SourceFile::new(&db, "test_e101.sjm".to_string(), code.to_string());
        let table = lower_hir_query(&db, file);

        let errors = check_types(&table);
        let has_e101 = errors
            .iter()
            .any(|e| matches!(e, TypeError::DuplicateIdentifier { name, .. } if name == "x"));
        assert!(
            has_e101,
            "Expected DuplicateIdentifier [E101], got: {:?}",
            errors
        );
    }

    #[test]
    fn test_m2_nested_scope_shadowing_warning_w102() {
        let db = Database::default();

        let code = r#"
to test shadowing:
    let x be 100
    if true:
        let x be 200
        return
    return
"#;
        let file = SourceFile::new(&db, "test_w102.sjm".to_string(), code.to_string());
        let table = lower_hir_query(&db, file);

        let checker = TypeChecker::new(&table);
        let (errors, warnings) = checker.check_with_warnings();
        assert!(errors.is_empty(), "Expected 0 errors, got: {:?}", errors);
        let has_w102 = warnings
            .iter()
            .any(|w| matches!(w, TypeWarning::ShadowingOuterBinding { name, .. } if name == "x"));
        assert!(
            has_w102,
            "Expected ShadowingOuterBinding [W102] warning, got: {:?}",
            warnings
        );
    }

    #[test]
    fn test_m2_immutability_by_default_rejects_reassign_e103() {
        let db = Database::default();

        let code = r#"
to test immutability:
    let total be 100
    set total to 200
    return total
"#;
        let file = SourceFile::new(&db, "test_e103.sjm".to_string(), code.to_string());
        let table = lower_hir_query(&db, file);

        let errors = check_types(&table);
        let has_e103 = errors
            .iter()
            .any(|e| matches!(e, TypeError::ReassignImmutable { name, .. } if name == "total"));
        assert!(
            has_e103,
            "Expected ReassignImmutable [E103], got: {:?}",
            errors
        );
    }

    #[test]
    fn test_m2_explicit_mutability_allows_reassign() {
        let db = Database::default();

        let code = r#"
to test mutable -> returns Int:
    let mutable counter be 0
    set counter to 42
    return counter
"#;
        let file = SourceFile::new(&db, "test_mut.sjm".to_string(), code.to_string());
        let table = lower_hir_query(&db, file);

        let errors = check_types(&table);
        assert!(
            errors.is_empty(),
            "Expected explicit mutable assignment to succeed, got errors: {:?}",
            errors
        );
    }

    #[test]
    fn test_m2_missing_return_on_execution_path_e104() {
        let db = Database::default();

        let code = r#"
to calculate value -> returns Int:
    let x be 10
"#;
        let file = SourceFile::new(&db, "test_e104.sjm".to_string(), code.to_string());
        let table = lower_hir_query(&db, file);

        let errors = check_types(&table);
        let has_e104 = errors.iter().any(|e| matches!(e, TypeError::MissingReturn { function, .. } if function == "calculate value"));
        assert!(has_e104, "Expected MissingReturn [E104], got: {:?}", errors);
    }

    #[test]
    fn test_m2_ownership_value_copy_vs_heap_move() {
        let db = Database::default();

        // 1. Primitive Int has Value Copy Semantics: using after assignment is valid!
        let copy_code = r#"
to test copy -> returns Int:
    let a be 42
    let b be a
    return a + b
"#;
        let file = SourceFile::new(&db, "test_copy.sjm".to_string(), copy_code.to_string());
        let table = lower_hir_query(&db, file);
        let errors = check_types(&table);
        assert!(
            errors.is_empty(),
            "Primitive copy should not trigger use-after-move, got: {:?}",
            errors
        );

        // 2. Dynamic Text has Single-Owner Move Semantics: using original after assignment is rejected!
        let move_code = r#"
to test move -> returns Text:
    let original as Text be "hello"
    let transferred be original
    return original
"#;
        let file_move = SourceFile::new(&db, "test_move.sjm".to_string(), move_code.to_string());
        let table_move = lower_hir_query(&db, file_move);
        let errors_move = check_types(&table_move);
        let has_e105 = errors_move
            .iter()
            .any(|e| matches!(e, TypeError::UseAfterMove { name, .. } if name == "original"));
        assert!(
            has_e105,
            "Expected UseAfterMove [E105] on Text value, got: {:?}",
            errors_move
        );
    }

    #[test]
    fn test_m2_use_after_move_reinitialization() {
        let db = Database::default();

        // Reassigning to a moved mutable variable reinitializes it!
        let code = r#"
to test reinit -> returns Text:
    let mutable msg as Text be "first"
    let other be msg
    set msg to "second"
    return msg
"#;
        let file = SourceFile::new(&db, "test_reinit.sjm".to_string(), code.to_string());
        let table = lower_hir_query(&db, file);
        let errors = check_types(&table);
        assert!(
            errors.is_empty(),
            "Reassigning to moved mutable variable should reinitialize it, got: {:?}",
            errors
        );
    }

    #[test]
    fn test_m2_local_reference_escape_rejected_e106() {
        let db = Database::default();

        let code = r#"
to escape local reference -> returns Int:
    let local be 42
    return &local
"#;
        let file = SourceFile::new(&db, "test_e106.sjm".to_string(), code.to_string());
        let table = lower_hir_query(&db, file);

        let errors = check_types(&table);
        let has_e106 = errors
            .iter()
            .any(|e| matches!(e, TypeError::LocalReferenceEscape { name, .. } if name == "local"));
        assert!(
            has_e106,
            "Expected LocalReferenceEscape [E106], got: {:?}",
            errors
        );
    }

    #[test]
    fn test_m2_exclusive_mutable_borrowing_aliasing_xor_mutability_e107_e108() {
        let db = Database::default();

        // [E107]: Cannot borrow as mutable while immutably borrowed
        let code_e107 = r#"
to test conflict 1:
    let mutable num be 10
    let r1 be &num
    let r2 be &mutable num
    return
"#;
        let file1 = SourceFile::new(&db, "test_e107.sjm".to_string(), code_e107.to_string());
        let table1 = lower_hir_query(&db, file1);
        let errors1 = check_types(&table1);
        let has_e107 = errors1.iter().any(|e| matches!(e, TypeError::CannotBorrowMutWhileImmutBorrowed { name, .. } if name == "num"));
        assert!(
            has_e107,
            "Expected CannotBorrowMutWhileImmutBorrowed [E107], got: {:?}",
            errors1
        );

        // [E108]: Cannot borrow while exclusively borrowed as mutable
        let code_e108 = r#"
to test conflict 2:
    let mutable num be 10
    let mr be &mutable num
    let r be &num
    return
"#;
        let file2 = SourceFile::new(&db, "test_e108.sjm".to_string(), code_e108.to_string());
        let table2 = lower_hir_query(&db, file2);
        let errors2 = check_types(&table2);
        let has_e108 = errors2.iter().any(
            |e| matches!(e, TypeError::CannotBorrowWhileMutBorrowed { name, .. } if name == "num"),
        );
        assert!(
            has_e108,
            "Expected CannotBorrowWhileMutBorrowed [E108], got: {:?}",
            errors2
        );
    }

    #[test]
    fn test_m2_internal_define_record_validation() {
        let db = Database::default();

        // Valid record Point
        let code = r#"
define record Point:
    x as Int
    y as Int

to origin -> returns Point:
    let p as Point be Point
    return p
"#;
        let file = SourceFile::new(&db, "test_record.sjm".to_string(), code.to_string());
        let table = lower_hir_query(&db, file);

        assert!(table.records.contains_key("Point"));
        assert!(
            !table.schemas.contains_key("Point"),
            "Record must not be inserted into schemas"
        );

        let errors = check_types(&table);
        assert!(
            errors.is_empty(),
            "Valid record Point should pass with 0 errors, got: {:?}",
            errors
        );
    }

    #[test]
    fn test_m2_record_duplicate_field_rejected() {
        let mut table = SymbolTable::default();
        table.records.insert(
            "BadRecord".to_string(),
            sajimora_hir::RecordDef {
                name: "BadRecord".to_string(),
                fields: vec![
                    sajimora_hir::FieldDef {
                        name: "x".to_string(),
                        ty: HirType::Primitive(PrimitiveType::Int),
                        default_val: None,
                        alias: None,
                    },
                    sajimora_hir::FieldDef {
                        name: "x".to_string(),
                        ty: HirType::Primitive(PrimitiveType::Int),
                        default_val: None,
                        alias: None,
                    },
                ],
            },
        );

        let errors = check_types(&table);
        let has_dup = errors.iter().any(
            |e| matches!(e, TypeError::DuplicateIdentifier { name, .. } if name == "BadRecord.x"),
        );
        assert!(
            has_dup,
            "Expected duplicate field error in record, got: {:?}",
            errors
        );
    }

    #[test]
    fn test_m2_lexical_scope_outer_access_and_lexical_borrow_release() {
        let db = Database::default();

        // Inner block accesses outer variable 'base'.
        // Inner block borrows 'base', but once the inner block finishes,
        // the borrow is released so 'base' can be modified again!
        let code = r#"
to test scope -> returns Int:
    let mutable base be 10
    if true:
        let r be &base
        return 1
    otherwise:
        return 2
"#;
        let file = SourceFile::new(&db, "test_scope.sjm".to_string(), code.to_string());
        let table = lower_hir_query(&db, file);

        let errors = check_types(&table);
        assert!(
            errors.is_empty(),
            "Inner scope access and return should succeed, got: {:?}",
            errors
        );
    }

    #[test]
    fn test_m2_type_mismatch_in_binary_expression() {
        let db = Database::default();

        let code = r#"
to bad addition -> returns Int:
    let a be 10
    let b as Text be "hello"
    return a + b
"#;
        let file = SourceFile::new(&db, "test_mismatch.sjm".to_string(), code.to_string());
        let table = lower_hir_query(&db, file);

        let errors = check_types(&table);
        let has_mismatch = errors
            .iter()
            .any(|e| matches!(e, TypeError::TypeMismatch { .. }));
        assert!(
            has_mismatch,
            "Expected TypeMismatch on Int + Text, got: {:?}",
            errors
        );
    }

    #[test]
    fn test_m2_audit_comment_and_escaped_string_handling() {
        let db = Database::default();

        let code = r#"
to test comments and strings -> returns Text:
    let count as Int be 10 # this is a trailing comment
    let msg as Text be "hello \" + \" world" # escaped quote
    return msg
"#;
        let file = SourceFile::new(&db, "test_comments.sjm".to_string(), code.to_string());
        let table = lower_hir_query(&db, file);

        let errors = check_types(&table);
        assert!(
            errors.is_empty(),
            "Expected 0 errors on comments and escaped strings, got: {:?}",
            errors
        );
    }

    #[test]
    fn test_m2_audit_unreachable_code_warning_w103() {
        let db = Database::default();

        let code = r#"
to test unreachable -> returns Int:
    return 42
    let x be 100
"#;
        let file = SourceFile::new(&db, "test_unreachable.sjm".to_string(), code.to_string());
        let table = lower_hir_query(&db, file);

        let checker = TypeChecker::new(&table);
        let (errors, warnings) = checker.check_with_warnings();
        assert!(errors.is_empty(), "Expected 0 errors, got: {:?}", errors);
        let has_w103 = warnings
            .iter()
            .any(|w| matches!(w, TypeWarning::UnreachableCode { .. }));
        assert!(
            has_w103,
            "Expected UnreachableCode [W103] warning, got: {:?}",
            warnings
        );
    }

    #[test]
    fn test_m3_collection_types_and_indexing_passes() {
        let db = Database::default();

        let code = r#"
to test collections -> returns Int:
    let nums be List of Int [10, 20, 30]
    let map be Map of Text to Int {"key": 100}
    let first be nums[0]
    return first
"#;
        let file = SourceFile::new(&db, "test_col.sjm".to_string(), code.to_string());
        let table = lower_hir_query(&db, file);

        let errors = check_types(&table);
        assert!(
            errors.is_empty(),
            "Expected clean typecheck for collections and indexing, got: {:?}",
            errors
        );
    }

    #[test]
    fn test_m3_indexing_with_invalid_type_rejected() {
        let db = Database::default();

        let code = r#"
to test invalid index -> returns Int:
    let nums be List of Int [10, 20, 30]
    let bad be nums["hello"]
    return bad
"#;
        let file = SourceFile::new(&db, "test_bad_index.sjm".to_string(), code.to_string());
        let table = lower_hir_query(&db, file);

        let errors = check_types(&table);
        let has_mismatch = errors
            .iter()
            .any(|e| matches!(e, TypeError::TypeMismatch { .. }));
        assert!(
            has_mismatch,
            "Expected TypeMismatch on non-Int list index, got: {:?}",
            errors
        );
    }

    #[test]
    fn test_m3_collection_single_owner_move_semantics() {
        let db = Database::default();

        let code = r#"
to test collection move -> returns Int:
    let items be List of Int [1, 2, 3]
    let transferred be items
    let bad be items[0]
    return bad
"#;
        let file = SourceFile::new(&db, "test_col_move.sjm".to_string(), code.to_string());
        let table = lower_hir_query(&db, file);

        let errors = check_types(&table);
        let has_e105 = errors
            .iter()
            .any(|e| matches!(e, TypeError::UseAfterMove { name, .. } if name == "items"));
        assert!(
            has_e105,
            "Expected UseAfterMove [E105] on moved collection, got: {:?}",
            errors
        );
    }

    #[test]
    fn test_m3_cannot_mutate_collection_during_iteration_e301() {
        let db = Database::default();

        let code = r#"
to test iteration mutation -> returns Void:
    let mutable items be List of Int [1, 2, 3]
    for each x in items:
        set items to List of Int [4, 5, 6]
    return
"#;
        let file = SourceFile::new(&db, "test_iter_mut.sjm".to_string(), code.to_string());
        let table = lower_hir_query(&db, file);

        let errors = check_types(&table);
        let has_e301 = errors.iter().any(
            |e| matches!(e, TypeError::CannotMutateDuringIteration { name, .. } if name == "items"),
        );
        assert!(
            has_e301,
            "Expected CannotMutateDuringIteration [E301], got: {:?}",
            errors
        );
    }

    #[test]
    fn test_m3_for_range_bounds_type_checking() {
        let db = Database::default();

        let code = r#"
to test range bounds -> returns Void:
    let mutable total be 0
    for i from 0 to 10:
        set total to total + i
    return
"#;
        let file = SourceFile::new(&db, "test_range.sjm".to_string(), code.to_string());
        let table = lower_hir_query(&db, file);

        let errors = check_types(&table);
        assert!(
            errors.is_empty(),
            "Expected valid range iteration to pass, got: {:?}",
            errors
        );

        // Negative: Non-Int range bound
        let bad_code = r#"
to test bad range -> returns Void:
    for i from "start" to 10:
        return
"#;
        let bad_file = SourceFile::new(&db, "test_bad_range.sjm".to_string(), bad_code.to_string());
        let bad_table = lower_hir_query(&db, bad_file);
        let bad_errors = check_types(&bad_table);
        let has_mismatch = bad_errors
            .iter()
            .any(|e| matches!(e, TypeError::TypeMismatch { .. }));
        assert!(
            has_mismatch,
            "Expected TypeMismatch on non-Int range bound, got: {:?}",
            bad_errors
        );
    }

    #[test]
    fn test_m3_break_and_continue_outside_loop_rejected_e302() {
        let db = Database::default();

        let code = r#"
to test bad jump -> returns Void:
    break
    return
"#;
        let file = SourceFile::new(&db, "test_bad_jump.sjm".to_string(), code.to_string());
        let table = lower_hir_query(&db, file);

        let errors = check_types(&table);
        let has_e302 = errors
            .iter()
            .any(|e| matches!(e, TypeError::BreakOutsideLoop { .. }));
        assert!(
            has_e302,
            "Expected BreakOutsideLoop [E302], got: {:?}",
            errors
        );

        let cont_code = r#"
to test bad continue -> returns Void:
    continue
    return
"#;
        let cont_file =
            SourceFile::new(&db, "test_bad_cont.sjm".to_string(), cont_code.to_string());
        let cont_table = lower_hir_query(&db, cont_file);
        let cont_errors = check_types(&cont_table);
        let has_cont_e302 = cont_errors
            .iter()
            .any(|e| matches!(e, TypeError::ContinueOutsideLoop { .. }));
        assert!(
            has_cont_e302,
            "Expected ContinueOutsideLoop [E302], got: {:?}",
            cont_errors
        );
    }

    #[test]
    fn test_m3_break_and_continue_inside_loop_passes() {
        let db = Database::default();

        let code = r#"
to test valid jumps -> returns Void:
    let items be List of Int [1, 2, 3]
    for each x in items:
        if x == 2:
            break
        otherwise:
            continue
    return
"#;
        let file = SourceFile::new(&db, "test_valid_jumps.sjm".to_string(), code.to_string());
        let table = lower_hir_query(&db, file);

        let errors = check_types(&table);
        assert!(
            errors.is_empty(),
            "Expected break and continue inside loop to pass, got: {:?}",
            errors
        );
    }

    #[test]
    fn test_m3_for_range_boundary_semantics() {
        let db = Database::default();

        let code = r#"
to test_ranges -> returns Void:
    # 1. Empty range: 0 to 0 (0 iterations)
    for i from 0 to 0:
        let a be i

    # 2. Single-element range: 0 to 1 (1 iteration: i = 0)
    for j from 0 to 1:
        let b be j

    # 3. Normal range: 0 to 5 (5 iterations: 0, 1, 2, 3, 4)
    for k from 0 to 5:
        let c be k

    # 4. Reversed range: 5 to 0 (0 iterations: forward progress halts immediately)
    for r from 5 to 0:
        let d be r

    return
"#;
        let file = SourceFile::new(&db, "test_ranges.sjm".to_string(), code.to_string());
        let table = lower_hir_query(&db, file);
        let errors = check_types(&table);
        assert!(
            errors.is_empty(),
            "Expected all range boundary cases to pass typechecking, got: {:?}",
            errors
        );
    }

    #[test]
    fn test_m3_map_heterogeneous_key_rejected() {
        let db = Database::default();

        let code = r#"
to test_hetero_map_key -> returns Void:
    let bad_map be {"first": 1, 42: 2}
    return
"#;
        let file = SourceFile::new(&db, "test_hetero_map_key.sjm".to_string(), code.to_string());
        let table = lower_hir_query(&db, file);
        let errors = check_types(&table);
        let has_mismatch = errors
            .iter()
            .any(|e| matches!(e, TypeError::TypeMismatch { .. }));
        assert!(
            has_mismatch,
            "Expected TypeMismatch on heterogeneous map keys, got: {:?}",
            errors
        );
    }

    #[test]
    fn test_m3_map_duplicate_key_rejected_e101() {
        let db = Database::default();

        let code = r#"
to test_dup_map_key -> returns Void:
    let bad_map be {"first": 1, "first": 2}
    return
"#;
        let file = SourceFile::new(&db, "test_dup_map_key.sjm".to_string(), code.to_string());
        let table = lower_hir_query(&db, file);
        let errors = check_types(&table);
        let has_e101 = errors.iter().any(
            |e| matches!(e, TypeError::DuplicateIdentifier { name, .. } if name.contains("first")),
        );
        assert!(
            has_e101,
            "Expected DuplicateIdentifier [E101] on duplicate map key, got: {:?}",
            errors
        );
    }

    // -------------------------------------------------------------------------
    // Milestone M4: Transitive Capability & Effect Algebra Tests
    // -------------------------------------------------------------------------

    #[test]
    fn test_m4_private_function_infers_capabilities_automatically() {
        let db = Database::default();

        let code = r#"
to internal_worker with msg as Text -> returns Void:
    print(msg)
    return
"#;
        let file = SourceFile::new(&db, "test_m4_private.sjm".to_string(), code.to_string());
        let table = lower_hir_query(&db, file);
        let errors = check_types(&table);
        assert!(
            errors.is_empty(),
            "Private function should infer capabilities without error, got: {:?}",
            errors
        );
    }

    #[test]
    fn test_m4_public_function_requires_explicit_declaration_e201() {
        let db = Database::default();

        let code = r#"
to public publish_log with msg as Text -> returns Void:
    print(msg)
    return
"#;
        let file = SourceFile::new(
            &db,
            "test_m4_public_missing.sjm".to_string(),
            code.to_string(),
        );
        let table = lower_hir_query(&db, file);
        let errors = check_types(&table);
        let has_e201 = errors.iter().any(|e| matches!(e, TypeError::UndeclaredCapabilityCaller { capability, .. } if capability == "io.stdout"));
        assert!(has_e201, "Expected UndeclaredCapabilityCaller [E201] for undeclared public capability, got: {:?}", errors);
    }

    #[test]
    fn test_m4_public_function_with_valid_requires_passes() {
        let db = Database::default();

        let code = r#"
to public publish_log with msg as Text requires io.stdout -> returns Void:
    print(msg)
    return
"#;
        let file = SourceFile::new(
            &db,
            "test_m4_public_valid.sjm".to_string(),
            code.to_string(),
        );
        let table = lower_hir_query(&db, file);
        let errors = check_types(&table);
        assert!(
            errors.is_empty(),
            "Public function with declared requires should pass, got: {:?}",
            errors
        );
    }

    #[test]
    fn test_m4_transitive_call_graph_capability_propagation_e201() {
        let db = Database::default();

        let code = r#"
to helper_write with data as Text -> returns Void:
    write_file(data)
    return

to public audit_trail with entry as Text requires io.stdout -> returns Void:
    helper_write(entry)
    return
"#;
        let file = SourceFile::new(
            &db,
            "test_m4_transitive_missing.sjm".to_string(),
            code.to_string(),
        );
        let table = lower_hir_query(&db, file);
        let errors = check_types(&table);
        let has_e201 = errors.iter().any(|e| matches!(e, TypeError::UndeclaredCapabilityCaller { capability, callee, .. } if capability == "io.fs.write" && callee.as_deref() == Some("helper_write")));
        assert!(has_e201, "Expected transitive [E201] for unpropagated callee capability 'io.fs.write', got: {:?}", errors);
    }

    #[test]
    fn test_m4_transitive_call_graph_capability_propagation_passes() {
        let db = Database::default();

        let code = r#"
to helper_write with data as Text -> returns Void:
    write_file(data)
    return

to public audit_trail with entry as Text requires io.fs.write, io.stdout -> returns Void:
    helper_write(entry)
    print("Logged")
    return
"#;
        let file = SourceFile::new(
            &db,
            "test_m4_transitive_valid.sjm".to_string(),
            code.to_string(),
        );
        let table = lower_hir_query(&db, file);
        let errors = check_types(&table);
        assert!(
            errors.is_empty(),
            "Transitive calls with all capabilities declared should pass, got: {:?}",
            errors
        );
    }

    #[test]
    fn test_m4_application_root_permission_boundary_e201() {
        let db = Database::default();

        let code = r#"
to save_config with text as Text -> returns Void:
    write_file(text)
    return

to start application with permission to read files:
    save_config("config")
    return
"#;
        let file = SourceFile::new(
            &db,
            "test_m4_root_missing.sjm".to_string(),
            code.to_string(),
        );
        let table = lower_hir_query(&db, file);
        let errors = check_types(&table);
        let has_e201 = errors.iter().any(|e| matches!(e, TypeError::UndeclaredCapabilityCaller { caller, capability, .. } if caller == "application entry point" && capability == "io.fs.write"));
        assert!(
            has_e201,
            "Expected [E201] at application root for unpermitted write_file, got: {:?}",
            errors
        );
    }

    #[test]
    fn test_m4_application_root_permission_boundary_passes() {
        let db = Database::default();

        let code = r#"
to save_config with text as Text -> returns Void:
    write_file(text)
    return

to start application with permission to read files, write files:
    save_config("config")
    return
"#;
        let file = SourceFile::new(&db, "test_m4_root_valid.sjm".to_string(), code.to_string());
        let table = lower_hir_query(&db, file);
        let errors = check_types(&table);
        assert!(
            errors.is_empty(),
            "Application root with granted permissions should pass, got: {:?}",
            errors
        );
    }

    #[test]
    fn test_m4_sandboxed_filesystem_bounds_traversal_prevention_e202() {
        let root = std::path::Path::new("C:\\app\\sandbox");

        // 1. Path escaping sandbox root via parent traversal ..
        let escape_attempt = verify_sandbox_path(root, "../secret.key");
        assert!(matches!(
            escape_attempt,
            Err(TypeError::DirectoryTraversalSecurityViolation { .. })
        ));

        // 2. Deep traversal attempt
        let deep_escape = verify_sandbox_path(root, "data/../../etc/shadow");
        assert!(matches!(
            deep_escape,
            Err(TypeError::DirectoryTraversalSecurityViolation { .. })
        ));

        // 3. Valid in-sandbox relative path
        let valid_path =
            verify_sandbox_path(root, "logs/app.log").expect("Valid path should succeed");
        assert_eq!(valid_path, root.join("logs/app.log"));
    }

    #[test]
    fn test_m4_three_level_private_function_propagation() {
        let db = Database::default();

        let code = r#"
to step3 with msg as Text -> returns Void:
    write_file(msg)
    return

to step2 with msg as Text -> returns Void:
    step3(msg)
    return

to step1 with msg as Text -> returns Void:
    step2(msg)
    return

to public entry_api with text as Text requires io.fs.write -> returns Void:
    step1(text)
    return
"#;
        let file = SourceFile::new(&db, "test_m4_three_level.sjm".to_string(), code.to_string());
        let table = lower_hir_query(&db, file);
        let errors = check_types(&table);
        assert!(
            errors.is_empty(),
            "Three-level propagation should succeed, got: {:?}",
            errors
        );
    }

    #[test]
    fn test_m4_mutual_recursion_capability_propagation() {
        let db = Database::default();

        let code = r#"
to ping with n as Int -> returns Void:
    if n > 0:
        pong(n - 1)
    return

to pong with n as Int -> returns Void:
    write_file("tick")
    if n > 0:
        ping(n - 1)
    return

to public trigger_cycle with count as Int requires io.fs.write -> returns Void:
    ping(count)
    return
"#;
        let file = SourceFile::new(
            &db,
            "test_m4_mutual_recursion.sjm".to_string(),
            code.to_string(),
        );
        let table = lower_hir_query(&db, file);
        let errors = check_types(&table);
        assert!(
            errors.is_empty(),
            "Mutual recursion with capabilities declared should pass, got: {:?}",
            errors
        );

        // Negative: public trigger lacks io.fs.write
        let bad_code = r#"
to ping with n as Int -> returns Void:
    if n > 0:
        pong(n - 1)
    return

to pong with n as Int -> returns Void:
    write_file("tick")
    if n > 0:
        ping(n - 1)
    return

to public trigger_bad with count as Int requires io.stdout -> returns Void:
    ping(count)
    return
"#;
        let bad_file = SourceFile::new(
            &db,
            "test_m4_mutual_bad.sjm".to_string(),
            bad_code.to_string(),
        );
        let bad_table = lower_hir_query(&db, bad_file);
        let bad_errors = check_types(&bad_table);
        let has_e201 = bad_errors.iter().any(|e| matches!(e, TypeError::UndeclaredCapabilityCaller { capability, callee, .. } if capability == "io.fs.write" && callee.as_deref() == Some("ping")));
        assert!(
            has_e201,
            "Expected [E201] for mutual recursion lacking io.fs.write, got: {:?}",
            bad_errors
        );
    }

    #[test]
    fn test_m4_unknown_external_function_rejected_e201() {
        let db = Database::default();

        let code = r#"
to public run_external -> returns Void:
    unresolved_foreign_call()
    return
"#;
        let file = SourceFile::new(
            &db,
            "test_m4_unknown_external.sjm".to_string(),
            code.to_string(),
        );
        let table = lower_hir_query(&db, file);
        let errors = check_types(&table);
        let has_e201 = errors.iter().any(|e| matches!(e, TypeError::UndeclaredCapabilityCaller { callee, .. } if callee.as_deref() == Some("unresolved_foreign_call")));
        assert!(
            has_e201,
            "Unknown external calls must be rejected as unverified capabilities [E201], got: {:?}",
            errors
        );
    }

    #[test]
    fn test_m4_symlink_pointing_outside_sandbox_rejected_e202() {
        // Create a temporary sandbox directory and an escaped target
        let temp_dir = std::env::temp_dir().join(format!(
            "sjm_sandbox_{}",
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        let outside_dir = std::env::temp_dir().join(format!(
            "sjm_outside_{}",
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        let _ = std::fs::create_dir_all(&temp_dir);
        let _ = std::fs::create_dir_all(&outside_dir);

        let outside_file = outside_dir.join("secret.data");
        let _ = std::fs::write(&outside_file, "secret payload");

        let symlink_in_sandbox = temp_dir.join("link_to_outside");
        #[cfg(windows)]
        let link_res = std::os::windows::fs::symlink_file(&outside_file, &symlink_in_sandbox);
        #[cfg(unix)]
        let link_res = std::os::unix::fs::symlink(&outside_file, &symlink_in_sandbox);

        if link_res.is_ok() {
            let res = verify_sandbox_path(&temp_dir, "link_to_outside");
            assert!(
                matches!(
                    res,
                    Err(TypeError::DirectoryTraversalSecurityViolation { .. })
                ),
                "Symlink escaping sandbox must be rejected with [E202]"
            );
        }

        let _ = std::fs::remove_dir_all(&temp_dir);
        let _ = std::fs::remove_dir_all(&outside_dir);
    }

    #[test]
    fn test_m4_read_permission_attempting_write_segregation_e201() {
        let root = std::path::Path::new("C:\\app\\sandbox");
        let mut caps = std::collections::HashSet::new();
        caps.insert("io.fs.read".to_string());

        // Attempting write with only read capability must fail
        let res = verify_sandbox_operation(root, "data.txt", true, &caps);
        assert!(
            matches!(res, Err(TypeError::UndeclaredCapabilityCaller { capability, .. }) if capability == "io.fs.write")
        );
    }

    #[test]
    fn test_m4_write_permission_attempting_read_segregation_e201() {
        let root = std::path::Path::new("C:\\app\\sandbox");
        let mut caps = std::collections::HashSet::new();
        caps.insert("io.fs.write".to_string());

        // Attempting read with only write capability must fail
        let res = verify_sandbox_operation(root, "data.txt", false, &caps);
        assert!(
            matches!(res, Err(TypeError::UndeclaredCapabilityCaller { capability, .. }) if capability == "io.fs.read")
        );
    }

    #[test]
    fn test_m4_nonexistent_destination_parent_symlink_escape_rejected_e202() {
        let temp_dir = std::env::temp_dir().join(format!(
            "sjm_sbx_{}",
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        let outside_dir = std::env::temp_dir().join(format!(
            "sjm_out_{}",
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        let _ = std::fs::create_dir_all(&temp_dir);
        let _ = std::fs::create_dir_all(&outside_dir);

        let symlink_in_sandbox = temp_dir.join("link_dir");
        #[cfg(windows)]
        let link_res = std::os::windows::fs::symlink_dir(&outside_dir, &symlink_in_sandbox);
        #[cfg(unix)]
        let link_res = std::os::unix::fs::symlink(&outside_dir, &symlink_in_sandbox);

        if link_res.is_ok() {
            // Destination file does not exist yet (as when writing a new file into a symlinked dir)
            let res = verify_sandbox_path(&temp_dir, "link_dir/new_file.txt");
            assert!(
                matches!(res, Err(TypeError::DirectoryTraversalSecurityViolation { .. })),
                "Destination in escaped parent symlink must be rejected with [E202] even if the target file does not yet exist"
            );
        }

        let _ = std::fs::remove_dir_all(&temp_dir);
        let _ = std::fs::remove_dir_all(&outside_dir);
    }
}
