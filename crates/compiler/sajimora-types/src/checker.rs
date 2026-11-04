use crate::capability::CapabilityChecker;
use crate::diagnostic::{TypeError, TypeWarning};
use crate::memory::{MemoryRegion, MemoryScopeTracker};
use crate::ownership::OwnershipTracker;
use crate::scope::ScopeManager;
use sajimora_hir::{
    BinaryOp, BlockDef, ExprDef, FunctionDef, HirType, PrimitiveType, StmtDef, SymbolTable,
};
use std::collections::{HashMap, HashSet};

pub struct TypeChecker<'a> {
    pub table: &'a SymbolTable,
    pub errors: Vec<TypeError>,
    pub warnings: Vec<TypeWarning>,
    pub loop_depth: usize,
}

impl<'a> TypeChecker<'a> {
    pub fn new(table: &'a SymbolTable) -> Self {
        Self {
            table,
            errors: Vec::new(),
            warnings: Vec::new(),
            loop_depth: 0,
        }
    }

    pub fn check_all(mut self) -> Vec<TypeError> {
        self.check_schemas();
        self.check_records();
        self.check_errors();
        self.check_native_libs();
        self.check_services();
        self.check_functions();
        self.check_capabilities();
        self.errors
    }

    pub fn check_with_warnings(mut self) -> (Vec<TypeError>, Vec<TypeWarning>) {
        self.check_schemas();
        self.check_records();
        self.check_errors();
        self.check_native_libs();
        self.check_services();
        self.check_functions();
        self.check_capabilities();
        (self.errors, self.warnings)
    }

    fn check_capabilities(&mut self) {
        let cap_errors = CapabilityChecker::new(self.table).check_all();
        self.errors.extend(cap_errors);
    }

    // -------------------------------------------------------------------------
    // 1. Schema Validation (Public Wire Contracts - Gate 1 & Gate 2)
    // -------------------------------------------------------------------------
    fn check_schemas(&mut self) {
        for (schema_name, schema) in &self.table.schemas {
            let field_names: HashSet<String> =
                schema.fields.iter().map(|f| f.name.clone()).collect();

            // Check field types and default values
            for field in &schema.fields {
                self.check_type_exists(&field.ty);

                // If field type is a Choice (enum), verify default value is a valid variant
                if let HirType::Custom(choice_name) = &field.ty {
                    if let Some(choice) = self.table.choices.get(choice_name) {
                        if let Some(default_val) = &field.default_val {
                            let variant_name =
                                default_val.rsplit('.').next().unwrap_or(default_val).trim();
                            if !choice.variants.iter().any(|v| v == variant_name) {
                                self.errors.push(TypeError::TypeMismatch {
                                    expected: format!(
                                        "one of choice variants {:?}",
                                        choice.variants
                                    ),
                                    found: default_val.clone(),
                                    span: None,
                                });
                            }
                        }
                    }
                }
            }

            // Check Upcast blocks: assigned fields must exist in this schema
            for upcast in &schema.upcasts {
                for (target_field, _expr) in &upcast.assignments {
                    let bare_field = target_field.split('.').next().unwrap_or(target_field);
                    if !field_names.contains(bare_field) {
                        self.errors.push(TypeError::TypeMismatch {
                            expected: format!(
                                "field '{}' to exist in schema '{}'",
                                bare_field, schema_name
                            ),
                            found: format!("unknown target '{}'", target_field),
                            span: None,
                        });
                    }
                }
            }

            // Check Downcast blocks: assigned fields must refer to existing self fields
            for downcast in &schema.downcasts {
                for (_target_field, expr) in &downcast.assignments {
                    if let Some(field_ref) = expr.strip_prefix("self.") {
                        let bare_field = field_ref.split('.').next().unwrap_or(field_ref);
                        if !field_names.contains(bare_field) {
                            self.errors.push(TypeError::TypeMismatch {
                                expected: format!(
                                    "field '{}' to exist on 'self' in schema '{}'",
                                    bare_field, schema_name
                                ),
                                found: format!("unknown reference '{}'", expr),
                                span: None,
                            });
                        }
                    }
                }
            }
        }
    }

