use cranelift::codegen::ir::MemFlagsData;
use cranelift::prelude::*;
use cranelift_jit::{JITBuilder, JITModule};
use cranelift_module::{FuncId, Linkage, Module};
use sajimora_hir::{
    BinaryOp, BlockDef, ExprDef, FunctionDef, HirType, PrimitiveType, RecordDef, StartDeclDef,
    StmtDef, SymbolTable,
};
use std::collections::HashMap;
use std::sync::atomic::{AtomicBool, Ordering};

/// Static flag to control whether bounds panic performs process abort (exit code 134)
/// or standard Rust panic (for test assertion and service request isolation).
static PANIC_ABORT: AtomicBool = AtomicBool::new(false);

pub fn set_panic_abort(abort: bool) {
    PANIC_ABORT.store(abort, Ordering::SeqCst);
}

pub fn is_panic_abort() -> bool {
    PANIC_ABORT.load(Ordering::SeqCst)
}

/// Dynamic single-owner List runtime representation.
#[repr(C)]
#[derive(Debug)]
pub struct SjmList {
    pub ptr: *mut i64,
    pub len: i64,
    pub cap: i64,
}

#[no_mangle]
pub unsafe extern "C" fn sjm_list_new(cap: i64) -> *mut SjmList {
    let capacity = if cap <= 0 { 4 } else { cap as usize };
    let mut vec: Vec<i64> = Vec::with_capacity(capacity);
    let ptr = vec.as_mut_ptr();
    let len = vec.len() as i64;
    let cap = vec.capacity() as i64;
    std::mem::forget(vec);
    let boxed = Box::new(SjmList { ptr, len, cap });
    Box::into_raw(boxed)
}

#[no_mangle]
pub unsafe extern "C" fn sjm_list_push(list: *mut SjmList, val: i64) {
    if list.is_null() {
        return;
    }
    let s = &mut *list;
    let mut vec = Vec::from_raw_parts(s.ptr, s.len as usize, s.cap as usize);
    vec.push(val);
    s.ptr = vec.as_mut_ptr();
    s.len = vec.len() as i64;
    s.cap = vec.capacity() as i64;
    std::mem::forget(vec);
}

#[no_mangle]
pub unsafe extern "C" fn sjm_list_len(list: *const SjmList) -> i64 {
    if list.is_null() {
        return 0;
    }
    (*list).len
}

thread_local! {
    static PANIC_OCCURRED: std::cell::Cell<bool> = std::cell::Cell::new(false);
}

pub fn has_panic_occurred() -> bool {
    PANIC_OCCURRED.with(|p| p.get())
}

pub fn reset_panic_occurred() {
    PANIC_OCCURRED.with(|p| p.set(false));
}

#[no_mangle]
pub unsafe extern "C" fn sjm_list_get(list: *const SjmList, idx: i64) -> i64 {
    if list.is_null() {
        sjm_runtime_bounds_panic(idx, 0);
        return 0;
    }
    let len = (*list).len;
    if idx < 0 || idx >= len {
        sjm_runtime_bounds_panic(idx, len);
        return 0;
    }
    *(*list).ptr.add(idx as usize)
}

fn sjm_list_from_vec(mut values: Vec<i64>) -> *mut SjmList {
    if values.is_empty() {
        values.push(0);
    }
    let ptr = values.as_mut_ptr();
    let len = values.len() as i64;
    let cap = values.capacity() as i64;
    std::mem::forget(values);
    Box::into_raw(Box::new(SjmList { ptr, len, cap }))
}

unsafe fn sjm_list_to_bytes(list: *const SjmList, stop_at_nul: bool) -> Vec<u8> {
    if list.is_null() {
        return Vec::new();
    }
    let len = (*list).len;
    let data = (*list).ptr;
    let mut out = Vec::with_capacity(len.max(0) as usize);
    for i in 0..len {
        let v = *data.add(i as usize);
        if stop_at_nul && v == 0 {
            break;
        }
        out.push((v & 0xFF) as u8);
    }
    out
}

/// Host runtime extension: dynamic byte buffer built on the List runtime.
#[no_mangle]
pub extern "C" fn host_buf_new() -> *mut SjmList {
    unsafe { sjm_list_new(4) }
}

#[no_mangle]
pub extern "C" fn host_buf_push(list: *mut SjmList, val: i64) -> *mut SjmList {
    unsafe { sjm_list_push(list, val) };
    list
}

#[no_mangle]
pub extern "C" fn host_buf_len(list: *const SjmList) -> i64 {
    unsafe { sjm_list_len(list) }
}

#[no_mangle]
pub extern "C" fn host_buf_get(list: *const SjmList, idx: i64) -> i64 {
    if list.is_null() {
        return 0;
    }
    unsafe {
        let len = (*list).len;
        if idx < 0 || idx >= len {
            return 0;
        }
        *(*list).ptr.add(idx as usize)
    }
}

#[no_mangle]
pub extern "C" fn host_buf_set(list: *mut SjmList, idx: i64, val: i64) -> i64 {
    if list.is_null() {
        return 1;
    }
    unsafe {
        let len = (*list).len;
        if idx < 0 || idx >= len {
            return 1;
        }
        *(*list).ptr.add(idx as usize) = val;
    }
    0
}

