use crate::diagnostic::TypeError;
use sajimora_hir::{BlockDef, ExprDef, StmtDef, SymbolTable};
use std::collections::{HashMap, HashSet};
use std::path::{Path, PathBuf};

/// Transitive Capability & Effect Algebra Engine (Milestone M4)
pub struct CapabilityChecker<'a> {
    table: &'a SymbolTable,
    errors: Vec<TypeError>,
}

impl<'a> CapabilityChecker<'a> {
    pub fn new(table: &'a SymbolTable) -> Self {
        Self {
            table,
            errors: Vec::new(),
        }
    }

    pub fn check_all(mut self) -> Vec<TypeError> {
        // 1. Build Call Graph & Direct Intrinsic Capabilities
        let mut callees: HashMap<String, HashSet<String>> = HashMap::new();
        let mut direct_caps: HashMap<String, HashSet<String>> = HashMap::new();

        for (name, func) in &self.table.functions {
            let mut func_callees = HashSet::new();
            let mut func_caps = HashSet::new();

            // Seed with explicitly declared capabilities
            for cap in &func.required_capabilities {
                func_caps.insert(cap.clone());
            }

            if let Some(body) = &func.body {
                self.collect_block_effects(body, &mut func_callees, &mut func_caps);
            }

            callees.insert(name.clone(), func_callees);
            direct_caps.insert(name.clone(), func_caps);
        }

        // 2. Fixed-Point Transitive Inference for Private Functions
        // Private functions automatically infer capabilities along the local call graph.
        // Cap(F) = Direct(F) ∪ ⋃ { Cap(G) for G in Callees(F) }
        let mut effective_caps = direct_caps.clone();
        let mut changed = true;

        while changed {
            changed = false;
            for (name, func) in &self.table.functions {
                let func_callees = match callees.get(name) {
                    Some(c) => c.clone(),
                    None => continue,
                };

                for callee in &func_callees {
                    if let Some(callee_caps) = effective_caps.get(callee).cloned() {
                        let current_caps = effective_caps.get_mut(name).unwrap();
                        for cap in callee_caps {
                            // If private, inherit capability transitively
                            if !func.is_public && current_caps.insert(cap) {
                                changed = true;
                            }
                        }
                    }
                }
            }
        }

        // 3. Verification of Public APIs (Principle 5.1 & 5.2)
        // Public functions MUST explicitly declare all required capabilities.
        // Cap(F) ⊇ Cap(G). If G requires Cap and F does not declare it -> Halt with [E201].
        for (name, func) in &self.table.functions {
            if func.is_public {
                let declared: HashSet<String> =
                    func.required_capabilities.iter().cloned().collect();

                // Direct capabilities check
                if let Some(direct) = direct_caps.get(name) {
                    for cap in direct {
                        if !is_capability_satisfied(cap, &declared) {
                            self.errors.push(TypeError::UndeclaredCapabilityCaller {
                                caller: format!("public function '{}'", name),
                                capability: cap.clone(),
                                callee: None,
                                span: None,
                            });
                        }
                    }
                }

                // Transitive callees check
                if let Some(func_callees) = callees.get(name) {
                    for callee_name in func_callees {
                        if let Some(callee_caps) = effective_caps.get(callee_name) {
                            for cap in callee_caps {
                                if !is_capability_satisfied(cap, &declared) {
                                    self.errors.push(TypeError::UndeclaredCapabilityCaller {
                                        caller: format!("public function '{}'", name),
                                        capability: cap.clone(),
                                        callee: Some(callee_name.clone()),
                                        span: None,
                                    });
                                }
                            }
                        } else if !self.table.native_libs.contains_key(callee_name)
                            && !is_host_builtin(callee_name)
                        {
                            // Unresolved external function call cannot be assumed capability-free
                            self.errors.push(TypeError::UndeclaredCapabilityCaller {
                                caller: format!("public function '{}'", name),
                                capability: "unresolved external function requires explicit import and declared capabilities".to_string(),
                                callee: Some(callee_name.clone()),
                                span: None,
                            });
                        }
                    }
                }
            }
        }

        // Check for unresolved external calls across private functions
        for (name, func_callees) in &callees {
            if let Some(func) = self.table.functions.get(name) {
                if !func.is_public {
                    for callee_name in func_callees {
                        if !self.table.functions.contains_key(callee_name)
                            && !self.table.native_libs.contains_key(callee_name)
                            && !is_host_builtin(callee_name)
                        {
                            self.errors.push(TypeError::UndeclaredCapabilityCaller {
                                caller: format!("private function '{}'", name),
                                capability: "unresolved external function requires explicit import and declared capabilities".to_string(),
                                callee: Some(callee_name.clone()),
                                span: None,
                            });
                        }
                    }
                }
            }
        }

        // 4. Application Root Boundary Verification (Principle 5.1)
        // Standalone application root must explicitly grant all reachable capabilities.
        if let Some(startup) = &self.table.startup {
            let mut startup_callees = HashSet::new();
            let mut startup_direct_caps = HashSet::new();

            if let Some(body) = &startup.body {
                self.collect_block_effects(body, &mut startup_callees, &mut startup_direct_caps);
            }

            let granted: HashSet<String> = startup.permissions.iter().cloned().collect();

            // Check for unresolved external calls directly in application root
            for callee_name in &startup_callees {
                if !self.table.functions.contains_key(callee_name)
                    && !self.table.native_libs.contains_key(callee_name)
                    && !is_host_builtin(callee_name)
                {
                    self.errors.push(TypeError::UndeclaredCapabilityCaller {
                        caller: "application entry point".to_string(),
                        capability: "unresolved external function requires explicit import and declared capabilities".to_string(),
                        callee: Some(callee_name.clone()),
                        span: None,
                    });
                }
            }

            // Verify direct operations in application root
            for cap in &startup_direct_caps {
                if !is_capability_satisfied(cap, &granted) {
                    self.errors.push(TypeError::UndeclaredCapabilityCaller {
                        caller: "application entry point".to_string(),
                        capability: cap.clone(),
                        callee: None,
                        span: None,
                    });
                }
            }

            // Transitively explore all reachable functions from application root
            let mut visited = HashSet::new();
            let mut queue: Vec<String> = startup_callees.into_iter().collect();

            while let Some(func_name) = queue.pop() {
                if !visited.insert(func_name.clone()) {
                    continue;
                }

                // Check capabilities of reachable function
                if let Some(caps) = effective_caps.get(&func_name) {
                    for cap in caps {
                        if !is_capability_satisfied(cap, &granted) {
                            self.errors.push(TypeError::UndeclaredCapabilityCaller {
                                caller: "application entry point".to_string(),
                                capability: cap.clone(),
                                callee: Some(func_name.clone()),
                                span: None,
                            });
                        }
                    }
                }

                // Queue transitive callees
                if let Some(c_list) = callees.get(&func_name) {
                    for next_callee in c_list {
                        if !visited.contains(next_callee) {
                            queue.push(next_callee.clone());
                        }
                    }
                }
            }
        }

        self.errors
    }