    // -------------------------------------------------------------------------
    // 2. Internal Record Validation (Gate 1 safety, skipped in Gate 2)
    // -------------------------------------------------------------------------
    fn check_records(&mut self) {
        for (record_name, record) in &self.table.records {
            let mut field_names: HashSet<String> = HashSet::new();
            for field in &record.fields {
                if !field_names.insert(field.name.clone()) {
                    self.errors.push(TypeError::DuplicateIdentifier {
                        name: format!("{}.{}", record_name, field.name),
                        span: None,
                    });
                }
                self.check_type_exists(&field.ty);
            }
        }
    }

    // -------------------------------------------------------------------------
    // 3. Error Validation
    // -------------------------------------------------------------------------
    fn check_errors(&mut self) {
        for (_err_name, err) in &self.table.errors {
            for variant in &err.variants {
                if let Some((_param_name, param_ty)) = &variant.param {
                    self.check_type_exists(param_ty);
                }
                if !(100..=599).contains(&variant.status_code) {
                    self.errors.push(TypeError::TypeMismatch {
                        expected: "valid HTTP status code (100-599)".to_string(),
                        found: variant.status_code.to_string(),
                        span: None,
                    });
                }
            }
        }
    }

    // -------------------------------------------------------------------------
    // 4. Native Library Validation
    // -------------------------------------------------------------------------
    fn check_native_libs(&mut self) {
        for (_lib_name, lib) in &self.table.native_libs {
            if lib.isolation == sajimora_hir::IsolationKind::InProcess
                && !lib.capabilities.is_empty()
            {
                self.errors.push(TypeError::TypeMismatch {
                    expected: "InProcess library to require capabilities: [] (Tier 1 pure compute)"
                        .to_string(),
                    found: format!("declared capabilities: {:?}", lib.capabilities),
                    span: None,
                });
            }
        }
    }

    // -------------------------------------------------------------------------
    // 5. Service & Capability & Ephemeral Memory Validation
    // -------------------------------------------------------------------------
    fn check_services(&mut self) {
        for (service_name, service) in &self.table.services {
            let mut declared_capabilities: HashMap<String, HashSet<String>> = HashMap::new();

            for cap_spec in &service.using_capabilities {
                let alias = cap_spec
                    .alias
                    .clone()
                    .unwrap_or_else(|| cap_spec.resource.clone());
                let actions_set: HashSet<String> = cap_spec.actions.iter().cloned().collect();
                declared_capabilities.insert(alias, actions_set);
            }

            for route in &service.routes {
                if let Some((_name, body_ty)) = &route.body_param {
                    self.check_type_exists(body_ty);
                }
                self.check_type_exists(&route.return_type);

                for inferred_cap in &route.inferred_capabilities {
                    if let Some((alias, action)) = inferred_cap.split_once('.') {
                        match declared_capabilities.get(alias) {
                            Some(actions) => {
                                if !actions.is_empty() && !actions.contains(action) {
                                    self.errors.push(TypeError::UndeclaredCapability {
                                        capability: inferred_cap.clone(),
                                        declared: format!(
                                            "{}({})",
                                            alias,
                                            actions.iter().cloned().collect::<Vec<_>>().join(", ")
                                        ),
                                        service: service_name.clone(),
                                        route: route.name.clone(),
                                    });
                                }
                            }
                            None => {
                                self.errors.push(TypeError::UndeclaredCapability {
                                    capability: inferred_cap.clone(),
                                    declared: "none (service declared no such capability)"
                                        .to_string(),
                                    service: service_name.clone(),
                                    route: route.name.clone(),
                                });
                            }
                        }
                    }
                }

                let mut tracker = MemoryScopeTracker::new();
                if let Some((body_name, _)) = &route.body_param {
                    tracker.bind(body_name, MemoryRegion::RequestArena);
                }
                tracker.bind("saved_user", MemoryRegion::RequestArena);
                tracker.bind("found_user", MemoryRegion::RequestArena);

                if route.path.contains("{id") {
                    tracker.bind("id", MemoryRegion::RequestArena);
                }
            }
        }
    }