/// Read a file into `[status, byte0, byte1, ...]`. status 0 = success, 1 = error.
#[no_mangle]
pub extern "C" fn host_read_file(path: *const SjmList) -> *mut SjmList {
    let path_bytes = unsafe { sjm_list_to_bytes(path, true) };
    let path_str = String::from_utf8_lossy(&path_bytes);
    match std::fs::read(path_str.as_ref()) {
        Ok(data) => {
            let mut values = Vec::with_capacity(data.len() + 1);
            values.push(0);
            for b in data {
                values.push(b as i64);
            }
            sjm_list_from_vec(values)
        }
        Err(_) => sjm_list_from_vec(vec![1]),
    }
}

/// Write bytes from a List<Int> (low byte of each element). 0 = success, 1 = error.
#[no_mangle]
pub extern "C" fn host_write_file(path: *const SjmList, data: *const SjmList) -> i64 {
    let path_bytes = unsafe { sjm_list_to_bytes(path, true) };
    let payload = unsafe { sjm_list_to_bytes(data, false) };
    let path_str = String::from_utf8_lossy(&path_bytes);
    match std::fs::write(path_str.as_ref(), payload) {
        Ok(()) => 0,
        Err(_) => 1,
    }
}

#[no_mangle]
pub unsafe extern "C" fn sjm_record_new(num_fields: i64) -> *mut i64 {
    let count = if num_fields <= 0 {
        1
    } else {
        num_fields as usize
    };
    let mut vec = vec![0i64; count];
    let ptr = vec.as_mut_ptr();
    std::mem::forget(vec);
    ptr
}

#[no_mangle]
pub extern "C" fn sjm_runtime_bounds_panic(idx: i64, len: i64) {
    eprintln!(
        "FATAL RUNTIME PANIC [E303]: List index {} out of bounds for length {}.",
        idx, len
    );
    PANIC_OCCURRED.with(|p| p.set(true));
    if PANIC_ABORT.load(Ordering::SeqCst) {
        std::process::exit(134);
    }
}

#[no_mangle]
pub extern "C" fn sjm_print_int(val: i64) {
    println!("{}", val);
}

#[no_mangle]
pub extern "C" fn sjm_print_bool(val: i64) {
    println!("{}", val != 0);
}

/// Standalone Cranelift compiler generating native machine code for GPL standalone targets.
pub struct StandaloneCompiler {
    pub module: JITModule,
    pub func_ids: HashMap<String, FuncId>,
    pub records: HashMap<String, RecordDef>,
}

