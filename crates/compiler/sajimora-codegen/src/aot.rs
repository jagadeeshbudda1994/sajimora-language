//! Standalone AOT Native Code Emitter (Milestone M5.1)
//!
//! Generates independent, self-contained native code for standalone targets
//! from lowered Sajimora HIR SymbolTable with zero HTTP server bloat,
//! zero RequestArena, and runtime bounds safety panic [E303] exiting with code 134.

use sajimora_hir::{
    BinaryOp, BlockDef, ExprDef, FunctionDef, HirType, PrimitiveType, RecordDef, StartDeclDef,
    StmtDef, SymbolTable,
};

pub struct StandaloneAotEmitter;

impl StandaloneAotEmitter {
    /// Generates self-contained native Rust source code that compiles directly with `rustc -O`
    pub fn emit_source(table: &SymbolTable, app_name: &str) -> String {
        let mut out = String::new();

        out.push_str(
            "// ========================================================================\n",
        );
        out.push_str(&format!(
            "// Generated Standalone Native Source: {}\n",
            app_name
        ));
        out.push_str("// Sajimora Toolchain v1.0 (Milestone M5.1 Verified AOT)\n");
        out.push_str("// Target: Standalone CLI (Zero HTTP, Zero TCP, Zero RequestArena)\n");
        out.push_str(
            "// ========================================================================\n\n",
        );
        out.push_str("#![allow(dead_code, unused_parens, unreachable_code, unused_mut, unused_variables)]\n\n");

        // Runtime bounds checking helper
        out.push_str(
            "#[inline(always)]\n\
             fn sjm_runtime_list_get<T: Clone>(list: &[T], index: i64) -> T {\n\
             \x20   if index < 0 || (index as usize) >= list.len() {\n\
             \x20       eprintln!(\"FATAL RUNTIME PANIC [E303]: List index {} out of bounds for length {}.\", index, list.len());\n\
             \x20       std::process::exit(134);\n\
             \x20   }\n\
             \x20   list[index as usize].clone()\n\
             }\n\n",
        );

        // Emit domain records
        for record in table.records.values() {
            Self::emit_record(&mut out, record);
        }

        // Emit top-level functions
        for func in table.functions.values() {
            Self::emit_function(&mut out, func);
        }

        // Emit application startup entry point
        if let Some(ref startup) = table.startup {
            Self::emit_startup(&mut out, startup);
        } else if table.functions.contains_key("main") {
            out.push_str(
                "fn main() {\n\
                 \x20   let exit_code = main();\n\
                 \x20   std::process::exit(exit_code as i32);\n\
                 }\n",
            );
        } else {
            out.push_str(
                "fn main() {\n\
                 \x20   std::process::exit(0);\n\
                 }\n",
            );
        }

        out
    }

    fn emit_type(ty: &HirType) -> String {
        match ty {
            HirType::Primitive(p) => match p {
                PrimitiveType::Int => "i64".to_string(),
                PrimitiveType::Float => "f64".to_string(),
                PrimitiveType::Boolean => "bool".to_string(),
                PrimitiveType::Text
                | PrimitiveType::Email
                | PrimitiveType::UUID
                | PrimitiveType::Timestamp => "String".to_string(),
                PrimitiveType::Void => "()".to_string(),
            },
            HirType::List(inner) => format!("Vec<{}>", Self::emit_type(inner)),
            HirType::Custom(name) => name.clone(),
            _ => "i64".to_string(),
        }
    }

    fn emit_record(out: &mut String, record: &RecordDef) {
        out.push_str("#[derive(Debug, Clone, PartialEq)]\n");
        out.push_str(&format!("pub struct {} {{\n", record.name));
        for field in &record.fields {
            out.push_str(&format!(
                "    pub {}: {},\n",
                field.name,
                Self::emit_type(&field.ty)
            ));
        }
        out.push_str("}\n\n");
    }

    fn emit_function(out: &mut String, func: &FunctionDef) {
        let safe_name = func.name.replace(' ', "_");
        let params_str: Vec<String> = func
            .params
            .iter()
            .map(|(name, ty)| format!("{}: {}", name, Self::emit_type(ty)))
            .collect();

        let ret_ty = Self::emit_type(&func.return_type);
        let ret_str = if ret_ty == "()" {
            String::new()
        } else {
            format!(" -> {}", ret_ty)
        };

        out.push_str(&format!(
            "pub fn {}({}){} {{\n",
            safe_name,
            params_str.join(", "),
            ret_str
        ));

        if let Some(ref body) = func.body {
            Self::emit_block(out, body, 1);
        }

        out.push_str("}\n\n");
    }

    fn emit_startup(out: &mut String, startup: &StartDeclDef) {
        out.push_str("fn sjm_startup() -> i64 {\n");
        if let Some(ref body) = startup.body {
            Self::emit_block(out, body, 1);
        }
        out.push_str("    0\n");
        out.push_str("}\n\n");

        out.push_str(
            "fn main() {\n\
             \x20   let exit_code = sjm_startup();\n\
             \x20   std::process::exit(exit_code as i32);\n\
             }\n",
        );
    }

    fn emit_block(out: &mut String, block: &BlockDef, indent_level: usize) {
        let indent = "    ".repeat(indent_level);
        for stmt in &block.stmts {
            Self::emit_stmt(out, stmt, &indent);
        }
    }