    // -------------------------------------------------------------------------
    // 6. Top-Level Functions, Scopes, Ownership & Borrowing
    // -------------------------------------------------------------------------
    fn check_functions(&mut self) {
        for (_func_name, func) in &self.table.functions {
            for (_pname, pty) in &func.params {
                self.check_type_exists(pty);
            }
            self.check_type_exists(&func.return_type);

            if let Some(body) = &func.body {
                let mut scopes = ScopeManager::new();
                let mut ownership = OwnershipTracker::new(&self.table.records);

                // Register parameters in root scope (parameters are immutable bindings)
                for (pname, pty) in &func.params {
                    let _ = scopes.declare_variable(pname, pty.clone(), false, false);
                    ownership.init_variable(pname);
                }

                let mut returns_on_all_paths = false;
                self.check_block(
                    body,
                    &mut scopes,
                    &mut ownership,
                    func,
                    &mut returns_on_all_paths,
                );

                // E104: Non-Void functions require an explicit return on all code paths
                if func.return_type != HirType::Primitive(PrimitiveType::Void)
                    && !returns_on_all_paths
                {
                    self.errors.push(TypeError::MissingReturn {
                        function: func.name.clone(),
                        expected_return: format!("{:?}", func.return_type),
                        span: None,
                    });
                }
            }
        }
    }

    fn check_block(
        &mut self,
        block: &BlockDef,
        scopes: &mut ScopeManager,
        ownership: &mut OwnershipTracker<'a>,
        func: &FunctionDef,
        returns_on_all_paths: &mut bool,
    ) {
        let mut had_unconditional_return = false;
        for stmt in &block.stmts {
            if had_unconditional_return {
                self.warnings
                    .push(TypeWarning::UnreachableCode { span: None });
            }
            self.check_stmt(stmt, scopes, ownership, func, returns_on_all_paths);
            if matches!(stmt, StmtDef::Return { .. }) {
                had_unconditional_return = true;
            }
        }
    }