impl StandaloneCompiler {
    pub fn new() -> Result<Self, String> {
        let mut builder = JITBuilder::new(cranelift_module::default_libcall_names())
            .map_err(|e| format!("Failed to create JITBuilder: {}", e))?;

        // Expose standalone runtime symbols to Cranelift JIT
        builder.symbol("sjm_list_new", sjm_list_new as *const u8);
        builder.symbol("sjm_list_push", sjm_list_push as *const u8);
        builder.symbol("sjm_list_len", sjm_list_len as *const u8);
        builder.symbol("sjm_list_get", sjm_list_get as *const u8);
        builder.symbol("sjm_record_new", sjm_record_new as *const u8);
        builder.symbol(
            "sjm_runtime_bounds_panic",
            sjm_runtime_bounds_panic as *const u8,
        );
        builder.symbol("sjm_print_int", sjm_print_int as *const u8);
        builder.symbol("sjm_print_bool", sjm_print_bool as *const u8);
        builder.symbol("host_buf_new", host_buf_new as *const u8);
        builder.symbol("host_buf_push", host_buf_push as *const u8);
        builder.symbol("host_buf_len", host_buf_len as *const u8);
        builder.symbol("host_buf_get", host_buf_get as *const u8);
        builder.symbol("host_buf_set", host_buf_set as *const u8);
        builder.symbol("host_read_file", host_read_file as *const u8);
        builder.symbol("host_write_file", host_write_file as *const u8);

        let mut module = JITModule::new(builder);
        let mut func_ids = HashMap::new();

        let ptr_ty = module.target_config().pointer_type();

        // Pre-declare runtime imports
        {
            let mut sig = module.make_signature();
            sig.params.push(AbiParam::new(types::I64));
            sig.returns.push(AbiParam::new(ptr_ty));
            let f = module
                .declare_function("sjm_list_new", Linkage::Import, &sig)
                .map_err(|e| e.to_string())?;
            func_ids.insert("sjm_list_new".to_string(), f);
        }
        {
            let mut sig = module.make_signature();
            sig.params.push(AbiParam::new(types::I64));
            sig.returns.push(AbiParam::new(ptr_ty));
            let f = module
                .declare_function("sjm_record_new", Linkage::Import, &sig)
                .map_err(|e| e.to_string())?;
            func_ids.insert("sjm_record_new".to_string(), f);
        }
        {
            let mut sig = module.make_signature();
            sig.params.push(AbiParam::new(ptr_ty));
            sig.params.push(AbiParam::new(types::I64));
            let f = module
                .declare_function("sjm_list_push", Linkage::Import, &sig)
                .map_err(|e| e.to_string())?;
            func_ids.insert("sjm_list_push".to_string(), f);
        }
        {
            let mut sig = module.make_signature();
            sig.params.push(AbiParam::new(ptr_ty));
            sig.returns.push(AbiParam::new(types::I64));
            let f = module
                .declare_function("sjm_list_len", Linkage::Import, &sig)
                .map_err(|e| e.to_string())?;
            func_ids.insert("sjm_list_len".to_string(), f);
        }
        {
            let mut sig = module.make_signature();
            sig.params.push(AbiParam::new(ptr_ty));
            sig.params.push(AbiParam::new(types::I64));
            sig.returns.push(AbiParam::new(types::I64));
            let f = module
                .declare_function("sjm_list_get", Linkage::Import, &sig)
                .map_err(|e| e.to_string())?;
            func_ids.insert("sjm_list_get".to_string(), f);
        }

        {
            let mut sig = module.make_signature();
            sig.returns.push(AbiParam::new(ptr_ty));
            let f = module
                .declare_function("host_buf_new", Linkage::Import, &sig)
                .map_err(|e| e.to_string())?;
            func_ids.insert("host_buf_new".to_string(), f);
        }
        {
            let mut sig = module.make_signature();
            sig.params.push(AbiParam::new(ptr_ty));
            sig.params.push(AbiParam::new(types::I64));
            sig.returns.push(AbiParam::new(ptr_ty));
            let f = module
                .declare_function("host_buf_push", Linkage::Import, &sig)
                .map_err(|e| e.to_string())?;
            func_ids.insert("host_buf_push".to_string(), f);
        }
        {
            let mut sig = module.make_signature();
            sig.params.push(AbiParam::new(ptr_ty));
            sig.returns.push(AbiParam::new(types::I64));
            let f = module
                .declare_function("host_buf_len", Linkage::Import, &sig)
                .map_err(|e| e.to_string())?;
            func_ids.insert("host_buf_len".to_string(), f);
        }
        {
            let mut sig = module.make_signature();
            sig.params.push(AbiParam::new(ptr_ty));
            sig.params.push(AbiParam::new(types::I64));
            sig.returns.push(AbiParam::new(types::I64));
            let f = module
                .declare_function("host_buf_get", Linkage::Import, &sig)
                .map_err(|e| e.to_string())?;
            func_ids.insert("host_buf_get".to_string(), f);
        }
        {
            let mut sig = module.make_signature();
            sig.params.push(AbiParam::new(ptr_ty));
            sig.params.push(AbiParam::new(types::I64));
            sig.params.push(AbiParam::new(types::I64));
            sig.returns.push(AbiParam::new(types::I64));
            let f = module
                .declare_function("host_buf_set", Linkage::Import, &sig)
                .map_err(|e| e.to_string())?;
            func_ids.insert("host_buf_set".to_string(), f);
        }
        {
            let mut sig = module.make_signature();
            sig.params.push(AbiParam::new(ptr_ty));
            sig.returns.push(AbiParam::new(ptr_ty));
            let f = module
                .declare_function("host_read_file", Linkage::Import, &sig)
                .map_err(|e| e.to_string())?;
            func_ids.insert("host_read_file".to_string(), f);
        }
        {
            let mut sig = module.make_signature();
            sig.params.push(AbiParam::new(ptr_ty));
            sig.params.push(AbiParam::new(ptr_ty));
            sig.returns.push(AbiParam::new(types::I64));
            let f = module
                .declare_function("host_write_file", Linkage::Import, &sig)
                .map_err(|e| e.to_string())?;
            func_ids.insert("host_write_file".to_string(), f);
        }

        Ok(Self {
            module,
            func_ids,
            records: HashMap::new(),
        })
    }

    /// Translates Sajimora HIR type to Cranelift AbiParam
    fn to_cranelift_type(ptr_ty: Type, ty: &HirType) -> Option<Type> {
        match ty {
            HirType::Primitive(p) => match p {
                PrimitiveType::Int => Some(types::I64),
                PrimitiveType::Float => Some(types::F64),
                PrimitiveType::Boolean => Some(types::I64),
                PrimitiveType::Void => None,
                PrimitiveType::Text
                | PrimitiveType::Email
                | PrimitiveType::UUID
                | PrimitiveType::Timestamp => Some(ptr_ty),
            },
            HirType::List(_) | HirType::Map(_, _) | HirType::Reference(_, _) => Some(ptr_ty),
            _ => Some(types::I64),
        }
    }

    /// Compiles all top-level functions and startup block in a SymbolTable.
    pub fn compile_symbol_table(&mut self, table: &SymbolTable) -> Result<(), String> {
        self.records = table.records.clone();
        let ptr_ty = self.module.target_config().pointer_type();

        // Step 1: Pre-declare all function signatures
        for (name, func) in &table.functions {
            let mut sig = self.module.make_signature();
            for (_, p_ty) in &func.params {
                if let Some(cl_ty) = Self::to_cranelift_type(ptr_ty, p_ty) {
                    sig.params.push(AbiParam::new(cl_ty));
                }
            }
            if let Some(ret_ty) = Self::to_cranelift_type(ptr_ty, &func.return_type) {
                sig.returns.push(AbiParam::new(ret_ty));
            }

            let func_id = self
                .module
                .declare_function(name, Linkage::Export, &sig)
                .map_err(|e| format!("Failed to declare function '{}': {}", name, e))?;
            self.func_ids.insert(name.clone(), func_id);
        }

        // Declare startup function if present
        if let Some(ref startup) = table.startup {
            let mut sig = self.module.make_signature();
            if let Some(ret_ty) = Self::to_cranelift_type(ptr_ty, &startup.return_type) {
                sig.returns.push(AbiParam::new(ret_ty));
            } else {
                sig.returns.push(AbiParam::new(types::I64)); // default 0 exit code
            }

            let func_id = self
                .module
                .declare_function("sjm_startup", Linkage::Export, &sig)
                .map_err(|e| format!("Failed to declare sjm_startup: {}", e))?;
            self.func_ids.insert("sjm_startup".to_string(), func_id);
        }

        // Step 2: Define each function body
        for (name, func) in &table.functions {
            if func.body.is_some() {
                self.compile_function(name, func)?;
            }
        }

        // Define startup function body if present
        if let Some(ref startup) = table.startup {
            self.compile_startup(startup)?;
        }

        // Finalize all JIT definitions
        self.module
            .finalize_definitions()
            .map_err(|e| format!("JIT finalize error: {}", e))?;

        Ok(())
    }

