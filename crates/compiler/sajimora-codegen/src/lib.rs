pub mod aot;
pub mod arena;
pub mod collections_runtime;
pub mod fs_runtime;
pub mod jit;
pub mod native_object;
pub mod net_runtime;
pub mod pg_wire;
pub mod standalone;
pub mod string_runtime;

pub use aot::StandaloneAotEmitter;
pub use arena::{sjm_arena_alloc, RequestArena};
pub use collections_runtime::{
    sjm_list_append, sjm_list_clear_all, sjm_list_create, sjm_list_destroy, sjm_list_pop_val,
    sjm_list_set_val, sjm_map_create, sjm_map_destroy, sjm_map_drop_entry, sjm_map_fetch,
    sjm_map_has_key, sjm_map_put, sjm_map_total, SjmMap, SjmMapEntry,
};
pub use fs_runtime::{
    sjm_file_close, sjm_file_open_read, sjm_file_open_write, sjm_file_read, sjm_file_size,
    sjm_file_write, sjm_path_is_safe,
};
pub use net_runtime::{
    sjm_net_tcp_accept, sjm_net_tcp_close, sjm_net_tcp_connect, sjm_net_tcp_listen,
    sjm_net_tcp_recv, sjm_net_tcp_send,
};
pub use pg_wire::{
    build_pg_query, build_pg_startup_message, build_pg_terminate, parse_pg_message,
    PgServerMessage, PG_PROTOCOL_VERSION_3,
};
pub use jit::{CompiledRouteFn, CraneliftCompiler, RouteResponse};
pub use native_object::{find_linker, NativeObjectCompiler};
pub use string_runtime::{
    sjm_bytes_free, sjm_bytes_from_string, sjm_bytes_get, sjm_bytes_len, sjm_bytes_new,
    sjm_bytes_push, sjm_bytes_to_string, sjm_string_concat, sjm_string_eq, sjm_string_find,
    sjm_string_free, sjm_string_from_int, sjm_string_from_utf8, sjm_string_get_byte,
    sjm_string_len, sjm_string_new, sjm_string_parse_int, sjm_string_slice, SjmBytes, SjmString,
};
pub use standalone::{
    has_panic_occurred, is_panic_abort, reset_panic_occurred, set_panic_abort, sjm_list_get,
    sjm_list_len, sjm_list_new, sjm_list_push, sjm_runtime_bounds_panic, SjmList,
    StandaloneCompiler,
};

#[cfg(test)]
mod tests {
    use super::*;
    use sajimora_hir::{
        BinaryOp, BlockDef, ExprDef, FunctionDef, HirType, PrimitiveType, StartDeclDef, StmtDef,
        SymbolTable,
    };

    #[test]
    fn test_request_arena_alloc_and_reset() {
        let mut arena = RequestArena::new(1024);
        assert_eq!(arena.used_bytes(), 0);

        let ptr1 = arena.allocate(64, 8);
        assert!(!ptr1.is_null());
        assert!(arena.used_bytes() >= 64);

        let ptr2 = arena.allocate(128, 8);
        assert!(!ptr2.is_null());
        assert!(arena.used_bytes() >= 192);

        // 1 CPU cycle reset
        arena.reset();
        assert_eq!(arena.used_bytes(), 0);
    }

    #[test]
    fn test_cranelift_native_route_compilation_and_execution() {
        let mut compiler = CraneliftCompiler::new().expect("Failed to initialize Cranelift JIT");
        let route_fn = compiler
            .compile_get_user_route("get_user")
            .expect("Failed to compile native get_user route");

        let mut arena = RequestArena::new(4096);

        // 1. Invoke native x86_64 machine code with valid ID (42):
        let status_ok = unsafe { route_fn(&mut arena, 42) };
        assert_eq!(status_ok, 200, "Native function should return HTTP 200 OK");
        assert!(
            arena.used_bytes() >= 32,
            "Native function should have allocated 32 bytes in RequestArena"
        );

        // 2. Invoke native x86_64 machine code with missing ID (0):
        arena.reset();
        let status_not_found = unsafe { route_fn(&mut arena, 0) };
        assert_eq!(
            status_not_found, 404,
            "Native function should return HTTP 404 Not Found"
        );
        assert_eq!(
            arena.used_bytes(),
            0,
            "404 route should not allocate on RequestArena"
        );
    }

