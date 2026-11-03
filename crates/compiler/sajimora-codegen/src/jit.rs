use crate::arena::{sjm_arena_alloc, RequestArena};
use cranelift::prelude::*;
use cranelift_jit::{JITBuilder, JITModule};
use cranelift_module::{Linkage, Module};

#[repr(C)]
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct RouteResponse {
    pub status_code: u32,
    pub payload_len: u32,
    pub payload_ptr: *const u8,
}

pub type CompiledRouteFn = unsafe extern "C" fn(*mut RequestArena, u64) -> u64;

pub struct CraneliftCompiler {
    pub module: JITModule,
    pub ctx: codegen::Context,
}

impl CraneliftCompiler {
    pub fn new() -> Result<Self, String> {
        let mut builder = JITBuilder::new(cranelift_module::default_libcall_names())
            .map_err(|e| format!("Failed to create JITBuilder: {}", e))?;

        builder.symbol("sjm_arena_alloc", sjm_arena_alloc as *const u8);

        let module = JITModule::new(builder);
        let ctx = module.make_context();

        Ok(Self { module, ctx })
    }

    /// Compiles a native endpoint route function:
    /// `fn(arena: *mut RequestArena, user_id: u64) -> u64`
    /// Returns: status code (e.g. 200 on success, 404 on not found)
    pub fn compile_get_user_route(&mut self, route_name: &str) -> Result<CompiledRouteFn, String> {
        let pointer_type = self.module.target_config().pointer_type();

        // Signature: (arena_ptr: ptr, id: i64) -> i64 (status code)
        self.ctx
            .func
            .signature
            .params
            .push(AbiParam::new(pointer_type));
        self.ctx
            .func
            .signature
            .params
            .push(AbiParam::new(types::I64));
        self.ctx
            .func
            .signature
            .returns
            .push(AbiParam::new(types::I64));

        let mut func_ctx = FunctionBuilderContext::new();
        let mut builder = FunctionBuilder::new(&mut self.ctx.func, &mut func_ctx);

        let entry_block = builder.create_block();
        builder.append_block_params_for_function_params(entry_block);
        builder.switch_to_block(entry_block);
        builder.seal_block(entry_block);

        let arena_arg = builder.block_params(entry_block)[0];
        let id_arg = builder.block_params(entry_block)[1];

        // Check if id == 0: fail with 404, otherwise return 200 with arena allocation
        let zero = builder.ins().iconst(types::I64, 0);
        let is_zero = builder.ins().icmp(IntCC::Equal, id_arg, zero);

        let not_found_block = builder.create_block();
        let success_block = builder.create_block();

        builder
            .ins()
            .brif(is_zero, not_found_block, &[], success_block, &[]);

        // Block: 404 Not Found
        builder.switch_to_block(not_found_block);
        builder.seal_block(not_found_block);
        let status_404 = builder.ins().iconst(types::I64, 404);
        builder.ins().return_(&[status_404]);

        // Block: 200 OK -> allocate user record in RequestArena
        builder.switch_to_block(success_block);
        builder.seal_block(success_block);

        // Allocate 32 bytes on RequestArena:
        // sjm_arena_alloc(arena, 32, 8)
        let mut sig = self.module.make_signature();
        sig.params.push(AbiParam::new(pointer_type)); // arena
        sig.params.push(AbiParam::new(pointer_type)); // size
        sig.params.push(AbiParam::new(pointer_type)); // align
        sig.returns.push(AbiParam::new(pointer_type)); // allocated ptr

        let callee = self
            .module
            .declare_function("sjm_arena_alloc", Linkage::Import, &sig)
            .map_err(|e| format!("Failed to declare sjm_arena_alloc: {}", e))?;

        let local_callee = self.module.declare_func_in_func(callee, builder.func);

        let alloc_size = builder.ins().iconst(pointer_type, 32);
        let alloc_align = builder.ins().iconst(pointer_type, 8);
        let call_inst = builder
            .ins()
            .call(local_callee, &[arena_arg, alloc_size, alloc_align]);
        let _alloc_ptr = builder.inst_results(call_inst)[0];

        // Return status 200
        let status_200 = builder.ins().iconst(types::I64, 200);
        builder.ins().return_(&[status_200]);

        builder.finalize(self.module.target_config());

        // Declare & define function in module
        let func_id = self
            .module
            .declare_function(route_name, Linkage::Export, &self.ctx.func.signature)
            .map_err(|e| format!("Failed to declare function {}: {}", route_name, e))?;

        self.module
            .define_function(func_id, &mut self.ctx)
            .map_err(|e| format!("Failed to define function {}: {}", route_name, e))?;

        self.module.clear_context(&mut self.ctx);
        self.module
            .finalize_definitions()
            .map_err(|e| format!("JIT finalize error: {}", e))?;

        let code_ptr = self.module.get_finalized_function(func_id);
        let route_fn: CompiledRouteFn = unsafe { std::mem::transmute(code_ptr) };

        Ok(route_fn)
    }