    /// Compiles a single FunctionDef
    pub fn compile_function(&mut self, name: &str, func: &FunctionDef) -> Result<FuncId, String> {
        let ptr_ty = self.module.target_config().pointer_type();
        let func_id = *self
            .func_ids
            .get(name)
            .ok_or_else(|| format!("Function '{}' not declared", name))?;

        let mut ctx = self.module.make_context();
        for (_, p_ty) in &func.params {
            if let Some(cl_ty) = Self::to_cranelift_type(ptr_ty, p_ty) {
                ctx.func.signature.params.push(AbiParam::new(cl_ty));
            }
        }
        if let Some(ret_ty) = Self::to_cranelift_type(ptr_ty, &func.return_type) {
            ctx.func.signature.returns.push(AbiParam::new(ret_ty));
        }

        let mut func_ctx = FunctionBuilderContext::new();
        let mut builder = FunctionBuilder::new(&mut ctx.func, &mut func_ctx);

        let entry_block = builder.create_block();
        builder.append_block_params_for_function_params(entry_block);
        builder.switch_to_block(entry_block);
        builder.seal_block(entry_block);

        let mut var_map: HashMap<String, (Variable, Type)> = HashMap::new();
        let mut var_custom_types = HashMap::new();

        // Map function parameters to Cranelift variables
        for (i, (p_name, p_ty)) in func.params.iter().enumerate() {
            if let Some(cl_ty) = Self::to_cranelift_type(ptr_ty, p_ty) {
                let var = builder.declare_var(cl_ty);
                let arg_val = builder.block_params(entry_block)[i];
                builder.def_var(var, arg_val);
                var_map.insert(p_name.clone(), (var, cl_ty));
                if let HirType::Custom(rec_name) = p_ty {
                    var_custom_types.insert(p_name.clone(), rec_name.clone());
                }
            }
        }

        let mut compiler_ctx = FunctionCompileCtx {
            var_map,
            var_custom_types,
            loop_stack: Vec::new(),
            is_terminated: false,
            records: &self.records,
        };

        if let Some(ref body) = func.body {
            Self::compile_block_helper(
                &mut self.module,
                &self.func_ids,
                ptr_ty,
                &mut builder,
                &mut compiler_ctx,
                body,
            )?;
        }

        // Implicit default return if not terminated
        if !compiler_ctx.is_terminated {
            if builder.func.signature.returns.is_empty() {
                builder.ins().return_(&[]);
            } else {
                let default_ret = builder.ins().iconst(types::I64, 0);
                builder.ins().return_(&[default_ret]);
            }
        }

        builder.finalize(self.module.target_config());

        self.module
            .define_function(func_id, &mut ctx)
            .map_err(|e| format!("Failed to define function '{}': {}", name, e))?;

        self.module.clear_context(&mut ctx);
        Ok(func_id)
    }

    /// Compiles the standalone application startup block
    pub fn compile_startup(&mut self, startup: &StartDeclDef) -> Result<FuncId, String> {
        let ptr_ty = self.module.target_config().pointer_type();
        let func_id = *self
            .func_ids
            .get("sjm_startup")
            .ok_or_else(|| "sjm_startup not declared".to_string())?;

        let mut ctx = self.module.make_context();
        ctx.func.signature.returns.push(AbiParam::new(types::I64));

        let mut func_ctx = FunctionBuilderContext::new();
        let mut builder = FunctionBuilder::new(&mut ctx.func, &mut func_ctx);

        let entry_block = builder.create_block();
        builder.append_block_params_for_function_params(entry_block);
        builder.switch_to_block(entry_block);
        builder.seal_block(entry_block);

        let mut compiler_ctx = FunctionCompileCtx {
            var_map: HashMap::new(),
            var_custom_types: HashMap::new(),
            loop_stack: Vec::new(),
            is_terminated: false,
            records: &self.records,
        };

        if let Some(ref body) = startup.body {
            Self::compile_block_helper(
                &mut self.module,
                &self.func_ids,
                ptr_ty,
                &mut builder,
                &mut compiler_ctx,
                body,
            )?;
        }

        if !compiler_ctx.is_terminated {
            let zero = builder.ins().iconst(types::I64, 0);
            builder.ins().return_(&[zero]);
        }

        builder.finalize(self.module.target_config());

        self.module
            .define_function(func_id, &mut ctx)
            .map_err(|e| format!("Failed to define sjm_startup: {}", e))?;

        self.module.clear_context(&mut ctx);
        Ok(func_id)
    }