    #[test]
    fn test_m5_standalone_codegen_arithmetic_and_function_calls() {
        let mut compiler = StandaloneCompiler::new().expect("Failed to create StandaloneCompiler");

        // to add_two with a as Int, b as Int -> returns Int: return a + b
        let add_func = FunctionDef {
            name: "add_two".to_string(),
            is_public: false,
            params: vec![
                ("a".to_string(), HirType::Primitive(PrimitiveType::Int)),
                ("b".to_string(), HirType::Primitive(PrimitiveType::Int)),
            ],
            return_type: HirType::Primitive(PrimitiveType::Int),
            required_capabilities: Vec::new(),
            body: Some(BlockDef {
                stmts: vec![StmtDef::Return {
                    expr: Some(ExprDef::Binary {
                        op: BinaryOp::Add,
                        left: Box::new(ExprDef::Var("a".to_string())),
                        right: Box::new(ExprDef::Var("b".to_string())),
                    }),
                }],
            }),
        };

        // to start application -> returns Int: return add_two(40, 2)
        let startup = StartDeclDef {
            is_service: false,
            permissions: Vec::new(),
            return_type: HirType::Primitive(PrimitiveType::Int),
            body: Some(BlockDef {
                stmts: vec![StmtDef::Return {
                    expr: Some(ExprDef::Call {
                        func: "add_two".to_string(),
                        args: vec![ExprDef::LiteralInt(40), ExprDef::LiteralInt(2)],
                    }),
                }],
            }),
        };

        let mut table = SymbolTable::default();
        table.functions.insert("add_two".to_string(), add_func);
        table.has_startup = true;
        table.startup = Some(startup);

        compiler
            .compile_symbol_table(&table)
            .expect("Compilation failed");

        let res = compiler.execute_startup().expect("Execution failed");
        assert_eq!(
            res, 42,
            "Standalone native execution must compute 40 + 2 = 42"
        );
    }

    #[test]
    fn test_m5_standalone_codegen_for_range_loop_accumulation() {
        let mut compiler = StandaloneCompiler::new().expect("Failed to create StandaloneCompiler");

        // to sum_range -> returns Int:
        //     let mut sum = 0
        //     for i from 1 to 11:
        //         sum = sum + i
        //     return sum
        let startup = StartDeclDef {
            is_service: false,
            permissions: Vec::new(),
            return_type: HirType::Primitive(PrimitiveType::Int),
            body: Some(BlockDef {
                stmts: vec![
                    StmtDef::Let {
                        name: "sum".to_string(),
                        is_mutable: true,
                        ty: Some(HirType::Primitive(PrimitiveType::Int)),
                        init: ExprDef::LiteralInt(0),
                    },
                    StmtDef::ForRange {
                        index: "i".to_string(),
                        start: ExprDef::LiteralInt(1),
                        end: ExprDef::LiteralInt(11),
                        body: BlockDef {
                            stmts: vec![StmtDef::Assign {
                                target: "sum".to_string(),
                                expr: ExprDef::Binary {
                                    op: BinaryOp::Add,
                                    left: Box::new(ExprDef::Var("sum".to_string())),
                                    right: Box::new(ExprDef::Var("i".to_string())),
                                },
                            }],
                        },
                    },
                    StmtDef::Return {
                        expr: Some(ExprDef::Var("sum".to_string())),
                    },
                ],
            }),
        };

        let mut table = SymbolTable::default();
        table.has_startup = true;
        table.startup = Some(startup);

        compiler
            .compile_symbol_table(&table)
            .expect("Compilation failed");

        let res = compiler.execute_startup().expect("Execution failed");
        // Sum 1..=10 is 55
        assert_eq!(res, 55, "Loop from 1 to 11 must accumulate sum = 55");
    }

    #[test]
    fn test_m5_standalone_list_collection_and_in_bounds_access() {
        let mut compiler = StandaloneCompiler::new().expect("Failed to create StandaloneCompiler");

        // to start application:
        //     let items = [10, 20, 30]
        //     return items[1]
        let startup = StartDeclDef {
            is_service: false,
            permissions: Vec::new(),
            return_type: HirType::Primitive(PrimitiveType::Int),
            body: Some(BlockDef {
                stmts: vec![
                    StmtDef::Let {
                        name: "items".to_string(),
                        is_mutable: false,
                        ty: Some(HirType::List(Box::new(HirType::Primitive(
                            PrimitiveType::Int,
                        )))),
                        init: ExprDef::ListLit {
                            element_type: Some(HirType::Primitive(PrimitiveType::Int)),
                            elements: vec![
                                ExprDef::LiteralInt(10),
                                ExprDef::LiteralInt(20),
                                ExprDef::LiteralInt(30),
                            ],
                        },
                    },
                    StmtDef::Return {
                        expr: Some(ExprDef::Index {
                            target: Box::new(ExprDef::Var("items".to_string())),
                            index: Box::new(ExprDef::LiteralInt(1)),
                        }),
                    },
                ],
            }),
        };

        let mut table = SymbolTable::default();
        table.has_startup = true;
        table.startup = Some(startup);

        compiler
            .compile_symbol_table(&table)
            .expect("Compilation failed");

        let res = compiler.execute_startup().expect("Execution failed");
        assert_eq!(res, 20, "items[1] must return 20");
    }