    fn check_stmt(
        &mut self,
        stmt: &StmtDef,
        scopes: &mut ScopeManager,
        ownership: &mut OwnershipTracker<'a>,
        func: &FunctionDef,
        returns_on_all_paths: &mut bool,
    ) {
        match stmt {
            StmtDef::Let {
                name,
                is_mutable,
                ty,
                init,
            } => {
                // 1. Evaluate init expression
                let init_ty = self.check_expr(init, scopes, ownership);

                // Move semantics: If initializing directly from a variable name
                if let ExprDef::Var(source_var) = init {
                    if let Err(e) = ownership.on_move(source_var, &init_ty) {
                        self.errors.push(e);
                    }
                }

                // 2. Type checking: ensure specified ty matches init_ty
                let var_ty = if let Some(expected_ty) = ty {
                    self.check_type_exists(expected_ty);
                    if !types_compatible(expected_ty, &init_ty) {
                        self.errors.push(TypeError::TypeMismatch {
                            expected: format!("{:?}", expected_ty),
                            found: format!("{:?}", init_ty),
                            span: None,
                        });
                    }
                    expected_ty.clone()
                } else {
                    init_ty
                };

                // 3. Register variable in scope (checks E101 same-scope duplicate, W102 outer warning)
                match scopes.declare_variable(name, var_ty, *is_mutable, true) {
                    Ok(maybe_warning) => {
                        if let Some(w) = maybe_warning {
                            self.warnings.push(w);
                        }
                        ownership.init_variable(name);
                    }
                    Err(e) => {
                        self.errors.push(e);
                    }
                }
            }
            StmtDef::Assign { target, expr } => {
                let expr_ty = self.check_expr(expr, scopes, ownership);

                if let Some(binding) = scopes.lookup(target).cloned() {
                    // Check mutability & active borrows
                    if self.loop_depth > 0 && ownership.is_borrowed(target) {
                        self.errors.push(TypeError::CannotMutateDuringIteration {
                            name: target.clone(),
                            span: None,
                        });
                    } else if let Err(e) = ownership.on_mutate(target, binding.is_mutable) {
                        self.errors.push(e);
                    }

                    // Check type compatibility
                    if !types_compatible(&binding.ty, &expr_ty) {
                        self.errors.push(TypeError::TypeMismatch {
                            expected: format!("{:?}", binding.ty),
                            found: format!("{:?}", expr_ty),
                            span: None,
                        });
                    }
                } else {
                    self.errors.push(TypeError::UnknownType {
                        name: target.clone(),
                        span: None,
                    });
                }
            }
            StmtDef::Return { expr } => {
                *returns_on_all_paths = true;
                if let Some(e) = expr {
                    let ret_ty = self.check_expr(e, scopes, ownership);

                    // E106: Cannot return reference to local stack allocation
                    if let ExprDef::Borrow { target, .. } = e {
                        if let Some(binding) = scopes.lookup(target) {
                            if binding.is_local_stack {
                                self.errors.push(TypeError::LocalReferenceEscape {
                                    name: target.clone(),
                                    span: None,
                                });
                            }
                        }
                    }

                    // Check return type compatibility
                    if !types_compatible(&func.return_type, &ret_ty) {
                        self.errors.push(TypeError::TypeMismatch {
                            expected: format!("{:?}", func.return_type),
                            found: format!("{:?}", ret_ty),
                            span: None,
                        });
                    }
                } else if func.return_type != HirType::Primitive(PrimitiveType::Void) {
                    self.errors.push(TypeError::TypeMismatch {
                        expected: format!("{:?}", func.return_type),
                        found: "Void (bare return)".to_string(),
                        span: None,
                    });
                }
            }
            StmtDef::If {
                condition,
                then_block,
                otherwise_block,
            } => {
                let cond_ty = self.check_expr(condition, scopes, ownership);
                if cond_ty != HirType::Primitive(PrimitiveType::Boolean) {
                    self.errors.push(TypeError::TypeMismatch {
                        expected: "Boolean".to_string(),
                        found: format!("{:?}", cond_ty),
                        span: None,
                    });
                }

                let then_scope_id = scopes.push_scope();
                let mut then_returns = false;
                self.check_block(then_block, scopes, ownership, func, &mut then_returns);
                ownership.pop_scope(then_scope_id);
                scopes.pop_scope();

                let mut otherwise_returns = false;
                if let Some(other) = otherwise_block {
                    let other_scope_id = scopes.push_scope();
                    self.check_block(other, scopes, ownership, func, &mut otherwise_returns);
                    ownership.pop_scope(other_scope_id);
                    scopes.pop_scope();
                }

                if then_returns && otherwise_returns {
                    *returns_on_all_paths = true;
                }
            }
            StmtDef::ForIn {
                item,
                collection,
                body,
            } => {
                let col_ty = self.check_expr(collection, scopes, ownership);

                let elem_ty = match &col_ty {
                    HirType::List(inner) => (**inner).clone(),
                    HirType::Map(k_ty, _) => (**k_ty).clone(),
                    _ => {
                        self.errors.push(TypeError::TypeMismatch {
                            expected: "List or Map collection".to_string(),
                            found: format!("{:?}", col_ty),
                            span: None,
                        });
                        HirType::Unknown("collection".to_string())
                    }
                };

                let loop_scope_id = scopes.push_scope();

                // Borrow collection during active iteration
                if let ExprDef::Var(col_name) = collection {
                    if let Some(binding) = scopes.lookup(col_name) {
                        if let Err(e) =
                            ownership.on_borrow(col_name, false, binding.is_mutable, loop_scope_id)
                        {
                            self.errors.push(e);
                        }
                    }
                }

                // Register loop item variable in loop scope (immutable)
                if let Err(e) = scopes.declare_variable(item, elem_ty, false, true) {
                    self.errors.push(e);
                } else {
                    ownership.init_variable(item);
                }

                self.loop_depth += 1;
                let mut loop_returns = false;
                self.check_block(body, scopes, ownership, func, &mut loop_returns);
                self.loop_depth -= 1;

                ownership.pop_scope(loop_scope_id);
                scopes.pop_scope();
            }
            StmtDef::ForRange {
                index,
                start,
                end,
                body,
            } => {
                let start_ty = self.check_expr(start, scopes, ownership);
                let end_ty = self.check_expr(end, scopes, ownership);

                if start_ty != HirType::Primitive(PrimitiveType::Int) {
                    self.errors.push(TypeError::TypeMismatch {
                        expected: "Int (range start bound)".to_string(),
                        found: format!("{:?}", start_ty),
                        span: None,
                    });
                }
                if end_ty != HirType::Primitive(PrimitiveType::Int) {
                    self.errors.push(TypeError::TypeMismatch {
                        expected: "Int (range end bound)".to_string(),
                        found: format!("{:?}", end_ty),
                        span: None,
                    });
                }

                let loop_scope_id = scopes.push_scope();

                // Register loop index variable in loop scope (immutable)
                if let Err(e) = scopes.declare_variable(
                    index,
                    HirType::Primitive(PrimitiveType::Int),
                    false,
                    true,
                ) {
                    self.errors.push(e);
                } else {
                    ownership.init_variable(index);
                }

                self.loop_depth += 1;
                let mut loop_returns = false;
                self.check_block(body, scopes, ownership, func, &mut loop_returns);
                self.loop_depth -= 1;

                ownership.pop_scope(loop_scope_id);
                scopes.pop_scope();
            }
            StmtDef::Break => {
                if self.loop_depth == 0 {
                    self.errors.push(TypeError::BreakOutsideLoop { span: None });
                }
            }
            StmtDef::Continue => {
                if self.loop_depth == 0 {
                    self.errors
                        .push(TypeError::ContinueOutsideLoop { span: None });
                }
            }
            StmtDef::Block(inner) => {
                let scope_id = scopes.push_scope();
                self.check_block(inner, scopes, ownership, func, returns_on_all_paths);
                ownership.pop_scope(scope_id);
                scopes.pop_scope();
            }
            StmtDef::Expr(e) => {
                self.check_expr(e, scopes, ownership);
            }
        }
    }