    fn compile_block_helper(
        module: &mut JITModule,
        func_ids: &HashMap<String, FuncId>,
        ptr_ty: Type,
        builder: &mut FunctionBuilder,
        ctx: &mut FunctionCompileCtx,
        block: &BlockDef,
    ) -> Result<(), String> {
        for stmt in &block.stmts {
            if ctx.is_terminated {
                break;
            }
            Self::compile_stmt_helper(module, func_ids, ptr_ty, builder, ctx, stmt)?;
        }
        Ok(())
    }

    fn compile_stmt_helper(
        module: &mut JITModule,
        func_ids: &HashMap<String, FuncId>,
        ptr_ty: Type,
        builder: &mut FunctionBuilder,
        ctx: &mut FunctionCompileCtx,
        stmt: &StmtDef,
    ) -> Result<(), String> {
        match stmt {
            StmtDef::Let {
                name,
                is_mutable: _,
                ty,
                init,
            } => {
                let init_val =
                    Self::compile_expr_helper(module, func_ids, ptr_ty, builder, ctx, init)?;
                let cl_ty = if let Some(t) = ty {
                    Self::to_cranelift_type(ptr_ty, t).unwrap_or(types::I64)
                } else {
                    builder.func.dfg.value_type(init_val)
                };

                let var = builder.declare_var(cl_ty);
                builder.def_var(var, init_val);
                ctx.var_map.insert(name.clone(), (var, cl_ty));

                if let Some(HirType::Custom(rec_name)) = ty {
                    ctx.var_custom_types.insert(name.clone(), rec_name.clone());
                } else if let ExprDef::RecordInit { record_name, .. } = init {
                    ctx.var_custom_types
                        .insert(name.clone(), record_name.clone());
                }
            }
            StmtDef::Assign { target, expr } => {
                let val = Self::compile_expr_helper(module, func_ids, ptr_ty, builder, ctx, expr)?;
                if let Some((var, _)) = ctx.var_map.get(target) {
                    builder.def_var(*var, val);
                } else {
                    return Err(format!("Undefined variable in assignment: '{}'", target));
                }
            }
            StmtDef::Return { expr } => {
                if let Some(e) = expr {
                    let val = Self::compile_expr_helper(module, func_ids, ptr_ty, builder, ctx, e)?;
                    builder.ins().return_(&[val]);
                } else {
                    builder.ins().return_(&[]);
                }
                ctx.is_terminated = true;
            }
            StmtDef::If {
                condition,
                then_block,
                otherwise_block,
            } => {
                let cond_val =
                    Self::compile_expr_helper(module, func_ids, ptr_ty, builder, ctx, condition)?;
                let cond_ty = builder.func.dfg.value_type(cond_val);
                let zero = builder.ins().iconst(cond_ty, 0);
                let is_true = builder.ins().icmp(IntCC::NotEqual, cond_val, zero);

                let then_b = builder.create_block();
                let else_b = builder.create_block();
                let merge_b = builder.create_block();

                builder.ins().brif(is_true, then_b, &[], else_b, &[]);

                // Compile then_block
                builder.switch_to_block(then_b);
                builder.seal_block(then_b);
                let prev_term = ctx.is_terminated;
                ctx.is_terminated = false;
                Self::compile_block_helper(module, func_ids, ptr_ty, builder, ctx, then_block)?;
                let then_term = ctx.is_terminated;
                if !then_term {
                    builder.ins().jump(merge_b, &[]);
                }

                // Compile otherwise_block
                builder.switch_to_block(else_b);
                builder.seal_block(else_b);
                ctx.is_terminated = false;
                if let Some(ref oth) = otherwise_block {
                    Self::compile_block_helper(module, func_ids, ptr_ty, builder, ctx, oth)?;
                }
                let else_term = ctx.is_terminated;
                if !else_term {
                    builder.ins().jump(merge_b, &[]);
                }

                if then_term && else_term {
                    ctx.is_terminated = true;
                } else {
                    builder.switch_to_block(merge_b);
                    builder.seal_block(merge_b);
                    ctx.is_terminated = prev_term;
                }
            }
            StmtDef::ForRange {
                index,
                start,
                end,
                body,
            } => {
                let start_val =
                    Self::compile_expr_helper(module, func_ids, ptr_ty, builder, ctx, start)?;
                let end_val =
                    Self::compile_expr_helper(module, func_ids, ptr_ty, builder, ctx, end)?;

                let idx_var = builder.declare_var(types::I64);
                builder.def_var(idx_var, start_val);
                ctx.var_map.insert(index.clone(), (idx_var, types::I64));

                let header_b = builder.create_block();
                let body_b = builder.create_block();
                let step_b = builder.create_block();
                let exit_b = builder.create_block();

                builder.ins().jump(header_b, &[]);

                // Header block: index < end
                builder.switch_to_block(header_b);
                let curr_idx = builder.use_var(idx_var);
                let cmp = builder.ins().icmp(IntCC::SignedLessThan, curr_idx, end_val);
                builder.ins().brif(cmp, body_b, &[], exit_b, &[]);

                // Body block
                builder.switch_to_block(body_b);
                builder.seal_block(body_b);
                ctx.loop_stack.push((step_b, exit_b));
                let prev_term = ctx.is_terminated;
                ctx.is_terminated = false;

                Self::compile_block_helper(module, func_ids, ptr_ty, builder, ctx, body)?;
                if !ctx.is_terminated {
                    builder.ins().jump(step_b, &[]);
                }
                ctx.loop_stack.pop();
                ctx.is_terminated = prev_term;

                // Step block: index += 1
                builder.switch_to_block(step_b);
                builder.seal_block(step_b);
                let c_idx = builder.use_var(idx_var);
                let next_idx = builder.ins().iadd_imm_s(c_idx, 1);
                builder.def_var(idx_var, next_idx);
                builder.ins().jump(header_b, &[]);

                builder.seal_block(header_b);

                // Exit block
                builder.switch_to_block(exit_b);
                builder.seal_block(exit_b);
            }
            StmtDef::ForIn {
                item,
                collection,
                body,
            } => {
                let list_val =
                    Self::compile_expr_helper(module, func_ids, ptr_ty, builder, ctx, collection)?;

                // Call sjm_list_len(list)
                let callee_len = *func_ids.get("sjm_list_len").unwrap();
                let local_len = module.declare_func_in_func(callee_len, builder.func);
                let call_len = builder.ins().call(local_len, &[list_val]);
                let len_val = builder.inst_results(call_len)[0];

                let idx_var = builder.declare_var(types::I64);
                let zero = builder.ins().iconst(types::I64, 0);
                builder.def_var(idx_var, zero);

                let item_var = builder.declare_var(types::I64);
                ctx.var_map.insert(item.clone(), (item_var, types::I64));

                let header_b = builder.create_block();
                let body_b = builder.create_block();
                let step_b = builder.create_block();
                let exit_b = builder.create_block();

                builder.ins().jump(header_b, &[]);

                // Header: idx < len
                builder.switch_to_block(header_b);
                let curr_idx = builder.use_var(idx_var);
                let cmp = builder.ins().icmp(IntCC::SignedLessThan, curr_idx, len_val);
                builder.ins().brif(cmp, body_b, &[], exit_b, &[]);

                // Body: item = sjm_list_get(list, idx)
                builder.switch_to_block(body_b);
                builder.seal_block(body_b);

                let callee_get = *func_ids.get("sjm_list_get").unwrap();
                let local_get = module.declare_func_in_func(callee_get, builder.func);
                let call_get = builder.ins().call(local_get, &[list_val, curr_idx]);
                let item_val_loaded = builder.inst_results(call_get)[0];
                builder.def_var(item_var, item_val_loaded);

                ctx.loop_stack.push((step_b, exit_b));
                let prev_term = ctx.is_terminated;
                ctx.is_terminated = false;

                Self::compile_block_helper(module, func_ids, ptr_ty, builder, ctx, body)?;
                if !ctx.is_terminated {
                    builder.ins().jump(step_b, &[]);
                }
                ctx.loop_stack.pop();
                ctx.is_terminated = prev_term;

                // Step: idx += 1
                builder.switch_to_block(step_b);
                builder.seal_block(step_b);
                let c_idx = builder.use_var(idx_var);
                let next_idx = builder.ins().iadd_imm_s(c_idx, 1);
                builder.def_var(idx_var, next_idx);
                builder.ins().jump(header_b, &[]);

                builder.seal_block(header_b);

                // Exit block
                builder.switch_to_block(exit_b);
                builder.seal_block(exit_b);
            }
            StmtDef::Break => {
                if let Some((_, exit_b)) = ctx.loop_stack.last() {
                    builder.ins().jump(*exit_b, &[]);
                    ctx.is_terminated = true;
                } else {
                    return Err("break outside of loop".to_string());
                }
            }
            StmtDef::Continue => {
                if let Some((step_b, _)) = ctx.loop_stack.last() {
                    builder.ins().jump(*step_b, &[]);
                    ctx.is_terminated = true;
                } else {
                    return Err("continue outside of loop".to_string());
                }
            }
            StmtDef::Expr(e) => {
                let _ = Self::compile_expr_helper(module, func_ids, ptr_ty, builder, ctx, e)?;
            }
            StmtDef::Block(b) => {
                Self::compile_block_helper(module, func_ids, ptr_ty, builder, ctx, b)?;
            }
        }
        Ok(())
    }