    fn collect_block_effects(
        &self,
        block: &BlockDef,
        callees: &mut HashSet<String>,
        caps: &mut HashSet<String>,
    ) {
        for stmt in &block.stmts {
            self.collect_stmt_effects(stmt, callees, caps);
        }
    }

    fn collect_stmt_effects(
        &self,
        stmt: &StmtDef,
        callees: &mut HashSet<String>,
        caps: &mut HashSet<String>,
    ) {
        match stmt {
            StmtDef::Let { init, .. } => self.collect_expr_effects(init, callees, caps),
            StmtDef::Assign { expr, .. } => self.collect_expr_effects(expr, callees, caps),
            StmtDef::Return { expr } => {
                if let Some(e) = expr {
                    self.collect_expr_effects(e, callees, caps);
                }
            }
            StmtDef::If {
                condition,
                then_block,
                otherwise_block,
            } => {
                self.collect_expr_effects(condition, callees, caps);
                self.collect_block_effects(then_block, callees, caps);
                if let Some(other) = otherwise_block {
                    self.collect_block_effects(other, callees, caps);
                }
            }
            StmtDef::ForIn {
                collection, body, ..
            } => {
                self.collect_expr_effects(collection, callees, caps);
                self.collect_block_effects(body, callees, caps);
            }
            StmtDef::ForRange {
                start, end, body, ..
            } => {
                self.collect_expr_effects(start, callees, caps);
                self.collect_expr_effects(end, callees, caps);
                self.collect_block_effects(body, callees, caps);
            }
            StmtDef::Break | StmtDef::Continue => {}
            StmtDef::Expr(e) => self.collect_expr_effects(e, callees, caps),
            StmtDef::Block(b) => self.collect_block_effects(b, callees, caps),
        }
    }