    /// Host runtime builtins (Revision 3 host extension). These are explicit,
    /// capability-gated calls, not ambient language magic.
    fn check_host_builtin(&mut self, name: &str, args: &[HirType]) -> Option<HirType> {
        let int_ty = HirType::Primitive(PrimitiveType::Int);
        let list_int_ty = HirType::List(Box::new(int_ty.clone()));
        let signature: Option<(Vec<HirType>, HirType)> = match name {
            "host_buf_new" => Some((vec![], list_int_ty.clone())),
            "host_buf_push" => Some((vec![list_int_ty.clone(), int_ty.clone()], list_int_ty.clone())),
            "host_buf_len" => Some((vec![list_int_ty.clone()], int_ty.clone())),
            "host_buf_get" => Some((vec![list_int_ty.clone(), int_ty.clone()], int_ty.clone())),
            "host_buf_set" => Some((
                vec![list_int_ty.clone(), int_ty.clone(), int_ty.clone()],
                int_ty.clone(),
            )),
            "host_read_file" => Some((vec![list_int_ty.clone()], list_int_ty.clone())),
            "host_write_file" => Some((vec![list_int_ty.clone(), list_int_ty.clone()], int_ty.clone())),
            _ => None,
        };
        let (params, ret) = signature?;
        if args.len() != params.len() {
            self.errors.push(TypeError::TypeMismatch {
                expected: format!("{} argument(s) for {}", params.len(), name),
                found: format!("{}", args.len()),
                span: None,
            });
            return Some(ret);
        }
        for (idx, (expected, found)) in params.iter().zip(args.iter()).enumerate() {
            let compatible = expected == found || matches!(found, HirType::Unknown(_));
            if !compatible {
                self.errors.push(TypeError::TypeMismatch {
                    expected: format!("{:?} (argument {})", expected, idx + 1),
                    found: format!("{:?}", found),
                    span: None,
                });
            }
        }
        Some(ret)
    }