    fn compile_expr_helper(
        module: &mut JITModule,
        func_ids: &HashMap<String, FuncId>,
        ptr_ty: Type,
        builder: &mut FunctionBuilder,
        ctx: &mut FunctionCompileCtx,
        expr: &ExprDef,
    ) -> Result<Value, String> {
        match expr {
            ExprDef::LiteralInt(n) => Ok(builder.ins().iconst(types::I64, *n)),
            ExprDef::LiteralBool(b) => Ok(builder.ins().iconst(types::I64, if *b { 1 } else { 0 })),
            ExprDef::LiteralFloat(f) => {
                let val: f64 = f.parse().unwrap_or(0.0);
                Ok(builder.ins().f64const(val))
            }
            ExprDef::LiteralText(_) => {
                // Return null pointer placeholder for text literals
                Ok(builder.ins().iconst(ptr_ty, 0))
            }
            ExprDef::LiteralNull => Ok(builder.ins().iconst(ptr_ty, 0)),
            ExprDef::Var(name) => {
                if let Some((var, _)) = ctx.var_map.get(name) {
                    Ok(builder.use_var(*var))
                } else {
                    Err(format!("Undefined variable '{}'", name))
                }
            }
            ExprDef::Binary { op, left, right } => {
                let lhs = Self::compile_expr_helper(module, func_ids, ptr_ty, builder, ctx, left)?;
                let rhs = Self::compile_expr_helper(module, func_ids, ptr_ty, builder, ctx, right)?;
                let ty = builder.func.dfg.value_type(lhs);

                if ty == types::F64 {
                    match op {
                        BinaryOp::Add => Ok(builder.ins().fadd(lhs, rhs)),
                        BinaryOp::Sub => Ok(builder.ins().fsub(lhs, rhs)),
                        BinaryOp::Mul => Ok(builder.ins().fmul(lhs, rhs)),
                        BinaryOp::Div => Ok(builder.ins().fdiv(lhs, rhs)),
                        BinaryOp::Eq => Ok(builder.ins().fcmp(FloatCC::Equal, lhs, rhs)),
                        BinaryOp::NotEq => Ok(builder.ins().fcmp(FloatCC::NotEqual, lhs, rhs)),
                        BinaryOp::Lt => Ok(builder.ins().fcmp(FloatCC::LessThan, lhs, rhs)),
                        BinaryOp::LtEq => {
                            Ok(builder.ins().fcmp(FloatCC::LessThanOrEqual, lhs, rhs))
                        }
                        BinaryOp::Gt => Ok(builder.ins().fcmp(FloatCC::GreaterThan, lhs, rhs)),
                        BinaryOp::GtEq => {
                            Ok(builder.ins().fcmp(FloatCC::GreaterThanOrEqual, lhs, rhs))
                        }
                        _ => Err(format!("Unsupported float binary operation: {:?}", op)),
                    }
                } else {
                    match op {
                        BinaryOp::Add => Ok(builder.ins().iadd(lhs, rhs)),
                        BinaryOp::Sub => Ok(builder.ins().isub(lhs, rhs)),
                        BinaryOp::Mul => Ok(builder.ins().imul(lhs, rhs)),
                        BinaryOp::Div => Ok(builder.ins().sdiv(lhs, rhs)),
                        BinaryOp::Eq => {
                            let cmp = builder.ins().icmp(IntCC::Equal, lhs, rhs);
                            Ok(builder.ins().uextend(types::I64, cmp))
                        }
                        BinaryOp::NotEq => {
                            let cmp = builder.ins().icmp(IntCC::NotEqual, lhs, rhs);
                            Ok(builder.ins().uextend(types::I64, cmp))
                        }
                        BinaryOp::Lt => {
                            let cmp = builder.ins().icmp(IntCC::SignedLessThan, lhs, rhs);
                            Ok(builder.ins().uextend(types::I64, cmp))
                        }
                        BinaryOp::LtEq => {
                            let cmp = builder.ins().icmp(IntCC::SignedLessThanOrEqual, lhs, rhs);
                            Ok(builder.ins().uextend(types::I64, cmp))
                        }
                        BinaryOp::Gt => {
                            let cmp = builder.ins().icmp(IntCC::SignedGreaterThan, lhs, rhs);
                            Ok(builder.ins().uextend(types::I64, cmp))
                        }
                        BinaryOp::GtEq => {
                            let cmp = builder.ins().icmp(IntCC::SignedGreaterThanOrEqual, lhs, rhs);
                            Ok(builder.ins().uextend(types::I64, cmp))
                        }
                        BinaryOp::And => Ok(builder.ins().band(lhs, rhs)),
                        BinaryOp::Or => Ok(builder.ins().bor(lhs, rhs)),
                    }
                }
            }
            ExprDef::Call { func, args } => {
                let mut arg_vals = Vec::new();
                for a in args {
                    arg_vals.push(Self::compile_expr_helper(
                        module, func_ids, ptr_ty, builder, ctx, a,
                    )?);
                }

                if let Some(func_id) = func_ids.get(func) {
                    let local_callee = module.declare_func_in_func(*func_id, builder.func);
                    let call_inst = builder.ins().call(local_callee, &arg_vals);
                    let res = builder.inst_results(call_inst);
                    if res.is_empty() {
                        Ok(builder.ins().iconst(types::I64, 0))
                    } else {
                        Ok(res[0])
                    }
                } else {
                    Err(format!("Undefined function '{}'", func))
                }
            }
            ExprDef::ListLit { elements, .. } => {
                // Call sjm_list_new(capacity)
                let callee_new = *func_ids.get("sjm_list_new").unwrap();
                let local_new = module.declare_func_in_func(callee_new, builder.func);
                let cap_val = builder.ins().iconst(types::I64, elements.len() as i64);
                let call_new = builder.ins().call(local_new, &[cap_val]);
                let list_ptr = builder.inst_results(call_new)[0];

                let callee_push = *func_ids.get("sjm_list_push").unwrap();
                let local_push = module.declare_func_in_func(callee_push, builder.func);

                for elem in elements {
                    let elem_val =
                        Self::compile_expr_helper(module, func_ids, ptr_ty, builder, ctx, elem)?;
                    builder.ins().call(local_push, &[list_ptr, elem_val]);
                }

                Ok(list_ptr)
            }
            ExprDef::Index { target, index } => {
                // M5 Mandatory Requirement: List bounds safety check
                let list_val =
                    Self::compile_expr_helper(module, func_ids, ptr_ty, builder, ctx, target)?;
                let idx_val =
                    Self::compile_expr_helper(module, func_ids, ptr_ty, builder, ctx, index)?;

                // Call sjm_list_get(list, index) which checks bounds at runtime
                // and panics with [E303] if violated
                let callee_get = *func_ids.get("sjm_list_get").unwrap();
                let local_get = module.declare_func_in_func(callee_get, builder.func);

                let call_get = builder.ins().call(local_get, &[list_val, idx_val]);
                Ok(builder.inst_results(call_get)[0])
            }
            ExprDef::Borrow { target, .. } => {
                if let Some((var, _)) = ctx.var_map.get(target) {
                    Ok(builder.use_var(*var))
                } else {
                    Err(format!("Undefined borrow variable '{}'", target))
                }
            }
            ExprDef::RecordInit {
                record_name,
                fields,
            } => {
                let total_fields = if let Some(rec) = ctx.records.get(record_name) {
                    rec.fields.len()
                } else {
                    fields.len()
                };

                let callee_rec = *func_ids.get("sjm_record_new").unwrap();
                let local_rec = module.declare_func_in_func(callee_rec, builder.func);
                let count_val = builder.ins().iconst(types::I64, total_fields as i64);
                let call_inst = builder.ins().call(local_rec, &[count_val]);
                let rec_ptr = builder.inst_results(call_inst)[0];

                for (idx, (fname, fexpr)) in fields.iter().enumerate() {
                    let field_idx = if let Some(rec) = ctx.records.get(record_name) {
                        rec.fields
                            .iter()
                            .position(|f| f.name == *fname)
                            .unwrap_or(idx)
                    } else {
                        idx
                    };
                    let fval =
                        Self::compile_expr_helper(module, func_ids, ptr_ty, builder, ctx, fexpr)?;
                    let offset = (field_idx * 8) as i32;
                    builder
                        .ins()
                        .store(MemFlagsData::trusted(), fval, rec_ptr, offset);
                }

                Ok(rec_ptr)
            }
            ExprDef::FieldAccess { target, field } => {
                let rec_ptr =
                    Self::compile_expr_helper(module, func_ids, ptr_ty, builder, ctx, target)?;

                let mut field_idx = 0usize;
                let mut found = false;

                if let ExprDef::Var(vname) = target.as_ref() {
                    if let Some(rname) = ctx.var_custom_types.get(vname) {
                        if let Some(rec) = ctx.records.get(rname) {
                            if let Some(pos) = rec.fields.iter().position(|f| f.name == *field) {
                                field_idx = pos;
                                found = true;
                            }
                        }
                    }
                }

                if !found {
                    // Never resolve an untyped record local by HashMap order.
                    // If more than one record declares this field name, fail
                    // loudly instead of silently miscompiling one of them.
                    let mut matches: Vec<(String, usize)> = Vec::new();
                    for (rname, rec) in ctx.records.iter() {
                        if let Some(pos) = rec.fields.iter().position(|f| f.name == *field) {
                            matches.push((rname.clone(), pos));
                        }
                    }
                    if matches.len() > 1 {
                        let names: Vec<&str> =
                            matches.iter().map(|(n, _)| n.as_str()).collect();
                        return Err(format!(
                            "Ambiguous field '{}' on untyped record local (candidates: {:?});                              add a type annotation or use a typed helper",
                            field, names
                        ));
                    }
                    if let Some((_, pos)) = matches.first() {
                        field_idx = *pos;
                    }
                }

                let offset = (field_idx * 8) as i32;
                Ok(builder
                    .ins()
                    .load(types::I64, MemFlagsData::trusted(), rec_ptr, offset))
            }
            _ => Ok(builder.ins().iconst(types::I64, 0)),
        }
    }