    #[test]
    fn test_m5_runtime_list_out_of_bounds_fail_closed_panic_e303() {
        let mut compiler = StandaloneCompiler::new().expect("Failed to create StandaloneCompiler");

        // to start application:
        //     let items = [100, 200]
        //     return items[5]  # Out of bounds!
        let startup = StartDeclDef {
            is_service: false,
            permissions: Vec::new(),
            return_type: HirType::Primitive(PrimitiveType::Int),
            body: Some(BlockDef {
                stmts: vec![
                    StmtDef::Let {
                        name: "items".to_string(),
                        is_mutable: false,
                        ty: Some(HirType::List(Box::new(HirType::Primitive(
                            PrimitiveType::Int,
                        )))),
                        init: ExprDef::ListLit {
                            element_type: Some(HirType::Primitive(PrimitiveType::Int)),
                            elements: vec![ExprDef::LiteralInt(100), ExprDef::LiteralInt(200)],
                        },
                    },
                    StmtDef::Return {
                        expr: Some(ExprDef::Index {
                            target: Box::new(ExprDef::Var("items".to_string())),
                            index: Box::new(ExprDef::LiteralInt(5)),
                        }),
                    },
                ],
            }),
        };

        let mut table = SymbolTable::default();
        table.has_startup = true;
        table.startup = Some(startup);

        compiler
            .compile_symbol_table(&table)
            .expect("Compilation failed");

        reset_panic_occurred();
        set_panic_abort(false);
        let _ = compiler.execute_startup();

        assert!(
            has_panic_occurred(),
            "Out of bounds list access must trigger a fail-closed safety panic [E303]"
        );
    }