    fn collect_expr_effects(
        &self,
        expr: &ExprDef,
        callees: &mut HashSet<String>,
        caps: &mut HashSet<String>,
    ) {
        match expr {
            ExprDef::Call { func, args } => {
                // Check intrinsic operations
                match func.as_str() {
                    "print" | "println" => {
                        caps.insert("io.stdout".to_string());
                    }
                    "ask" | "read_stdin" => {
                        caps.insert("io.stdin".to_string());
                    }
                    "read_file" | "read_text" | "read_secret" => {
                        caps.insert("io.fs.read".to_string());
                    }
                    "write_file" | "write_text" | "append_file" => {
                        caps.insert("io.fs.write".to_string());
                    }
                    "net_connect" | "http_get" | "http_post" => {
                        caps.insert("net.connect".to_string());
                    }
                    "net_listen" => {
                        caps.insert("net.listen".to_string());
                    }
                    "db_query" | "db_find" => {
                        caps.insert("db.read".to_string());
                    }
                    "db_save" | "db_delete" => {
                        caps.insert("db.write".to_string());
                    }
                    "host_read_file" => {
                        caps.insert("io.fs.read".to_string());
                    }
                    "host_write_file" => {
                        caps.insert("io.fs.write".to_string());
                    }
                    "host_buf_new"
                    | "host_buf_push"
                    | "host_buf_len"
                    | "host_buf_get"
                    | "host_buf_set" => {}
                    other => {
                        // User-defined or library function call
                        callees.insert(other.to_string());
                    }
                }

                for arg in args {
                    self.collect_expr_effects(arg, callees, caps);
                }
            }
            ExprDef::Binary { left, right, .. } => {
                self.collect_expr_effects(left, callees, caps);
                self.collect_expr_effects(right, callees, caps);
            }
            ExprDef::Borrow { .. } | ExprDef::Var(_) => {}
            ExprDef::LiteralInt(_)
            | ExprDef::LiteralFloat(_)
            | ExprDef::LiteralText(_)
            | ExprDef::LiteralBool(_)
            | ExprDef::LiteralNull => {}
            ExprDef::FieldAccess { target, .. } => {
                self.collect_expr_effects(target, callees, caps);
            }
            ExprDef::RecordInit { fields, .. } => {
                for (_, fexpr) in fields {
                    self.collect_expr_effects(fexpr, callees, caps);
                }
            }
            ExprDef::ListLit { elements, .. } => {
                for elem in elements {
                    self.collect_expr_effects(elem, callees, caps);
                }
            }
            ExprDef::MapLit { entries, .. } => {
                for (k, v) in entries {
                    self.collect_expr_effects(k, callees, caps);
                    self.collect_expr_effects(v, callees, caps);
                }
            }
            ExprDef::Index { target, index } => {
                self.collect_expr_effects(target, callees, caps);
                self.collect_expr_effects(index, callees, caps);
            }
        }
    }
}

/// Builtins provided by the explicit host runtime extension. They are not
/// user-defined functions, but they are also not unresolved externals.
pub fn is_host_builtin(name: &str) -> bool {
    matches!(
        name,
        "host_buf_new"
            | "host_buf_push"
            | "host_buf_len"
            | "host_buf_get"
            | "host_buf_set"
            | "host_read_file"
            | "host_write_file"
    )
}