    /// Invokes the compiled startup function (or main) and returns the exit status code.
    pub fn execute_startup(&mut self) -> Result<i64, String> {
        let entry_name = if self.func_ids.contains_key("sjm_startup") {
            "sjm_startup"
        } else if self.func_ids.contains_key("main") {
            "main"
        } else {
            return Err(
                "No standalone application entry point ('to start application' or 'to main') found"
                    .to_string(),
            );
        };

        let func_id = *self.func_ids.get(entry_name).unwrap();
        let code_ptr = self.module.get_finalized_function(func_id);

        let startup_fn: unsafe extern "C-unwind" fn() -> i64 =
            unsafe { std::mem::transmute(code_ptr) };
        let status = unsafe { startup_fn() };
        Ok(status)
    }

    /// Retrieves the raw function pointer of a compiled function
    pub fn get_fn_ptr<T>(&self, name: &str) -> Option<T> {
        self.func_ids.get(name).map(|func_id| {
            let code_ptr = self.module.get_finalized_function(*func_id);
            unsafe { std::mem::transmute_copy(&code_ptr) }
        })
    }
}

struct FunctionCompileCtx<'a> {
    var_map: HashMap<String, (Variable, Type)>,
    var_custom_types: HashMap<String, String>,
    loop_stack: Vec<(Block, Block)>, // (step_block, exit_block)
    is_terminated: bool,
    records: &'a HashMap<String, RecordDef>,
}