    fn check_expr(
        &mut self,
        expr: &ExprDef,
        scopes: &ScopeManager,
        ownership: &mut OwnershipTracker<'a>,
    ) -> HirType {
        match expr {
            ExprDef::LiteralInt(_) => HirType::Primitive(PrimitiveType::Int),
            ExprDef::LiteralFloat(_) => HirType::Primitive(PrimitiveType::Float),
            ExprDef::LiteralText(_) => HirType::Primitive(PrimitiveType::Text),
            ExprDef::LiteralBool(_) => HirType::Primitive(PrimitiveType::Boolean),
            ExprDef::LiteralNull => HirType::Primitive(PrimitiveType::Void),
            ExprDef::Var(name) => {
                if let Some(binding) = scopes.lookup(name) {
                    if let Err(e) = ownership.on_access(name) {
                        self.errors.push(e);
                    }
                    binding.ty.clone()
                } else if self.table.records.contains_key(name)
                    || self.table.schemas.contains_key(name)
                    || self.table.choices.contains_key(name)
                {
                    HirType::Custom(name.clone())
                } else {
                    self.errors.push(TypeError::UnknownType {
                        name: name.clone(),
                        span: None,
                    });
                    HirType::Unknown(name.clone())
                }
            }
            ExprDef::Borrow { target, is_mutable } => {
                if let Some(binding) = scopes.lookup(target) {
                    if let Err(e) = ownership.on_borrow(
                        target,
                        *is_mutable,
                        binding.is_mutable,
                        scopes.current_scope_id(),
                    ) {
                        self.errors.push(e);
                    }
                    HirType::Reference(Box::new(binding.ty.clone()), *is_mutable)
                } else {
                    self.errors.push(TypeError::UnknownType {
                        name: target.clone(),
                        span: None,
                    });
                    HirType::Unknown(target.clone())
                }
            }
            ExprDef::Binary { op, left, right } => {
                let lt = self.check_expr(left, scopes, ownership);
                let rt = self.check_expr(right, scopes, ownership);

                match op {
                    BinaryOp::Add => {
                        if lt == HirType::Primitive(PrimitiveType::Int)
                            && rt == HirType::Primitive(PrimitiveType::Int)
                        {
                            HirType::Primitive(PrimitiveType::Int)
                        } else if lt == HirType::Primitive(PrimitiveType::Float)
                            && rt == HirType::Primitive(PrimitiveType::Float)
                        {
                            HirType::Primitive(PrimitiveType::Float)
                        } else if lt == HirType::Primitive(PrimitiveType::Text)
                            && rt == HirType::Primitive(PrimitiveType::Text)
                        {
                            HirType::Primitive(PrimitiveType::Text)
                        } else {
                            self.errors.push(TypeError::TypeMismatch {
                                expected: format!("{:?}", lt),
                                found: format!("{:?}", rt),
                                span: None,
                            });
                            lt
                        }
                    }
                    BinaryOp::Sub | BinaryOp::Mul | BinaryOp::Div => {
                        if lt == HirType::Primitive(PrimitiveType::Int)
                            && rt == HirType::Primitive(PrimitiveType::Int)
                        {
                            HirType::Primitive(PrimitiveType::Int)
                        } else if lt == HirType::Primitive(PrimitiveType::Float)
                            && rt == HirType::Primitive(PrimitiveType::Float)
                        {
                            HirType::Primitive(PrimitiveType::Float)
                        } else {
                            self.errors.push(TypeError::TypeMismatch {
                                expected: format!("{:?}", lt),
                                found: format!("{:?}", rt),
                                span: None,
                            });
                            lt
                        }
                    }
                    BinaryOp::Eq | BinaryOp::NotEq => {
                        if !types_compatible(&lt, &rt) {
                            self.errors.push(TypeError::TypeMismatch {
                                expected: format!("{:?}", lt),
                                found: format!("{:?}", rt),
                                span: None,
                            });
                        }
                        HirType::Primitive(PrimitiveType::Boolean)
                    }
                    BinaryOp::Lt | BinaryOp::LtEq | BinaryOp::Gt | BinaryOp::GtEq => {
                        let is_numeric = (lt == HirType::Primitive(PrimitiveType::Int)
                            && rt == HirType::Primitive(PrimitiveType::Int))
                            || (lt == HirType::Primitive(PrimitiveType::Float)
                                && rt == HirType::Primitive(PrimitiveType::Float));
                        if !is_numeric {
                            self.errors.push(TypeError::TypeMismatch {
                                expected: "numeric comparison (Int or Float)".to_string(),
                                found: format!("{:?} vs {:?}", lt, rt),
                                span: None,
                            });
                        }
                        HirType::Primitive(PrimitiveType::Boolean)
                    }
                    BinaryOp::And | BinaryOp::Or => {
                        if lt != HirType::Primitive(PrimitiveType::Boolean)
                            || rt != HirType::Primitive(PrimitiveType::Boolean)
                        {
                            self.errors.push(TypeError::TypeMismatch {
                                expected: "Boolean".to_string(),
                                found: format!("{:?} and {:?}", lt, rt),
                                span: None,
                            });
                        }
                        HirType::Primitive(PrimitiveType::Boolean)
                    }
                }
            }
            ExprDef::Call { func, args } => {
                let mut arg_types = Vec::new();
                for arg in args {
                    arg_types.push(self.check_expr(arg, scopes, ownership));
                }
                if let Some(ret) = self.check_host_builtin(func, &arg_types) {
                    ret
                } else if let Some(f) = self.table.functions.get(func) {
                    f.return_type.clone()
                } else {
                    HirType::Unknown(func.clone())
                }
            }
            ExprDef::FieldAccess { target, field } => {
                let target_ty = self.check_expr(target, scopes, ownership);
                if let HirType::Custom(record_name) = &target_ty {
                    if let Some(record) = self.table.records.get(record_name) {
                        if let Some(f) = record.fields.iter().find(|f| f.name == *field) {
                            return f.ty.clone();
                        }
                    } else if let Some(schema) = self.table.schemas.get(record_name) {
                        if let Some(f) = schema.fields.iter().find(|f| f.name == *field) {
                            return f.ty.clone();
                        }
                    }
                }
                HirType::Unknown(field.clone())
            }
            ExprDef::RecordInit {
                record_name,
                fields,
            } => {
                for (_fname, fexpr) in fields {
                    self.check_expr(fexpr, scopes, ownership);
                }
                HirType::Custom(record_name.clone())
            }
            ExprDef::ListLit {
                element_type,
                elements,
            } => {
                let inferred_elem_ty = if elements.is_empty() {
                    element_type
                        .clone()
                        .unwrap_or(HirType::Primitive(PrimitiveType::Int))
                } else {
                    let first_ty = self.check_expr(&elements[0], scopes, ownership);
                    for elem in &elements[1..] {
                        let e_ty = self.check_expr(elem, scopes, ownership);
                        if !types_compatible(&first_ty, &e_ty) {
                            self.errors.push(TypeError::TypeMismatch {
                                expected: format!("{:?}", first_ty),
                                found: format!("{:?}", e_ty),
                                span: None,
                            });
                        }
                    }
                    first_ty
                };

                let elem_ty = if let Some(expected) = element_type {
                    self.check_type_exists(expected);
                    if !elements.is_empty() && !types_compatible(expected, &inferred_elem_ty) {
                        self.errors.push(TypeError::TypeMismatch {
                            expected: format!("{:?}", expected),
                            found: format!("{:?}", inferred_elem_ty),
                            span: None,
                        });
                    }
                    expected.clone()
                } else {
                    inferred_elem_ty
                };

                HirType::List(Box::new(elem_ty))
            }
            ExprDef::MapLit {
                key_type,
                value_type,
                entries,
            } => {
                let mut seen_keys = std::collections::HashSet::new();
                for (k, _) in entries {
                    let k_repr = match k {
                        ExprDef::LiteralText(t) => Some(t.clone()),
                        ExprDef::LiteralInt(i) => Some(i.to_string()),
                        ExprDef::LiteralBool(b) => Some(b.to_string()),
                        _ => None,
                    };
                    if let Some(key_str) = k_repr {
                        if !seen_keys.insert(key_str.clone()) {
                            self.errors.push(TypeError::DuplicateIdentifier {
                                name: format!("map key '{}'", key_str),
                                span: None,
                            });
                        }
                    }
                }

                let (inferred_k, inferred_v) = if entries.is_empty() {
                    (
                        key_type
                            .clone()
                            .unwrap_or(HirType::Primitive(PrimitiveType::Text)),
                        value_type
                            .clone()
                            .unwrap_or(HirType::Primitive(PrimitiveType::Int)),
                    )
                } else {
                    let first_k = self.check_expr(&entries[0].0, scopes, ownership);
                    let first_v = self.check_expr(&entries[0].1, scopes, ownership);
                    for (k, v) in &entries[1..] {
                        let k_ty = self.check_expr(k, scopes, ownership);
                        let v_ty = self.check_expr(v, scopes, ownership);
                        if !types_compatible(&first_k, &k_ty) {
                            self.errors.push(TypeError::TypeMismatch {
                                expected: format!("{:?}", first_k),
                                found: format!("{:?}", k_ty),
                                span: None,
                            });
                        }
                        if !types_compatible(&first_v, &v_ty) {
                            self.errors.push(TypeError::TypeMismatch {
                                expected: format!("{:?}", first_v),
                                found: format!("{:?}", v_ty),
                                span: None,
                            });
                        }
                    }
                    (first_k, first_v)
                };

                let final_k = if let Some(expected_k) = key_type {
                    self.check_type_exists(expected_k);
                    if !entries.is_empty() && !types_compatible(expected_k, &inferred_k) {
                        self.errors.push(TypeError::TypeMismatch {
                            expected: format!("{:?}", expected_k),
                            found: format!("{:?}", inferred_k),
                            span: None,
                        });
                    }
                    expected_k.clone()
                } else {
                    inferred_k
                };

                let final_v = if let Some(expected_v) = value_type {
                    self.check_type_exists(expected_v);
                    if !entries.is_empty() && !types_compatible(expected_v, &inferred_v) {
                        self.errors.push(TypeError::TypeMismatch {
                            expected: format!("{:?}", expected_v),
                            found: format!("{:?}", inferred_v),
                            span: None,
                        });
                    }
                    expected_v.clone()
                } else {
                    inferred_v
                };

                HirType::Map(Box::new(final_k), Box::new(final_v))
            }
            ExprDef::Index { target, index } => {
                let target_ty = self.check_expr(target, scopes, ownership);
                let index_ty = self.check_expr(index, scopes, ownership);

                match target_ty {
                    HirType::List(inner_ty) => {
                        if index_ty != HirType::Primitive(PrimitiveType::Int) {
                            self.errors.push(TypeError::TypeMismatch {
                                expected: "Int (index bound)".to_string(),
                                found: format!("{:?}", index_ty),
                                span: None,
                            });
                        }
                        *inner_ty
                    }
                    HirType::Map(k_ty, v_ty) => {
                        if !types_compatible(&k_ty, &index_ty) {
                            self.errors.push(TypeError::TypeMismatch {
                                expected: format!("{:?}", k_ty),
                                found: format!("{:?}", index_ty),
                                span: None,
                            });
                        }
                        HirType::Optional(v_ty)
                    }
                    other => {
                        self.errors.push(TypeError::TypeMismatch {
                            expected: "List or Map".to_string(),
                            found: format!("{:?}", other),
                            span: None,
                        });
                        HirType::Unknown("index_result".to_string())
                    }
                }
            }
        }
    }