    /// Compiles a native endpoint route function for create user:
    /// `fn(arena: *mut RequestArena, email_hash: u64) -> u64`
    /// Returns: status code (201 on success, 409 on conflict)
    pub fn compile_create_user_route(
        &mut self,
        route_name: &str,
    ) -> Result<CompiledRouteFn, String> {
        let pointer_type = self.module.target_config().pointer_type();

        // Signature: (arena_ptr: ptr, hash: i64) -> i64 (status code)
        self.ctx
            .func
            .signature
            .params
            .push(AbiParam::new(pointer_type));
        self.ctx
            .func
            .signature
            .params
            .push(AbiParam::new(types::I64));
        self.ctx
            .func
            .signature
            .returns
            .push(AbiParam::new(types::I64));

        let mut func_ctx = FunctionBuilderContext::new();
        let mut builder = FunctionBuilder::new(&mut self.ctx.func, &mut func_ctx);

        let entry_block = builder.create_block();
        builder.append_block_params_for_function_params(entry_block);
        builder.switch_to_block(entry_block);
        builder.seal_block(entry_block);

        let arena_arg = builder.block_params(entry_block)[0];
        let hash_arg = builder.block_params(entry_block)[1];

        // Check if hash == 0: fail with 409 Conflict
        let zero = builder.ins().iconst(types::I64, 0);
        let is_zero = builder.ins().icmp(IntCC::Equal, hash_arg, zero);

        let conflict_block = builder.create_block();
        let success_block = builder.create_block();

        builder
            .ins()
            .brif(is_zero, conflict_block, &[], success_block, &[]);

        // Block: 409 Conflict
        builder.switch_to_block(conflict_block);
        builder.seal_block(conflict_block);
        let status_409 = builder.ins().iconst(types::I64, 409);
        builder.ins().return_(&[status_409]);

        // Block: 201 Created -> allocate user record in RequestArena
        builder.switch_to_block(success_block);
        builder.seal_block(success_block);

        let mut sig = self.module.make_signature();
        sig.params.push(AbiParam::new(pointer_type));
        sig.params.push(AbiParam::new(pointer_type));
        sig.params.push(AbiParam::new(pointer_type));
        sig.returns.push(AbiParam::new(pointer_type));

        let callee = self
            .module
            .declare_function("sjm_arena_alloc", Linkage::Import, &sig)
            .map_err(|e| format!("Failed to declare sjm_arena_alloc: {}", e))?;

        let local_callee = self.module.declare_func_in_func(callee, builder.func);
        let alloc_size = builder.ins().iconst(pointer_type, 32);
        let alloc_align = builder.ins().iconst(pointer_type, 8);
        let _ = builder
            .ins()
            .call(local_callee, &[arena_arg, alloc_size, alloc_align]);

        // Return status 201
        let status_201 = builder.ins().iconst(types::I64, 201);
        builder.ins().return_(&[status_201]);

        builder.finalize(self.module.target_config());

        let func_id = self
            .module
            .declare_function(route_name, Linkage::Export, &self.ctx.func.signature)
            .map_err(|e| format!("Failed to declare function {}: {}", route_name, e))?;

        self.module
            .define_function(func_id, &mut self.ctx)
            .map_err(|e| format!("Failed to define function {}: {}", route_name, e))?;

        self.module.clear_context(&mut self.ctx);
        self.module
            .finalize_definitions()
            .map_err(|e| format!("JIT finalize error: {}", e))?;

        let code_ptr = self.module.get_finalized_function(func_id);
        let route_fn: CompiledRouteFn = unsafe { std::mem::transmute(code_ptr) };

        Ok(route_fn)
    }
}