/// Checks whether `required` capability is satisfied by the `declared` capability set.
/// Supports exact matching and prefix wildcarding (e.g. `io.fs.*` satisfies `io.fs.read`).
pub fn is_capability_satisfied(required: &str, declared: &HashSet<String>) -> bool {
    if declared.contains(required) {
        return true;
    }
    // Check prefix hierarchy (e.g., "io.*" or "io.fs.*")
    for decl in declared {
        if decl == "*" || decl == "all" {
            return true;
        }
        if let Some(prefix) = decl.strip_suffix(".*") {
            if required.starts_with(prefix) {
                return true;
            }
        }
    }
    false
}

/// Sandboxed Filesystem Path Verification (Milestone M4, Section 5.4)
///
/// Enforces:
/// 1. Path Canonicalization relative to sandbox root.
/// 2. Traversal Prevention: Rejects any paths containing `../` that escape the sandbox.
/// 3. Symlink Boundary Checks: Rejects symlinks that resolve outside the sandbox root.
pub fn verify_sandbox_path(root: &Path, requested: &str) -> Result<PathBuf, TypeError> {
    // 1. Check syntactic traversal attempt
    let path = Path::new(requested);
    for component in path.components() {
        if let std::path::Component::ParentDir = component {
            return Err(TypeError::DirectoryTraversalSecurityViolation {
                message: format!(
                    "Path '{}' contains forbidden parent directory component '..'",
                    requested
                ),
                span: None,
            });
        }
    }

    // 2. Resolve relative to sandbox root
    let resolved = if path.is_absolute() {
        // Absolute paths must start with sandbox root
        if !path.starts_with(root) {
            return Err(TypeError::DirectoryTraversalSecurityViolation {
                message: format!(
                    "Absolute path '{}' escapes sandbox root '{}'",
                    requested,
                    root.display()
                ),
                span: None,
            });
        }
        path.to_path_buf()
    } else {
        root.join(path)
    };

    // 3. Symlink Boundary Verification (M0 Section 5.4 Item 3)
    // If the path or any existing ancestor is a symlink, verify its target does not escape sandbox root
    if let Ok(canon_root) = root.canonicalize() {
        // Find closest existing ancestor (ensures non-existent destinations verify their parent directories)
        let mut check_ancestor = resolved.as_path();
        while !check_ancestor.exists() {
            if let Some(parent) = check_ancestor.parent() {
                check_ancestor = parent;
            } else {
                break;
            }
        }

        if let Ok(canon_ancestor) = check_ancestor.canonicalize() {
            if !canon_ancestor.starts_with(&canon_root) {
                return Err(TypeError::DirectoryTraversalSecurityViolation {
                    message: format!(
                        "Destination path '{}' resolves via symlink to '{}' outside sandbox root '{}'",
                        check_ancestor.display(),
                        canon_ancestor.display(),
                        canon_root.display()
                    ),
                    span: None,
                });
            }
        }
    }

    Ok(resolved)
}

/// Operation-Segregated Sandboxed Filesystem Access (M0 Section 5.4 Item 4)
///
/// Enforces:
/// - Operation Segregation: `read` cannot mutate; `write` cannot inspect unpermitted paths.
/// - Requires explicit `io.fs.read` for read access, and explicit `io.fs.write` for write access.
pub fn verify_sandbox_operation(
    root: &Path,
    requested: &str,
    is_write: bool,
    granted_caps: &HashSet<String>,
) -> Result<PathBuf, TypeError> {
    let required_cap = if is_write {
        "io.fs.write"
    } else {
        "io.fs.read"
    };
    if !is_capability_satisfied(required_cap, granted_caps) {
        return Err(TypeError::UndeclaredCapabilityCaller {
            caller: if is_write {
                "filesystem write operation".to_string()
            } else {
                "filesystem read operation".to_string()
            },
            capability: required_cap.to_string(),
            callee: None,
            span: None,
        });
    }

    verify_sandbox_path(root, requested)
}