    fn emit_stmt(out: &mut String, stmt: &StmtDef, indent: &str) {
        match stmt {
            StmtDef::Let {
                name,
                is_mutable,
                ty,
                init,
            } => {
                let mut_str = if *is_mutable { "mut " } else { "" };
                let ty_str = if let Some(t) = ty {
                    format!(": {}", Self::emit_type(t))
                } else {
                    String::new()
                };
                out.push_str(&format!(
                    "{indent}let {mut_str}{name}{ty_str} = {};\n",
                    Self::emit_expr(init)
                ));
            }
            StmtDef::Assign { target, expr } => {
                out.push_str(&format!("{indent}{target} = {};\n", Self::emit_expr(expr)));
            }
            StmtDef::Return { expr } => {
                if let Some(e) = expr {
                    out.push_str(&format!("{indent}return {};\n", Self::emit_expr(e)));
                } else {
                    out.push_str(&format!("{indent}return;\n"));
                }
            }
            StmtDef::If {
                condition,
                then_block,
                otherwise_block,
            } => {
                out.push_str(&format!("{indent}if {} {{\n", Self::emit_expr(condition)));
                let next_indent = format!("{indent}    ");
                for s in &then_block.stmts {
                    Self::emit_stmt(out, s, &next_indent);
                }
                if let Some(other) = otherwise_block {
                    out.push_str(&format!("{indent}}} else {{\n"));
                    for s in &other.stmts {
                        Self::emit_stmt(out, s, &next_indent);
                    }
                }
                out.push_str(&format!("{indent}}}\n"));
            }
            StmtDef::ForRange {
                index,
                start,
                end,
                body,
            } => {
                out.push_str(&format!(
                    "{indent}for {index} in ({}) .. ({}) {{\n",
                    Self::emit_expr(start),
                    Self::emit_expr(end)
                ));
                let next_indent = format!("{indent}    ");
                for s in &body.stmts {
                    Self::emit_stmt(out, s, &next_indent);
                }
                out.push_str(&format!("{indent}}}\n"));
            }
            StmtDef::ForIn {
                item,
                collection,
                body,
            } => {
                out.push_str(&format!(
                    "{indent}for {item} in ({}.iter().cloned()) {{\n",
                    Self::emit_expr(collection)
                ));
                let next_indent = format!("{indent}    ");
                for s in &body.stmts {
                    Self::emit_stmt(out, s, &next_indent);
                }
                out.push_str(&format!("{indent}}}\n"));
            }
            StmtDef::Break => {
                out.push_str(&format!("{indent}break;\n"));
            }
            StmtDef::Continue => {
                out.push_str(&format!("{indent}continue;\n"));
            }
            StmtDef::Expr(e) => {
                out.push_str(&format!("{indent}{};\n", Self::emit_expr(e)));
            }
            StmtDef::Block(b) => {
                out.push_str(&format!("{indent}{{\n"));
                let next_indent = format!("{indent}    ");
                for s in &b.stmts {
                    Self::emit_stmt(out, s, &next_indent);
                }
                out.push_str(&format!("{indent}}}\n"));
            }
        }
    }

    fn emit_expr(expr: &ExprDef) -> String {
        match expr {
            ExprDef::LiteralInt(n) => format!("{n}i64"),
            ExprDef::LiteralFloat(f) => format!("{f}f64"),
            ExprDef::LiteralText(s) => format!("{s:?}.to_string()"),
            ExprDef::LiteralBool(b) => format!("{b}"),
            ExprDef::LiteralNull => "None".to_string(),
            ExprDef::Var(v) => v.clone(),
            ExprDef::Binary { op, left, right } => {
                let op_str = match op {
                    BinaryOp::Add => "+",
                    BinaryOp::Sub => "-",
                    BinaryOp::Mul => "*",
                    BinaryOp::Div => "/",
                    BinaryOp::Eq => "==",
                    BinaryOp::NotEq => "!=",
                    BinaryOp::Lt => "<",
                    BinaryOp::LtEq => "<=",
                    BinaryOp::Gt => ">",
                    BinaryOp::GtEq => ">=",
                    BinaryOp::And => "&&",
                    BinaryOp::Or => "||",
                };
                format!(
                    "({} {} {})",
                    Self::emit_expr(left),
                    op_str,
                    Self::emit_expr(right)
                )
            }
            ExprDef::Call { func, args } => {
                let safe_func = func.replace(' ', "_");
                let args_str: Vec<String> = args.iter().map(Self::emit_expr).collect();
                format!("{safe_func}({})", args_str.join(", "))
            }
            ExprDef::RecordInit {
                record_name,
                fields,
            } => {
                let fields_str: Vec<String> = fields
                    .iter()
                    .map(|(name, val)| format!("{}: {}", name, Self::emit_expr(val)))
                    .collect();
                format!("{record_name} {{ {} }}", fields_str.join(", "))
            }
            ExprDef::FieldAccess { target, field } => {
                format!("({}).{field}", Self::emit_expr(target))
            }
            ExprDef::ListLit { elements, .. } => {
                let elems_str: Vec<String> = elements.iter().map(Self::emit_expr).collect();
                format!("vec![{}]", elems_str.join(", "))
            }
            ExprDef::Index { target, index } => {
                format!(
                    "sjm_runtime_list_get(&({}), ({} as i64))",
                    Self::emit_expr(target),
                    Self::emit_expr(index)
                )
            }
            ExprDef::Borrow { target, .. } => {
                format!("(&{target})")
            }
            _ => "0".to_string(),
        }
    }
}