    fn check_type_exists(&mut self, ty: &HirType) {
        match ty {
            HirType::Primitive(_) => {}
            HirType::Custom(name) => {
                let exists = self.table.schemas.contains_key(name)
                    || self.table.records.contains_key(name)
                    || self.table.choices.contains_key(name)
                    || self.table.errors.contains_key(name);
                if !exists {
                    self.errors.push(TypeError::UnknownType {
                        name: name.clone(),
                        span: None,
                    });
                }
            }
            HirType::Reference(inner, _) => {
                self.check_type_exists(inner);
            }
            HirType::Optional(inner) | HirType::List(inner) => {
                self.check_type_exists(inner);
            }
            HirType::Map(k, v) | HirType::Union(k, v) => {
                self.check_type_exists(k);
                self.check_type_exists(v);
            }
            HirType::Unknown(name) => {
                self.errors.push(TypeError::UnknownType {
                    name: name.clone(),
                    span: None,
                });
            }
        }
    }
}

fn types_compatible(expected: &HirType, found: &HirType) -> bool {
    if expected == found {
        return true;
    }
    match (expected, found) {
        (HirType::Reference(e_inner, e_mut), HirType::Reference(f_inner, f_mut)) => {
            (!e_mut || *f_mut) && types_compatible(e_inner, f_inner)
        }
        (HirType::Union(a, b), other) => types_compatible(a, other) || types_compatible(b, other),
        (HirType::Optional(inner), other) => {
            other == &HirType::Primitive(PrimitiveType::Void) || types_compatible(inner, other)
        }
        _ => false,
    }
}

pub fn check_types(table: &SymbolTable) -> Vec<TypeError> {
    TypeChecker::new(table).check_all()
}