    #[test]
    fn test_m5_standalone_aot_emitter_produces_compilable_native_executable() {
        use std::process::Command;

        let add_func = FunctionDef {
            name: "add_two".to_string(),
            is_public: false,
            params: vec![
                ("a".to_string(), HirType::Primitive(PrimitiveType::Int)),
                ("b".to_string(), HirType::Primitive(PrimitiveType::Int)),
            ],
            return_type: HirType::Primitive(PrimitiveType::Int),
            required_capabilities: Vec::new(),
            body: Some(BlockDef {
                stmts: vec![StmtDef::Return {
                    expr: Some(ExprDef::Binary {
                        op: BinaryOp::Add,
                        left: Box::new(ExprDef::Var("a".to_string())),
                        right: Box::new(ExprDef::Var("b".to_string())),
                    }),
                }],
            }),
        };

        let startup = StartDeclDef {
            is_service: false,
            permissions: Vec::new(),
            return_type: HirType::Primitive(PrimitiveType::Int),
            body: Some(BlockDef {
                stmts: vec![StmtDef::Return {
                    expr: Some(ExprDef::Call {
                        func: "add_two".to_string(),
                        args: vec![ExprDef::LiteralInt(40), ExprDef::LiteralInt(2)],
                    }),
                }],
            }),
        };

        let mut table = SymbolTable::default();
        table.functions.insert("add_two".to_string(), add_func);
        table.has_startup = true;
        table.startup = Some(startup);

        let code = StandaloneAotEmitter::emit_source(&table, "test_aot_demo");
        assert!(code.contains("pub fn add_two"));
        assert!(code.contains("fn sjm_startup() -> i64"));

        let temp_dir = std::env::temp_dir().join(format!(
            "sjm_aot_test_{}",
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        std::fs::create_dir_all(&temp_dir).unwrap();
        let src_path = temp_dir.join("main.rs");
        let exe_path = temp_dir.join("test_aot.exe");

        std::fs::write(&src_path, code).unwrap();

        // Compile with rustc -O
        let status = Command::new("rustc")
            .arg(&src_path)
            .arg("-O")
            .arg("-o")
            .arg(&exe_path)
            .status()
            .expect("rustc execution failed");

        assert!(
            status.success(),
            "AOT generated source must compile cleanly with rustc -O"
        );

        // Execute the generated independent native binary
        let run_status = Command::new(&exe_path)
            .status()
            .expect("Failed to execute generated binary");

        // Status code must be 42 (returned from startup)
        assert_eq!(
            run_status.code(),
            Some(42),
            "Generated native executable must run independently and exit with 42"
        );

        // Cleanup
        let _ = std::fs::remove_dir_all(&temp_dir);
    }

    #[test]
    fn test_m5_compiled_program_invalid_list_index_fails_closed_exit_134() {
        use std::process::Command;

        // to get element with idx as Int -> returns Int:
        //     let items = [10, 20, 30]
        //     return items[idx]
        let get_func = FunctionDef {
            name: "get_element".to_string(),
            is_public: false,
            params: vec![("idx".to_string(), HirType::Primitive(PrimitiveType::Int))],
            return_type: HirType::Primitive(PrimitiveType::Int),
            required_capabilities: Vec::new(),
            body: Some(BlockDef {
                stmts: vec![
                    StmtDef::Let {
                        name: "items".to_string(),
                        is_mutable: false,
                        ty: Some(HirType::List(Box::new(HirType::Primitive(
                            PrimitiveType::Int,
                        )))),
                        init: ExprDef::ListLit {
                            element_type: Some(HirType::Primitive(PrimitiveType::Int)),
                            elements: vec![
                                ExprDef::LiteralInt(10),
                                ExprDef::LiteralInt(20),
                                ExprDef::LiteralInt(30),
                            ],
                        },
                    },
                    StmtDef::Return {
                        expr: Some(ExprDef::Index {
                            target: Box::new(ExprDef::Var("items".to_string())),
                            index: Box::new(ExprDef::Var("idx".to_string())),
                        }),
                    },
                ],
            }),
        };

        // to start application -> returns Int:
        //     return get_element(99)
        let startup = StartDeclDef {
            is_service: false,
            permissions: Vec::new(),
            return_type: HirType::Primitive(PrimitiveType::Int),
            body: Some(BlockDef {
                stmts: vec![StmtDef::Return {
                    expr: Some(ExprDef::Call {
                        func: "get_element".to_string(),
                        args: vec![ExprDef::LiteralInt(99)],
                    }),
                }],
            }),
        };

        let mut table = SymbolTable::default();
        table.functions.insert("get_element".to_string(), get_func);
        table.has_startup = true;
        table.startup = Some(startup);

        let code = StandaloneAotEmitter::emit_source(&table, "test_bounds_abort");
        let temp_dir = std::env::temp_dir().join(format!(
            "sjm_bounds_test_{}",
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        std::fs::create_dir_all(&temp_dir).unwrap();
        let src_path = temp_dir.join("main.rs");
        let exe_path = temp_dir.join("test_bounds.exe");

        std::fs::write(&src_path, code).unwrap();

        let rustc_status = Command::new("rustc")
            .arg(&src_path)
            .arg("-O")
            .arg("-o")
            .arg(&exe_path)
            .status()
            .expect("rustc failed");
        assert!(rustc_status.success());

        // Execute the compiled program: it must crash with exit code 134 and print E303
        let output = Command::new(&exe_path).output().expect("Execution failed");

        assert_eq!(
            output.status.code(),
            Some(134),
            "Compiled program attempting out-of-bounds list index must abort with exit code 134"
        );

        let stderr = String::from_utf8_lossy(&output.stderr);
        assert!(
            stderr
                .contains("FATAL RUNTIME PANIC [E303]: List index 99 out of bounds for length 3."),
            "Stderr must contain diagnostic [E303] message, got: {}",
            stderr
        );

        let _ = std::fs::remove_dir_all(&temp_dir);
    }

    #[test]
    fn test_m5_verify_arithmetic_computation_jit_and_aot() {
        use std::process::Command;

        // to compute_math -> returns Int:
        //     let a = 10
        //     let b = 20
        //     let c = 3
        //     let d = 100
        //     let e = 4
        //     return ((a + b) * c) - (d / e)   // ((30) * 3) - 25 = 90 - 25 = 65
        let startup = StartDeclDef {
            is_service: false,
            permissions: Vec::new(),
            return_type: HirType::Primitive(PrimitiveType::Int),
            body: Some(BlockDef {
                stmts: vec![
                    StmtDef::Let {
                        name: "a".to_string(),
                        is_mutable: false,
                        ty: Some(HirType::Primitive(PrimitiveType::Int)),
                        init: ExprDef::LiteralInt(10),
                    },
                    StmtDef::Let {
                        name: "b".to_string(),
                        is_mutable: false,
                        ty: Some(HirType::Primitive(PrimitiveType::Int)),
                        init: ExprDef::LiteralInt(20),
                    },
                    StmtDef::Let {
                        name: "c".to_string(),
                        is_mutable: false,
                        ty: Some(HirType::Primitive(PrimitiveType::Int)),
                        init: ExprDef::LiteralInt(3),
                    },
                    StmtDef::Let {
                        name: "d".to_string(),
                        is_mutable: false,
                        ty: Some(HirType::Primitive(PrimitiveType::Int)),
                        init: ExprDef::LiteralInt(100),
                    },
                    StmtDef::Let {
                        name: "e".to_string(),
                        is_mutable: false,
                        ty: Some(HirType::Primitive(PrimitiveType::Int)),
                        init: ExprDef::LiteralInt(4),
                    },
                    StmtDef::Return {
                        expr: Some(ExprDef::Binary {
                            op: BinaryOp::Sub,
                            left: Box::new(ExprDef::Binary {
                                op: BinaryOp::Mul,
                                left: Box::new(ExprDef::Binary {
                                    op: BinaryOp::Add,
                                    left: Box::new(ExprDef::Var("a".to_string())),
                                    right: Box::new(ExprDef::Var("b".to_string())),
                                }),
                                right: Box::new(ExprDef::Var("c".to_string())),
                            }),
                            right: Box::new(ExprDef::Binary {
                                op: BinaryOp::Div,
                                left: Box::new(ExprDef::Var("d".to_string())),
                                right: Box::new(ExprDef::Var("e".to_string())),
                            }),
                        }),
                    },
                ],
            }),
        };

        let mut table = SymbolTable::default();
        table.has_startup = true;
        table.startup = Some(startup);

        // 1. Verify Cranelift Standalone JIT execution
        let mut compiler = StandaloneCompiler::new().expect("Failed to initialize JIT");
        compiler
            .compile_symbol_table(&table)
            .expect("JIT compilation failed");
        let jit_result = compiler.execute_startup().expect("JIT execution failed");
        assert_eq!(
            jit_result, 65,
            "Cranelift JIT arithmetic result must equal 65"
        );

        // 2. Verify AOT Native Compilation and Independent Execution
        let code = StandaloneAotEmitter::emit_source(&table, "test_arithmetic_aot");
        let temp_dir = std::env::temp_dir().join(format!(
            "sjm_arith_{}",
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        std::fs::create_dir_all(&temp_dir).unwrap();
        let src_path = temp_dir.join("main.rs");
        let exe_path = temp_dir.join("test_arith.exe");
        std::fs::write(&src_path, code).unwrap();

        let rustc_status = Command::new("rustc")
            .arg(&src_path)
            .arg("-O")
            .arg("-o")
            .arg(&exe_path)
            .status()
            .expect("rustc failed");
        assert!(rustc_status.success());

        let run_status = Command::new(&exe_path).status().expect("Execution failed");
        assert_eq!(
            run_status.code(),
            Some(65),
            "AOT native binary arithmetic result must exit with code 65"
        );
        let _ = std::fs::remove_dir_all(&temp_dir);
    }

    #[test]
    fn test_m5_verify_branches_nested_if_otherwise_jit_and_aot() {
        use std::process::Command;

        // to classify(score as Int) -> returns Int:
        //     if score > 50:
        //         return 1
        //     otherwise:
        //         if score > 20:
        //             return 2
        //         otherwise:
        //             return 3
        let classify_fn = FunctionDef {
            name: "classify".to_string(),
            is_public: false,
            params: vec![("score".to_string(), HirType::Primitive(PrimitiveType::Int))],
            return_type: HirType::Primitive(PrimitiveType::Int),
            required_capabilities: Vec::new(),
            body: Some(BlockDef {
                stmts: vec![StmtDef::If {
                    condition: ExprDef::Binary {
                        op: BinaryOp::Gt,
                        left: Box::new(ExprDef::Var("score".to_string())),
                        right: Box::new(ExprDef::LiteralInt(50)),
                    },
                    then_block: BlockDef {
                        stmts: vec![StmtDef::Return {
                            expr: Some(ExprDef::LiteralInt(1)),
                        }],
                    },
                    otherwise_block: Some(BlockDef {
                        stmts: vec![StmtDef::If {
                            condition: ExprDef::Binary {
                                op: BinaryOp::Gt,
                                left: Box::new(ExprDef::Var("score".to_string())),
                                right: Box::new(ExprDef::LiteralInt(20)),
                            },
                            then_block: BlockDef {
                                stmts: vec![StmtDef::Return {
                                    expr: Some(ExprDef::LiteralInt(2)),
                                }],
                            },
                            otherwise_block: Some(BlockDef {
                                stmts: vec![StmtDef::Return {
                                    expr: Some(ExprDef::LiteralInt(3)),
                                }],
                            }),
                        }],
                    }),
                }],
            }),
        };

        // score 35 -> branch should take score > 20 -> return 2
        let startup = StartDeclDef {
            is_service: false,
            permissions: Vec::new(),
            return_type: HirType::Primitive(PrimitiveType::Int),
            body: Some(BlockDef {
                stmts: vec![StmtDef::Return {
                    expr: Some(ExprDef::Call {
                        func: "classify".to_string(),
                        args: vec![ExprDef::LiteralInt(35)],
                    }),
                }],
            }),
        };

        let mut table = SymbolTable::default();
        table.functions.insert("classify".to_string(), classify_fn);
        table.has_startup = true;
        table.startup = Some(startup);

        // 1. Verify Cranelift Standalone JIT
        let mut compiler = StandaloneCompiler::new().expect("Failed to initialize JIT");
        compiler
            .compile_symbol_table(&table)
            .expect("JIT compilation failed");
        let jit_result = compiler.execute_startup().expect("JIT execution failed");
        assert_eq!(
            jit_result, 2,
            "Cranelift JIT branch result must equal 2 for score 35"
        );

        // 2. Verify AOT Native Compilation
        let code = StandaloneAotEmitter::emit_source(&table, "test_branches_aot");
        let temp_dir = std::env::temp_dir().join(format!(
            "sjm_branch_{}",
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        std::fs::create_dir_all(&temp_dir).unwrap();
        let src_path = temp_dir.join("main.rs");
        let exe_path = temp_dir.join("test_branch.exe");
        std::fs::write(&src_path, code).unwrap();

        let rustc_status = Command::new("rustc")
            .arg(&src_path)
            .arg("-O")
            .arg("-o")
            .arg(&exe_path)
            .status()
            .expect("rustc failed");
        assert!(rustc_status.success());

        let run_status = Command::new(&exe_path).status().expect("Execution failed");
        assert_eq!(
            run_status.code(),
            Some(2),
            "AOT native binary branch result must exit with code 2"
        );
        let _ = std::fs::remove_dir_all(&temp_dir);
    }

    #[test]
    fn test_m5_verify_loops_range_and_collection_with_break_and_continue() {
        use std::process::Command;

        // to start application -> returns Int:
        //     let mut sum = 0
        //     for i from 1 to 10:
        //         if i == 5: continue
        //         if i == 8: break
        //         sum = sum + i
        //     // Range sum: 1 + 2 + 3 + 4 + 6 + 7 = 23
        //     let items = [10, 20, 30]
        //     for x in items:
        //         sum = sum + x
        //     // Collection sum: 23 + 10 + 20 + 30 = 83
        //     return sum
        let startup = StartDeclDef {
            is_service: false,
            permissions: Vec::new(),
            return_type: HirType::Primitive(PrimitiveType::Int),
            body: Some(BlockDef {
                stmts: vec![
                    StmtDef::Let {
                        name: "sum".to_string(),
                        is_mutable: true,
                        ty: Some(HirType::Primitive(PrimitiveType::Int)),
                        init: ExprDef::LiteralInt(0),
                    },
                    StmtDef::ForRange {
                        index: "i".to_string(),
                        start: ExprDef::LiteralInt(1),
                        end: ExprDef::LiteralInt(10),
                        body: BlockDef {
                            stmts: vec![
                                StmtDef::If {
                                    condition: ExprDef::Binary {
                                        op: BinaryOp::Eq,
                                        left: Box::new(ExprDef::Var("i".to_string())),
                                        right: Box::new(ExprDef::LiteralInt(5)),
                                    },
                                    then_block: BlockDef {
                                        stmts: vec![StmtDef::Continue],
                                    },
                                    otherwise_block: None,
                                },
                                StmtDef::If {
                                    condition: ExprDef::Binary {
                                        op: BinaryOp::Eq,
                                        left: Box::new(ExprDef::Var("i".to_string())),
                                        right: Box::new(ExprDef::LiteralInt(8)),
                                    },
                                    then_block: BlockDef {
                                        stmts: vec![StmtDef::Break],
                                    },
                                    otherwise_block: None,
                                },
                                StmtDef::Assign {
                                    target: "sum".to_string(),
                                    expr: ExprDef::Binary {
                                        op: BinaryOp::Add,
                                        left: Box::new(ExprDef::Var("sum".to_string())),
                                        right: Box::new(ExprDef::Var("i".to_string())),
                                    },
                                },
                            ],
                        },
                    },
                    StmtDef::Let {
                        name: "items".to_string(),
                        is_mutable: false,
                        ty: Some(HirType::List(Box::new(HirType::Primitive(
                            PrimitiveType::Int,
                        )))),
                        init: ExprDef::ListLit {
                            element_type: Some(HirType::Primitive(PrimitiveType::Int)),
                            elements: vec![
                                ExprDef::LiteralInt(10),
                                ExprDef::LiteralInt(20),
                                ExprDef::LiteralInt(30),
                            ],
                        },
                    },
                    StmtDef::ForIn {
                        item: "x".to_string(),
                        collection: ExprDef::Var("items".to_string()),
                        body: BlockDef {
                            stmts: vec![StmtDef::Assign {
                                target: "sum".to_string(),
                                expr: ExprDef::Binary {
                                    op: BinaryOp::Add,
                                    left: Box::new(ExprDef::Var("sum".to_string())),
                                    right: Box::new(ExprDef::Var("x".to_string())),
                                },
                            }],
                        },
                    },
                    StmtDef::Return {
                        expr: Some(ExprDef::Var("sum".to_string())),
                    },
                ],
            }),
        };

        let mut table = SymbolTable::default();
        table.has_startup = true;
        table.startup = Some(startup);

        // 1. Verify Cranelift Standalone JIT
        let mut compiler = StandaloneCompiler::new().expect("Failed to initialize JIT");
        compiler
            .compile_symbol_table(&table)
            .expect("JIT compilation failed");
        let jit_result = compiler.execute_startup().expect("JIT execution failed");
        assert_eq!(jit_result, 83, "Cranelift JIT loop result must equal 83");

        // 2. Verify AOT Native Compilation
        let code = StandaloneAotEmitter::emit_source(&table, "test_loops_aot");
        let temp_dir = std::env::temp_dir().join(format!(
            "sjm_loop_{}",
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        std::fs::create_dir_all(&temp_dir).unwrap();
        let src_path = temp_dir.join("main.rs");
        let exe_path = temp_dir.join("test_loop.exe");
        std::fs::write(&src_path, code).unwrap();

        let rustc_status = Command::new("rustc")
            .arg(&src_path)
            .arg("-O")
            .arg("-o")
            .arg(&exe_path)
            .status()
            .expect("rustc failed");
        assert!(rustc_status.success());

        let run_status = Command::new(&exe_path).status().expect("Execution failed");
        assert_eq!(
            run_status.code(),
            Some(83),
            "AOT native binary loop result must exit with code 83"
        );
        let _ = std::fs::remove_dir_all(&temp_dir);
    }

    #[test]
    fn test_m5_verify_records_field_access_and_arithmetic_jit_and_aot() {
        use sajimora_hir::{FieldDef, RecordDef};
        use std::process::Command;

        // define record Point:
        //     x as Int
        //     y as Int
        let point_rec = RecordDef {
            name: "Point".to_string(),
            fields: vec![
                FieldDef {
                    name: "x".to_string(),
                    ty: HirType::Primitive(PrimitiveType::Int),
                    default_val: None,
                    alias: None,
                },
                FieldDef {
                    name: "y".to_string(),
                    ty: HirType::Primitive(PrimitiveType::Int),
                    default_val: None,
                    alias: None,
                },
            ],
        };

        // define record Stats:
        //     total as Int
        //     diff as Int
        let stats_rec = RecordDef {
            name: "Stats".to_string(),
            fields: vec![
                FieldDef {
                    name: "total".to_string(),
                    ty: HirType::Primitive(PrimitiveType::Int),
                    default_val: None,
                    alias: None,
                },
                FieldDef {
                    name: "diff".to_string(),
                    ty: HirType::Primitive(PrimitiveType::Int),
                    default_val: None,
                    alias: None,
                },
            ],
        };

        // to start application -> returns Int:
        //     let pt = Point { x: 20, y: 5 }
        //     let s = Stats { total: (pt.x * pt.y), diff: (pt.x - pt.y) }
        //     return s.total + s.diff   // (20 * 5) + (20 - 5) = 100 + 15 = 115
        let startup = StartDeclDef {
            is_service: false,
            permissions: Vec::new(),
            return_type: HirType::Primitive(PrimitiveType::Int),
            body: Some(BlockDef {
                stmts: vec![
                    StmtDef::Let {
                        name: "pt".to_string(),
                        is_mutable: false,
                        ty: Some(HirType::Custom("Point".to_string())),
                        init: ExprDef::RecordInit {
                            record_name: "Point".to_string(),
                            fields: vec![
                                ("x".to_string(), ExprDef::LiteralInt(20)),
                                ("y".to_string(), ExprDef::LiteralInt(5)),
                            ],
                        },
                    },
                    StmtDef::Let {
                        name: "s".to_string(),
                        is_mutable: false,
                        ty: Some(HirType::Custom("Stats".to_string())),
                        init: ExprDef::RecordInit {
                            record_name: "Stats".to_string(),
                            fields: vec![
                                (
                                    "total".to_string(),
                                    ExprDef::Binary {
                                        op: BinaryOp::Mul,
                                        left: Box::new(ExprDef::FieldAccess {
                                            target: Box::new(ExprDef::Var("pt".to_string())),
                                            field: "x".to_string(),
                                        }),
                                        right: Box::new(ExprDef::FieldAccess {
                                            target: Box::new(ExprDef::Var("pt".to_string())),
                                            field: "y".to_string(),
                                        }),
                                    },
                                ),
                                (
                                    "diff".to_string(),
                                    ExprDef::Binary {
                                        op: BinaryOp::Sub,
                                        left: Box::new(ExprDef::FieldAccess {
                                            target: Box::new(ExprDef::Var("pt".to_string())),
                                            field: "x".to_string(),
                                        }),
                                        right: Box::new(ExprDef::FieldAccess {
                                            target: Box::new(ExprDef::Var("pt".to_string())),
                                            field: "y".to_string(),
                                        }),
                                    },
                                ),
                            ],
                        },
                    },
                    StmtDef::Return {
                        expr: Some(ExprDef::Binary {
                            op: BinaryOp::Add,
                            left: Box::new(ExprDef::FieldAccess {
                                target: Box::new(ExprDef::Var("s".to_string())),
                                field: "total".to_string(),
                            }),
                            right: Box::new(ExprDef::FieldAccess {
                                target: Box::new(ExprDef::Var("s".to_string())),
                                field: "diff".to_string(),
                            }),
                        }),
                    },
                ],
            }),
        };

        let mut table = SymbolTable::default();
        table.records.insert("Point".to_string(), point_rec);
        table.records.insert("Stats".to_string(), stats_rec);
        table.has_startup = true;
        table.startup = Some(startup);

        // 1. Verify Cranelift Standalone JIT
        let mut compiler = StandaloneCompiler::new().expect("Failed to initialize JIT");
        compiler
            .compile_symbol_table(&table)
            .expect("JIT compilation failed");
        let jit_result = compiler.execute_startup().expect("JIT execution failed");
        assert_eq!(
            jit_result, 115,
            "Cranelift JIT record field access result must equal 115"
        );

        // 2. Verify AOT Native Compilation
        let code = StandaloneAotEmitter::emit_source(&table, "test_records_aot");
        let temp_dir = std::env::temp_dir().join(format!(
            "sjm_rec_{}",
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        std::fs::create_dir_all(&temp_dir).unwrap();
        let src_path = temp_dir.join("main.rs");
        let exe_path = temp_dir.join("test_rec.exe");
        std::fs::write(&src_path, code).unwrap();

        let rustc_status = Command::new("rustc")
            .arg(&src_path)
            .arg("-O")
            .arg("-o")
            .arg(&exe_path)
            .status()
            .expect("rustc failed");
        assert!(rustc_status.success());

        let run_status = Command::new(&exe_path).status().expect("Execution failed");
        assert_eq!(
            run_status.code(),
            Some(115),
            "AOT native binary record field access must exit with code 115"
        );
        let _ = std::fs::remove_dir_all(&temp_dir);
    }
}
