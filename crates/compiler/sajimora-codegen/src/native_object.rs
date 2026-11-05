use cranelift::codegen::isa;
use cranelift::codegen::settings::{self, Configurable};
use cranelift::prelude::*;
use cranelift_module::{default_libcall_names, FuncId, Linkage, Module};
use cranelift_object::{ObjectBuilder, ObjectModule};
use sajimora_hir::{
    BinaryOp, BlockDef, ExprDef, FunctionDef, HirType, PrimitiveType, RecordDef, StartDeclDef,
    StmtDef, SymbolTable,
};
use std::collections::HashMap;
use std::fs;
use std::path::{Path, PathBuf};
use std::process::Command;
use target_lexicon::Triple;

/// Native Object Compiler producing genuine PE/COFF or ELF object files via Cranelift.
pub struct NativeObjectCompiler {
    pub module: ObjectModule,
    pub func_ids: HashMap<String, FuncId>,
    pub records: HashMap<String, RecordDef>,
    pub functions: HashMap<String, FunctionDef>,
}

impl NativeObjectCompiler {
    pub fn new() -> Result<Self, String> {
        let mut flag_builder = settings::builder();
        flag_builder
            .set("opt_level", "speed")
            .map_err(|e| format!("Flag error: {}", e))?;
        flag_builder
            .set("is_pic", "false")
            .map_err(|e| format!("Flag error: {}", e))?;

        let triple = Triple::host();
        let isa_builder = isa::lookup(triple)
            .map_err(|e| format!("ISA lookup failed for host {}: {}", Triple::host(), e))?;
        let flags = settings::Flags::new(flag_builder);
        let isa = isa_builder
            .finish(flags)
            .map_err(|e| format!("Failed to finish ISA: {}", e))?;

        let builder = ObjectBuilder::new(isa, "sajimora_module", default_libcall_names())
            .map_err(|e| format!("Failed to create ObjectBuilder: {}", e))?;

        let module = ObjectModule::new(builder);
        let func_ids = HashMap::new();

        Ok(Self {
            module,
            func_ids,
            records: HashMap::new(),
            functions: HashMap::new(),
        })
    }

    fn ensure_runtime_fn(&mut self, name: &str) -> Result<FuncId, String> {
        if let Some(id) = self.func_ids.get(name) {
            return Ok(*id);
        }
        let ptr_ty = self.module.target_config().pointer_type();
        let mut sig = self.module.make_signature();
        match name {
            "sjm_list_new" | "sjm_record_new" => {
                sig.params.push(AbiParam::new(types::I64));
                sig.returns.push(AbiParam::new(ptr_ty));
            }
            "sjm_list_push" => {
                sig.params.push(AbiParam::new(ptr_ty));
                sig.params.push(AbiParam::new(types::I64));
            }
            "sjm_list_len" => {
                sig.params.push(AbiParam::new(ptr_ty));
                sig.returns.push(AbiParam::new(types::I64));
            }
            "sjm_list_get" => {
                sig.params.push(AbiParam::new(ptr_ty));
                sig.params.push(AbiParam::new(types::I64));
                sig.returns.push(AbiParam::new(types::I64));
            }
            "host_buf_new" => {
                sig.returns.push(AbiParam::new(ptr_ty));
            }
            "host_buf_push" => {
                sig.params.push(AbiParam::new(ptr_ty));
                sig.params.push(AbiParam::new(types::I64));
                sig.returns.push(AbiParam::new(ptr_ty));
            }
            "host_buf_len" => {
                sig.params.push(AbiParam::new(ptr_ty));
                sig.returns.push(AbiParam::new(types::I64));
            }
            "host_buf_get" => {
                sig.params.push(AbiParam::new(ptr_ty));
                sig.params.push(AbiParam::new(types::I64));
                sig.returns.push(AbiParam::new(types::I64));
            }
            "host_buf_set" => {
                sig.params.push(AbiParam::new(ptr_ty));
                sig.params.push(AbiParam::new(types::I64));
                sig.params.push(AbiParam::new(types::I64));
                sig.returns.push(AbiParam::new(types::I64));
            }
            "host_read_file" => {
                sig.params.push(AbiParam::new(ptr_ty));
                sig.returns.push(AbiParam::new(ptr_ty));
            }
            "host_write_file" => {
                sig.params.push(AbiParam::new(ptr_ty));
                sig.params.push(AbiParam::new(ptr_ty));
                sig.returns.push(AbiParam::new(types::I64));
            }
            "CreateFileA" => {
                sig.params.push(AbiParam::new(ptr_ty));
                sig.params.push(AbiParam::new(types::I32));
                sig.params.push(AbiParam::new(types::I32));
                sig.params.push(AbiParam::new(ptr_ty));
                sig.params.push(AbiParam::new(types::I32));
                sig.params.push(AbiParam::new(types::I32));
                sig.params.push(AbiParam::new(ptr_ty));
                sig.returns.push(AbiParam::new(ptr_ty));
            }
            "GetFileSize" => {
                sig.params.push(AbiParam::new(ptr_ty));
                sig.params.push(AbiParam::new(ptr_ty));
                sig.returns.push(AbiParam::new(types::I32));
            }
            "ReadFile" => {
                sig.params.push(AbiParam::new(ptr_ty));
                sig.params.push(AbiParam::new(ptr_ty));
                sig.params.push(AbiParam::new(types::I32));
                sig.params.push(AbiParam::new(ptr_ty));
                sig.params.push(AbiParam::new(ptr_ty));
                sig.returns.push(AbiParam::new(types::I32));
            }
            "WriteFile" => {
                sig.params.push(AbiParam::new(ptr_ty));
                sig.params.push(AbiParam::new(ptr_ty));
                sig.params.push(AbiParam::new(types::I32));
                sig.params.push(AbiParam::new(ptr_ty));
                sig.params.push(AbiParam::new(ptr_ty));
                sig.returns.push(AbiParam::new(types::I32));
            }
            "CloseHandle" => {
                sig.params.push(AbiParam::new(ptr_ty));
                sig.returns.push(AbiParam::new(types::I32));
            }
            "HeapFree" => {
                sig.params.push(AbiParam::new(ptr_ty));
                sig.params.push(AbiParam::new(types::I32));
                sig.params.push(AbiParam::new(ptr_ty));
                sig.returns.push(AbiParam::new(types::I32));
            }
            "RtlMoveMemory" => {
                sig.params.push(AbiParam::new(ptr_ty));
                sig.params.push(AbiParam::new(ptr_ty));
                sig.params.push(AbiParam::new(types::I64));
            }
            "ExitProcess" => {
                sig.params.push(AbiParam::new(types::I32));
            }
            "GetProcessHeap" => {
                sig.returns.push(AbiParam::new(ptr_ty));
            }
            "HeapAlloc" => {
                sig.params.push(AbiParam::new(ptr_ty));
                sig.params.push(AbiParam::new(types::I32));
                sig.params.push(AbiParam::new(ptr_ty));
                sig.returns.push(AbiParam::new(ptr_ty));
            }
            _ => return Err(format!("Unknown runtime import '{}'", name)),
        }
        let resolved_name = name.to_string();
        let is_builtin = matches!(
            name,
            "sjm_record_new"
                | "sjm_list_new"
                | "sjm_list_push"
                | "sjm_list_len"
                | "sjm_list_get"
                | "host_buf_new"
                | "host_buf_push"
                | "host_buf_len"
                | "host_buf_get"
                | "host_buf_set"
                | "host_read_file"
                | "host_write_file"
        );
        let linkage = if is_builtin {
            Linkage::Export
        } else {
            Linkage::Import
        };
        let f = self
            .module
            .declare_function(name, linkage, &sig)
            .map_err(|e| e.to_string())?;
        self.func_ids.insert(resolved_name, f);
        Ok(f)
    }

    fn compile_builtin_record_new(&mut self) -> Result<(), String> {
        let ptr_ty = self.module.target_config().pointer_type();
        let heap_get_id = self.ensure_runtime_fn("GetProcessHeap")?;
        let heap_alloc_id = self.ensure_runtime_fn("HeapAlloc")?;

        let rec_new_id = *self
            .func_ids
            .get("sjm_record_new")
            .ok_or_else(|| "sjm_record_new not declared".to_string())?;

        let mut ctx = self.module.make_context();
        ctx.func.signature.params.push(AbiParam::new(types::I64));
        ctx.func.signature.returns.push(AbiParam::new(ptr_ty));

        let mut func_ctx = FunctionBuilderContext::new();
        let mut builder = FunctionBuilder::new(&mut ctx.func, &mut func_ctx);

        let entry = builder.create_block();
        builder.append_block_params_for_function_params(entry);
        builder.switch_to_block(entry);
        builder.seal_block(entry);

        let num_fields = builder.block_params(entry)[0];

        // bytes = max(num_fields, 1) * 8
        let one = builder.ins().iconst(types::I64, 1);
        let is_less = builder.ins().icmp(IntCC::SignedLessThan, num_fields, one);
        let count = builder.ins().select(is_less, one, num_fields);
        let eight = builder.ins().iconst(types::I64, 8);
        let bytes = builder.ins().imul(count, eight);

        let get_heap_ref = self.module.declare_func_in_func(heap_get_id, builder.func);
        let call_get = builder.ins().call(get_heap_ref, &[]);
        let h_heap = builder.inst_results(call_get)[0];

        let alloc_ref = self.module.declare_func_in_func(heap_alloc_id, builder.func);
        let flags = builder.ins().iconst(types::I32, 8); // HEAP_ZERO_MEMORY
        let call_alloc = builder.ins().call(alloc_ref, &[h_heap, flags, bytes]);
        let mem_ptr = builder.inst_results(call_alloc)[0];

        builder.ins().return_(&[mem_ptr]);

        builder.finalize(self.module.target_config());
        self.module
            .define_function(rec_new_id, &mut ctx)
            .map_err(|e| format!("Failed to define sjm_record_new: {}", e))?;

        self.module.clear_context(&mut ctx);
        Ok(())
    }

    fn compile_builtin_list_runtime(&mut self) -> Result<(), String> {
        self.compile_builtin_list_new()?;
        self.compile_builtin_list_push()?;
        self.compile_builtin_list_len()?;
        self.compile_builtin_list_get()?;
        Ok(())
    }

    fn compile_builtin_list_new(&mut self) -> Result<(), String> {
        let ptr_ty = self.module.target_config().pointer_type();
        let heap_get_id = self.ensure_runtime_fn("GetProcessHeap")?;
        let heap_alloc_id = self.ensure_runtime_fn("HeapAlloc")?;
        let new_id = self.ensure_runtime_fn("sjm_list_new")?;

        let mut ctx = self.module.make_context();
        ctx.func.signature.params.push(AbiParam::new(types::I64));
        ctx.func.signature.returns.push(AbiParam::new(ptr_ty));
        let mut func_ctx = FunctionBuilderContext::new();
        let mut builder = FunctionBuilder::new(&mut ctx.func, &mut func_ctx);
        let entry = builder.create_block();
        builder.append_block_params_for_function_params(entry);
        builder.switch_to_block(entry);
        builder.seal_block(entry);

        let cap_arg = builder.block_params(entry)[0];
        let four = builder.ins().iconst(types::I64, 4);
        let is_less = builder
            .ins()
            .icmp(IntCC::SignedLessThan, cap_arg, four);
        let cap = builder.ins().select(is_less, four, cap_arg);

        let get_heap_ref = self.module.declare_func_in_func(heap_get_id, builder.func);
        let call_get = builder.ins().call(get_heap_ref, &[]);
        let h_heap = builder.inst_results(call_get)[0];

        let alloc_ref = self.module.declare_func_in_func(heap_alloc_id, builder.func);
        let flags = builder.ins().iconst(types::I32, 8); // HEAP_ZERO_MEMORY
        let header_bytes = builder.ins().iconst(types::I64, 24);
        let call_header = builder.ins().call(alloc_ref, &[h_heap, flags, header_bytes]);
        let header = builder.inst_results(call_header)[0];

        let eight = builder.ins().iconst(types::I64, 8);
        let data_bytes = builder.ins().imul(cap, eight);
        let call_data = builder.ins().call(alloc_ref, &[h_heap, flags, data_bytes]);
        let data = builder.inst_results(call_data)[0];

        let trusted = cranelift::codegen::ir::MemFlagsData::trusted();
        builder.ins().store(trusted, data, header, 0);
        let zero = builder.ins().iconst(types::I64, 0);
        builder.ins().store(trusted, zero, header, 8);
        builder.ins().store(trusted, cap, header, 16);
        builder.ins().return_(&[header]);

        builder.finalize(self.module.target_config());
        self.module
            .define_function(new_id, &mut ctx)
            .map_err(|e| format!("Failed to define sjm_list_new: {}", e))?;
        self.module.clear_context(&mut ctx);
        Ok(())
    }

    fn compile_builtin_list_push(&mut self) -> Result<(), String> {
        let ptr_ty = self.module.target_config().pointer_type();
        let push_id = self.ensure_runtime_fn("sjm_list_push")?;
        let heap_get_id = self.ensure_runtime_fn("GetProcessHeap")?;
        let heap_alloc_id = self.ensure_runtime_fn("HeapAlloc")?;
        let heap_free_id = self.ensure_runtime_fn("HeapFree")?;
        let move_id = self.ensure_runtime_fn("RtlMoveMemory")?;

        let mut ctx = self.module.make_context();
        ctx.func.signature.params.push(AbiParam::new(ptr_ty));
        ctx.func.signature.params.push(AbiParam::new(types::I64));
        let mut func_ctx = FunctionBuilderContext::new();
        let mut builder = FunctionBuilder::new(&mut ctx.func, &mut func_ctx);
        let entry = builder.create_block();
        builder.append_block_params_for_function_params(entry);
        builder.switch_to_block(entry);
        builder.seal_block(entry);

        let list = builder.block_params(entry)[0];
        let val = builder.block_params(entry)[1];
        let ret_b = builder.create_block();
        let body_b = builder.create_block();
        let zero_ptr = builder.ins().iconst(ptr_ty, 0);
        let is_null = builder.ins().icmp(IntCC::Equal, list, zero_ptr);
        builder.ins().brif(is_null, ret_b, &[], body_b, &[]);

        builder.seal_block(body_b);
        builder.switch_to_block(body_b);
        let trusted = cranelift::codegen::ir::MemFlagsData::trusted();
        let len = builder.ins().load(types::I64, trusted, list, 8);
        let cap = builder.ins().load(types::I64, trusted, list, 16);
        let eight = builder.ins().iconst(types::I64, 8);
        let is_full = builder
            .ins()
            .icmp(IntCC::SignedGreaterThanOrEqual, len, cap);
        let grow_b = builder.create_block();
        let do_b = builder.create_block();
        builder.ins().brif(is_full, grow_b, &[], do_b, &[]);

        builder.seal_block(grow_b);
        builder.switch_to_block(grow_b);
        let heap_get = self.module.declare_func_in_func(heap_get_id, builder.func);
        let call_heap = builder.ins().call(heap_get, &[]);
        let heap = builder.inst_results(call_heap)[0];
        let new_cap = builder.ins().iadd(cap, cap);
        let new_bytes = builder.ins().imul(new_cap, eight);
        let flags = builder.ins().iconst(types::I32, 8);
        let alloc_fn = self.module.declare_func_in_func(heap_alloc_id, builder.func);
        let call_alloc = builder
            .ins()
            .call(alloc_fn, &[heap, flags, new_bytes]);
        let new_data = builder.inst_results(call_alloc)[0];
        let old_data = builder.ins().load(ptr_ty, trusted, list, 0);
        let copy_bytes = builder.ins().imul(len, eight);
        let move_fn = self.module.declare_func_in_func(move_id, builder.func);
        builder
            .ins()
            .call(move_fn, &[new_data, old_data, copy_bytes]);
        let free_flags = builder.ins().iconst(types::I32, 0);
        let free_fn = self.module.declare_func_in_func(heap_free_id, builder.func);
        builder.ins().call(free_fn, &[heap, free_flags, old_data]);
        builder.ins().store(trusted, new_data, list, 0);
        builder.ins().store(trusted, new_cap, list, 16);
        builder.ins().jump(do_b, &[]);

        builder.seal_block(do_b);
        builder.switch_to_block(do_b);
        let data = builder.ins().load(ptr_ty, trusted, list, 0);
        let off = builder.ins().imul(len, eight);
        let addr = builder.ins().iadd(data, off);
        builder.ins().store(trusted, val, addr, 0);
        let one = builder.ins().iconst(types::I64, 1);
        let next_len = builder.ins().iadd(len, one);
        builder.ins().store(trusted, next_len, list, 8);
        builder.ins().jump(ret_b, &[]);

        builder.seal_block(ret_b);
        builder.switch_to_block(ret_b);
        builder.ins().return_(&[]);

        builder.finalize(self.module.target_config());
        self.module
            .define_function(push_id, &mut ctx)
            .map_err(|e| format!("Failed to define sjm_list_push: {}", e))?;
        self.module.clear_context(&mut ctx);
        Ok(())
    }

    fn compile_builtin_list_len(&mut self) -> Result<(), String> {
        let ptr_ty = self.module.target_config().pointer_type();
        let len_id = self.ensure_runtime_fn("sjm_list_len")?;

        let mut ctx = self.module.make_context();
        ctx.func.signature.params.push(AbiParam::new(ptr_ty));
        ctx.func.signature.returns.push(AbiParam::new(types::I64));
        let mut func_ctx = FunctionBuilderContext::new();
        let mut builder = FunctionBuilder::new(&mut ctx.func, &mut func_ctx);
        let entry = builder.create_block();
        builder.append_block_params_for_function_params(entry);
        builder.switch_to_block(entry);
        builder.seal_block(entry);

        let list = builder.block_params(entry)[0];
        let zero_b = builder.create_block();
        let load_b = builder.create_block();
        let zero_ptr = builder.ins().iconst(ptr_ty, 0);
        let is_null = builder.ins().icmp(IntCC::Equal, list, zero_ptr);
        builder.ins().brif(is_null, zero_b, &[], load_b, &[]);

        builder.seal_block(load_b);
        builder.switch_to_block(load_b);
        let trusted = cranelift::codegen::ir::MemFlagsData::trusted();
        let len = builder.ins().load(types::I64, trusted, list, 8);
        builder.ins().return_(&[len]);

        builder.seal_block(zero_b);
        builder.switch_to_block(zero_b);
        let zero = builder.ins().iconst(types::I64, 0);
        builder.ins().return_(&[zero]);

        builder.finalize(self.module.target_config());
        self.module
            .define_function(len_id, &mut ctx)
            .map_err(|e| format!("Failed to define sjm_list_len: {}", e))?;
        self.module.clear_context(&mut ctx);
        Ok(())
    }

    fn compile_builtin_list_get(&mut self) -> Result<(), String> {
        let ptr_ty = self.module.target_config().pointer_type();
        let get_id = self.ensure_runtime_fn("sjm_list_get")?;
        let exit_id = self.ensure_runtime_fn("ExitProcess")?;

        let mut ctx = self.module.make_context();
        ctx.func.signature.params.push(AbiParam::new(ptr_ty));
        ctx.func.signature.params.push(AbiParam::new(types::I64));
        ctx.func.signature.returns.push(AbiParam::new(types::I64));
        let mut func_ctx = FunctionBuilderContext::new();
        let mut builder = FunctionBuilder::new(&mut ctx.func, &mut func_ctx);
        let entry = builder.create_block();
        builder.append_block_params_for_function_params(entry);
        builder.switch_to_block(entry);
        builder.seal_block(entry);

        let list = builder.block_params(entry)[0];
        let idx = builder.block_params(entry)[1];
        let zero_b = builder.create_block();
        let check_b = builder.create_block();
        let zero_ptr = builder.ins().iconst(ptr_ty, 0);
        let is_null = builder.ins().icmp(IntCC::Equal, list, zero_ptr);
        builder.ins().brif(is_null, zero_b, &[], check_b, &[]);

        builder.seal_block(check_b);
        builder.switch_to_block(check_b);
        let trusted = cranelift::codegen::ir::MemFlagsData::trusted();
        let len = builder.ins().load(types::I64, trusted, list, 8);
        let zero_i = builder.ins().iconst(types::I64, 0);
        let is_neg = builder.ins().icmp(IntCC::SignedLessThan, idx, zero_i);
        let is_high = builder.ins().icmp(IntCC::SignedGreaterThanOrEqual, idx, len);
        let bad = builder.ins().bor(is_neg, is_high);
        let ok_b = builder.create_block();
        builder.ins().brif(bad, zero_b, &[], ok_b, &[]);

        builder.seal_block(ok_b);
        builder.switch_to_block(ok_b);
        let data = builder.ins().load(ptr_ty, trusted, list, 0);
        let eight = builder.ins().iconst(types::I64, 8);
        let off = builder.ins().imul(idx, eight);
        let addr = builder.ins().iadd(data, off);
        let val = builder.ins().load(types::I64, trusted, addr, 0);
        builder.ins().return_(&[val]);

        builder.seal_block(zero_b);
        builder.switch_to_block(zero_b);
        let exit_fn = self.module.declare_func_in_func(exit_id, builder.func);
        let abort_code = builder.ins().iconst(types::I32, 134);
        builder.ins().call(exit_fn, &[abort_code]);
        let zero = builder.ins().iconst(types::I64, 0);
        builder.ins().return_(&[zero]);

        builder.finalize(self.module.target_config());
        self.module
            .define_function(get_id, &mut ctx)
            .map_err(|e| format!("Failed to define sjm_list_get: {}", e))?;
        self.module.clear_context(&mut ctx);
        Ok(())
    }

    fn compile_host_runtime(&mut self) -> Result<(), String> {
        self.compile_host_buf_new()?;
        self.compile_host_buf_push()?;
        self.compile_host_buf_len()?;
        self.compile_host_buf_get()?;
        self.compile_host_buf_set()?;
        if self.func_ids.contains_key("host_read_file") {
            self.compile_host_read_file()?;
        }
        if self.func_ids.contains_key("host_write_file") {
            self.compile_host_write_file()?;
        }
        Ok(())
    }

    fn compile_host_buf_new(&mut self) -> Result<(), String> {
        let ptr_ty = self.module.target_config().pointer_type();
        let list_new_id = self.ensure_runtime_fn("sjm_list_new")?;
        let host_id = self.ensure_runtime_fn("host_buf_new")?;
        let mut ctx = self.module.make_context();
        ctx.func.signature.returns.push(AbiParam::new(ptr_ty));
        let mut func_ctx = FunctionBuilderContext::new();
        let mut builder = FunctionBuilder::new(&mut ctx.func, &mut func_ctx);
        let entry = builder.create_block();
        builder.switch_to_block(entry);
        builder.seal_block(entry);
        let callee = self.module.declare_func_in_func(list_new_id, builder.func);
        let cap = builder.ins().iconst(types::I64, 4);
        let call = builder.ins().call(callee, &[cap]);
        let list = builder.inst_results(call)[0];
        builder.ins().return_(&[list]);
        builder.finalize(self.module.target_config());
        self.module
            .define_function(host_id, &mut ctx)
            .map_err(|e| format!("Failed to define host_buf_new: {}", e))?;
        self.module.clear_context(&mut ctx);
        Ok(())
    }

    fn compile_host_buf_push(&mut self) -> Result<(), String> {
        let ptr_ty = self.module.target_config().pointer_type();
        let push_id = self.ensure_runtime_fn("sjm_list_push")?;
        let host_id = self.ensure_runtime_fn("host_buf_push")?;
        let mut ctx = self.module.make_context();
        ctx.func.signature.params.push(AbiParam::new(ptr_ty));
        ctx.func.signature.params.push(AbiParam::new(types::I64));
        ctx.func.signature.returns.push(AbiParam::new(ptr_ty));
        let mut func_ctx = FunctionBuilderContext::new();
        let mut builder = FunctionBuilder::new(&mut ctx.func, &mut func_ctx);
        let entry = builder.create_block();
        builder.append_block_params_for_function_params(entry);
        builder.switch_to_block(entry);
        builder.seal_block(entry);
        let list = builder.block_params(entry)[0];
        let val = builder.block_params(entry)[1];
        let callee = self.module.declare_func_in_func(push_id, builder.func);
        builder.ins().call(callee, &[list, val]);
        builder.ins().return_(&[list]);
        builder.finalize(self.module.target_config());
        self.module
            .define_function(host_id, &mut ctx)
            .map_err(|e| format!("Failed to define host_buf_push: {}", e))?;
        self.module.clear_context(&mut ctx);
        Ok(())
    }

    fn compile_host_buf_len(&mut self) -> Result<(), String> {
        let ptr_ty = self.module.target_config().pointer_type();
        let len_id = self.ensure_runtime_fn("sjm_list_len")?;
        let host_id = self.ensure_runtime_fn("host_buf_len")?;
        let mut ctx = self.module.make_context();
        ctx.func.signature.params.push(AbiParam::new(ptr_ty));
        ctx.func.signature.returns.push(AbiParam::new(types::I64));
        let mut func_ctx = FunctionBuilderContext::new();
        let mut builder = FunctionBuilder::new(&mut ctx.func, &mut func_ctx);
        let entry = builder.create_block();
        builder.append_block_params_for_function_params(entry);
        builder.switch_to_block(entry);
        builder.seal_block(entry);
        let list = builder.block_params(entry)[0];
        let callee = self.module.declare_func_in_func(len_id, builder.func);
        let call = builder.ins().call(callee, &[list]);
        let len = builder.inst_results(call)[0];
        builder.ins().return_(&[len]);
        builder.finalize(self.module.target_config());
        self.module
            .define_function(host_id, &mut ctx)
            .map_err(|e| format!("Failed to define host_buf_len: {}", e))?;
        self.module.clear_context(&mut ctx);
        Ok(())
    }

    fn compile_host_buf_get(&mut self) -> Result<(), String> {
        let ptr_ty = self.module.target_config().pointer_type();
        let host_id = self.ensure_runtime_fn("host_buf_get")?;
        let mut ctx = self.module.make_context();
        ctx.func.signature.params.push(AbiParam::new(ptr_ty));
        ctx.func.signature.params.push(AbiParam::new(types::I64));
        ctx.func.signature.returns.push(AbiParam::new(types::I64));
        let mut func_ctx = FunctionBuilderContext::new();
        let mut builder = FunctionBuilder::new(&mut ctx.func, &mut func_ctx);
        let entry = builder.create_block();
        builder.append_block_params_for_function_params(entry);
        builder.switch_to_block(entry);
        builder.seal_block(entry);
        let list = builder.block_params(entry)[0];
        let idx = builder.block_params(entry)[1];
        let zero_b = builder.create_block();
        let body_b = builder.create_block();
        let zero_ptr = builder.ins().iconst(ptr_ty, 0);
        let is_null = builder.ins().icmp(IntCC::Equal, list, zero_ptr);
        builder.ins().brif(is_null, zero_b, &[], body_b, &[]);
        builder.seal_block(body_b);
        builder.switch_to_block(body_b);
        let trusted = cranelift::codegen::ir::MemFlagsData::trusted();
        let len = builder.ins().load(types::I64, trusted, list, 8);
        let zero = builder.ins().iconst(types::I64, 0);
        let is_neg = builder.ins().icmp(IntCC::SignedLessThan, idx, zero);
        let is_high = builder.ins().icmp(IntCC::SignedGreaterThanOrEqual, idx, len);
        let bad = builder.ins().bor(is_neg, is_high);
        let ok_b = builder.create_block();
        builder.ins().brif(bad, zero_b, &[], ok_b, &[]);
        builder.seal_block(ok_b);
        builder.switch_to_block(ok_b);
        let data = builder.ins().load(ptr_ty, trusted, list, 0);
        let eight = builder.ins().iconst(types::I64, 8);
        let off = builder.ins().imul(idx, eight);
        let addr = builder.ins().iadd(data, off);
        let val = builder.ins().load(types::I64, trusted, addr, 0);
        builder.ins().return_(&[val]);
        builder.seal_block(zero_b);
        builder.switch_to_block(zero_b);
        let zero_ret = builder.ins().iconst(types::I64, 0);
        builder.ins().return_(&[zero_ret]);
        builder.finalize(self.module.target_config());
        self.module
            .define_function(host_id, &mut ctx)
            .map_err(|e| format!("Failed to define host_buf_get: {}", e))?;
        self.module.clear_context(&mut ctx);
        Ok(())
    }

    fn compile_host_buf_set(&mut self) -> Result<(), String> {
        let ptr_ty = self.module.target_config().pointer_type();
        let host_id = self.ensure_runtime_fn("host_buf_set")?;
        let mut ctx = self.module.make_context();
        ctx.func.signature.params.push(AbiParam::new(ptr_ty));
        ctx.func.signature.params.push(AbiParam::new(types::I64));
        ctx.func.signature.params.push(AbiParam::new(types::I64));
        ctx.func.signature.returns.push(AbiParam::new(types::I64));
        let mut func_ctx = FunctionBuilderContext::new();
        let mut builder = FunctionBuilder::new(&mut ctx.func, &mut func_ctx);
        let entry = builder.create_block();
        builder.append_block_params_for_function_params(entry);
        builder.switch_to_block(entry);
        builder.seal_block(entry);
        let list = builder.block_params(entry)[0];
        let idx = builder.block_params(entry)[1];
        let val = builder.block_params(entry)[2];
        let bad_b = builder.create_block();
        let body_b = builder.create_block();
        let zero_ptr = builder.ins().iconst(ptr_ty, 0);
        let is_null = builder.ins().icmp(IntCC::Equal, list, zero_ptr);
        builder.ins().brif(is_null, bad_b, &[], body_b, &[]);
        builder.seal_block(body_b);
        builder.switch_to_block(body_b);
        let trusted = cranelift::codegen::ir::MemFlagsData::trusted();
        let len = builder.ins().load(types::I64, trusted, list, 8);
        let zero = builder.ins().iconst(types::I64, 0);
        let is_neg = builder.ins().icmp(IntCC::SignedLessThan, idx, zero);
        let is_high = builder.ins().icmp(IntCC::SignedGreaterThanOrEqual, idx, len);
        let bad = builder.ins().bor(is_neg, is_high);
        let ok_b = builder.create_block();
        builder.ins().brif(bad, bad_b, &[], ok_b, &[]);
        builder.seal_block(ok_b);
        builder.switch_to_block(ok_b);
        let data = builder.ins().load(ptr_ty, trusted, list, 0);
        let eight = builder.ins().iconst(types::I64, 8);
        let off = builder.ins().imul(idx, eight);
        let addr = builder.ins().iadd(data, off);
        builder.ins().store(trusted, val, addr, 0);
        let zero_result = builder.ins().iconst(types::I64, 0);
        builder.ins().return_(&[zero_result]);
        builder.seal_block(bad_b);
        builder.switch_to_block(bad_b);
        let one = builder.ins().iconst(types::I64, 1);
        builder.ins().return_(&[one]);
        builder.finalize(self.module.target_config());
        self.module
            .define_function(host_id, &mut ctx)
            .map_err(|e| format!("Failed to define host_buf_set: {}", e))?;
        self.module.clear_context(&mut ctx);
        Ok(())
    }

    fn compile_host_read_file(&mut self) -> Result<(), String> {
        let ptr_ty = self.module.target_config().pointer_type();
        let host_id = self.ensure_runtime_fn("host_read_file")?;
        let create_id = self.ensure_runtime_fn("CreateFileA")?;
        let size_id = self.ensure_runtime_fn("GetFileSize")?;
        let read_id = self.ensure_runtime_fn("ReadFile")?;
        let close_id = self.ensure_runtime_fn("CloseHandle")?;
        let heap_get_id = self.ensure_runtime_fn("GetProcessHeap")?;
        let heap_alloc_id = self.ensure_runtime_fn("HeapAlloc")?;
        let heap_free_id = self.ensure_runtime_fn("HeapFree")?;
        let list_new_id = self.ensure_runtime_fn("sjm_list_new")?;

        let mut ctx = self.module.make_context();
        ctx.func.signature.params.push(AbiParam::new(ptr_ty));
        ctx.func.signature.returns.push(AbiParam::new(ptr_ty));
        let mut func_ctx = FunctionBuilderContext::new();
        let mut builder = FunctionBuilder::new(&mut ctx.func, &mut func_ctx);
        let entry = builder.create_block();
        builder.append_block_params_for_function_params(entry);
        builder.switch_to_block(entry);
        builder.seal_block(entry);
        let path_list = builder.block_params(entry)[0];
        let trusted = cranelift::codegen::ir::MemFlagsData::trusted();
        let null_ptr = builder.ins().iconst(ptr_ty, 0);
        let minus_one_ptr = builder.ins().iconst(ptr_ty, -1);
        let zero64 = builder.ins().iconst(types::I64, 0);
        let one64 = builder.ins().iconst(types::I64, 1);
        let eight64 = builder.ins().iconst(types::I64, 8);
        let zero32 = builder.ins().iconst(types::I32, 0);
        let invalid_size = builder.ins().iconst(types::I32, -1);
        let generic_read = builder.ins().iconst(types::I32, -2147483648i64);
        let share_read = builder.ins().iconst(types::I32, 1);
        let open_existing = builder.ins().iconst(types::I32, 3);
        let attr_normal = builder.ins().iconst(types::I32, 0x80);
        let heap_zero = builder.ins().iconst(types::I32, 8);

        let open_b = builder.create_block();
        let alloc_b = builder.create_block();
        let close_err_b = builder.create_block();
        let err_b = builder.create_block();
        let expand_b = builder.create_block();
        builder.append_block_param(expand_b, types::I64);
        let body_b = builder.create_block();
        let done_b = builder.create_block();

        let is_null = builder.ins().icmp(IntCC::Equal, path_list, null_ptr);
        builder.ins().brif(is_null, err_b, &[], open_b, &[]);
        builder.seal_block(open_b);
        builder.switch_to_block(open_b);
        let path_data = builder.ins().load(ptr_ty, trusted, path_list, 0);
        let path_len = builder.ins().load(types::I64, trusted, path_list, 8);
        let heap_get_path = self.module.declare_func_in_func(heap_get_id, builder.func);
        let call_heap_path = builder.ins().call(heap_get_path, &[]);
        let heap_path = builder.inst_results(call_heap_path)[0];
        let alloc_path = self.module.declare_func_in_func(heap_alloc_id, builder.func);
        let path_alloc_bytes = builder.ins().iadd(path_len, one64);
        let call_path_alloc = builder.ins().call(
            alloc_path,
            &[heap_path, heap_zero, path_alloc_bytes],
        );
        let path_bytes = builder.inst_results(call_path_alloc)[0];
        let path_pack_b = builder.create_block();
        builder.append_block_param(path_pack_b, types::I64);
        let path_path_pack_body = builder.create_block();
        let path_pack_done = builder.create_block();
        builder.ins().jump(path_pack_b, &[zero64.into()]);
        builder.switch_to_block(path_pack_b);
        let pi = builder.block_params(path_pack_b)[0];
        let pack_full = builder.ins().icmp(IntCC::SignedGreaterThanOrEqual, pi, path_len);
        builder.ins().brif(pack_full, path_pack_done, &[], path_path_pack_body, &[]);
        builder.seal_block(path_path_pack_body);
        builder.switch_to_block(path_path_pack_body);
        let src_off = builder.ins().imul(pi, eight64);
        let src_addr = builder.ins().iadd(path_data, src_off);
        let char_val = builder.ins().load(types::I64, trusted, src_addr, 0);
        let char_byte = builder.ins().ireduce(types::I8, char_val);
        let dst_addr = builder.ins().iadd(path_bytes, pi);
        builder.ins().store(trusted, char_byte, dst_addr, 0);
        let pnext = builder.ins().iadd(pi, one64);
        builder.ins().jump(path_pack_b, &[pnext.into()]);
        builder.seal_block(path_pack_b);
        builder.seal_block(path_pack_done);
        builder.switch_to_block(path_pack_done);
        let create = self.module.declare_func_in_func(create_id, builder.func);
        let call_create = builder.ins().call(
            create,
            &[
                path_bytes,
                generic_read,
                share_read,
                null_ptr,
                open_existing,
                attr_normal,
                null_ptr,
            ],
        );
        let handle = builder.inst_results(call_create)[0];
        let free_path = self.module.declare_func_in_func(heap_free_id, builder.func);
        builder.ins().call(free_path, &[heap_path, zero32, path_bytes]);
        let open_failed = builder.ins().icmp(IntCC::Equal, handle, minus_one_ptr);
        let size_or_err = builder.create_block();
        builder.ins().brif(open_failed, err_b, &[], size_or_err, &[]);
        builder.seal_block(size_or_err);
        builder.switch_to_block(size_or_err);
        let size_call = self.module.declare_func_in_func(size_id, builder.func);
        let call_size = builder.ins().call(size_call, &[handle, null_ptr]);
        let size32 = builder.inst_results(call_size)[0];
        let size_failed = builder.ins().icmp(IntCC::Equal, size32, invalid_size);
        builder.ins().brif(size_failed, close_err_b, &[], alloc_b, &[]);
        builder.seal_block(close_err_b);
        builder.switch_to_block(close_err_b);
        let close_err = self.module.declare_func_in_func(close_id, builder.func);
        builder.ins().call(close_err, &[handle]);
        builder.ins().jump(err_b, &[]);
        builder.seal_block(alloc_b);
        builder.switch_to_block(alloc_b);
        let size64 = builder.ins().uextend(types::I64, size32);
        let cap = builder.ins().iadd(size64, one64);
        let new_fn = self.module.declare_func_in_func(list_new_id, builder.func);
        let call_new = builder.ins().call(new_fn, &[cap]);
        let list = builder.inst_results(call_new)[0];
        let data = builder.ins().load(ptr_ty, trusted, list, 0);
        let heap_get = self.module.declare_func_in_func(heap_get_id, builder.func);
        let call_heap = builder.ins().call(heap_get, &[]);
        let heap = builder.inst_results(call_heap)[0];
        let alloc_fn = self.module.declare_func_in_func(heap_alloc_id, builder.func);
        let call_scratch = builder.ins().call(alloc_fn, &[heap, heap_zero, eight64]);
        let scratch = builder.inst_results(call_scratch)[0];
        let read_fn = self.module.declare_func_in_func(read_id, builder.func);
        builder
            .ins()
            .call(read_fn, &[handle, data, size32, scratch, null_ptr]);

        let size_m1 = builder.ins().isub(size64, one64);
        builder.ins().jump(expand_b, &[size_m1.into()]);
        builder.switch_to_block(expand_b);
        let i = builder.block_params(expand_b)[0];
        let is_done = builder.ins().icmp(IntCC::SignedLessThan, i, zero64);
        builder.ins().brif(is_done, done_b, &[], body_b, &[]);
        builder.seal_block(body_b);
        builder.switch_to_block(body_b);
        let byte_addr = builder.ins().iadd(data, i);
        let byte = builder.ins().load(types::I8, trusted, byte_addr, 0);
        let byte64 = builder.ins().uextend(types::I64, byte);
        let off = builder.ins().imul(i, eight64);
        let dest = builder.ins().iadd(data, off);
        builder.ins().store(trusted, byte64, dest, 8);
        let next = builder.ins().isub(i, one64);
        builder.ins().jump(expand_b, &[next.into()]);
        builder.seal_block(expand_b);
        builder.seal_block(done_b);
        builder.switch_to_block(done_b);
        builder.ins().store(trusted, zero64, data, 0);
        builder.ins().store(trusted, cap, list, 8);
        let close_ok = self.module.declare_func_in_func(close_id, builder.func);
        builder.ins().call(close_ok, &[handle]);
        let free_fn = self.module.declare_func_in_func(heap_free_id, builder.func);
        builder.ins().call(free_fn, &[heap, zero32, scratch]);
        builder.ins().return_(&[list]);
        builder.seal_block(err_b);
        builder.switch_to_block(err_b);
        let err_new = self.module.declare_func_in_func(list_new_id, builder.func);
        let call_err = builder.ins().call(err_new, &[one64]);
        let err_list = builder.inst_results(call_err)[0];
        let err_data = builder.ins().load(ptr_ty, trusted, err_list, 0);
        builder.ins().store(trusted, one64, err_data, 0);
        builder.ins().store(trusted, one64, err_list, 8);
        builder.ins().return_(&[err_list]);

        builder.finalize(self.module.target_config());
        self.module
            .define_function(host_id, &mut ctx)
            .map_err(|e| format!("Failed to define host_read_file: {}", e))?;
        self.module.clear_context(&mut ctx);
        Ok(())
    }

    fn compile_host_write_file(&mut self) -> Result<(), String> {
        let ptr_ty = self.module.target_config().pointer_type();
        let host_id = self.ensure_runtime_fn("host_write_file")?;
        let create_id = self.ensure_runtime_fn("CreateFileA")?;
        let write_id = self.ensure_runtime_fn("WriteFile")?;
        let close_id = self.ensure_runtime_fn("CloseHandle")?;
        let heap_get_id = self.ensure_runtime_fn("GetProcessHeap")?;
        let heap_alloc_id = self.ensure_runtime_fn("HeapAlloc")?;
        let heap_free_id = self.ensure_runtime_fn("HeapFree")?;

        let mut ctx = self.module.make_context();
        ctx.func.signature.params.push(AbiParam::new(ptr_ty));
        ctx.func.signature.params.push(AbiParam::new(ptr_ty));
        ctx.func.signature.returns.push(AbiParam::new(types::I64));
        let mut func_ctx = FunctionBuilderContext::new();
        let mut builder = FunctionBuilder::new(&mut ctx.func, &mut func_ctx);
        let entry = builder.create_block();
        builder.append_block_params_for_function_params(entry);
        builder.switch_to_block(entry);
        builder.seal_block(entry);
        let path_list = builder.block_params(entry)[0];
        let data_list = builder.block_params(entry)[1];
        let trusted = cranelift::codegen::ir::MemFlagsData::trusted();
        let null_ptr = builder.ins().iconst(ptr_ty, 0);
        let minus_one_ptr = builder.ins().iconst(ptr_ty, -1);
        let zero64 = builder.ins().iconst(types::I64, 0);
        let one64 = builder.ins().iconst(types::I64, 1);
        let eight64 = builder.ins().iconst(types::I64, 8);
        let zero32 = builder.ins().iconst(types::I32, 0);
        let generic_write = builder.ins().iconst(types::I32, 0x40000000);
        let create_always = builder.ins().iconst(types::I32, 2);
        let attr_normal = builder.ins().iconst(types::I32, 0x80);
        let heap_zero = builder.ins().iconst(types::I32, 8);

        let open_b = builder.create_block();
        let setup_b = builder.create_block();
        let pack_b = builder.create_block();
        builder.append_block_param(pack_b, types::I64);
        let body_b = builder.create_block();
        let write_b = builder.create_block();
        let ret_ok_b = builder.create_block();
        let ret_err_b = builder.create_block();

        let path_null = builder.ins().icmp(IntCC::Equal, path_list, null_ptr);
        let data_null = builder.ins().icmp(IntCC::Equal, data_list, null_ptr);
        let any_null = builder.ins().bor(path_null, data_null);
        builder.ins().brif(any_null, ret_err_b, &[], open_b, &[]);
        builder.seal_block(open_b);
        builder.switch_to_block(open_b);
        let path_data = builder.ins().load(ptr_ty, trusted, path_list, 0);
        let path_len = builder.ins().load(types::I64, trusted, path_list, 8);
        let heap_get_path = self.module.declare_func_in_func(heap_get_id, builder.func);
        let call_heap_path = builder.ins().call(heap_get_path, &[]);
        let heap_path = builder.inst_results(call_heap_path)[0];
        let alloc_path = self.module.declare_func_in_func(heap_alloc_id, builder.func);
        let path_alloc_bytes = builder.ins().iadd(path_len, one64);
        let call_path_alloc = builder.ins().call(
            alloc_path,
            &[heap_path, heap_zero, path_alloc_bytes],
        );
        let path_bytes = builder.inst_results(call_path_alloc)[0];
        let path_pack_b = builder.create_block();
        builder.append_block_param(path_pack_b, types::I64);
        let path_path_pack_body = builder.create_block();
        let path_pack_done = builder.create_block();
        builder.ins().jump(path_pack_b, &[zero64.into()]);
        builder.switch_to_block(path_pack_b);
        let pi = builder.block_params(path_pack_b)[0];
        let pack_full = builder.ins().icmp(IntCC::SignedGreaterThanOrEqual, pi, path_len);
        builder.ins().brif(pack_full, path_pack_done, &[], path_path_pack_body, &[]);
        builder.seal_block(path_path_pack_body);
        builder.switch_to_block(path_path_pack_body);
        let src_off = builder.ins().imul(pi, eight64);
        let src_addr = builder.ins().iadd(path_data, src_off);
        let char_val = builder.ins().load(types::I64, trusted, src_addr, 0);
        let char_byte = builder.ins().ireduce(types::I8, char_val);
        let dst_addr = builder.ins().iadd(path_bytes, pi);
        builder.ins().store(trusted, char_byte, dst_addr, 0);
        let pnext = builder.ins().iadd(pi, one64);
        builder.ins().jump(path_pack_b, &[pnext.into()]);
        builder.seal_block(path_pack_b);
        builder.seal_block(path_pack_done);
        builder.switch_to_block(path_pack_done);
        let create = self.module.declare_func_in_func(create_id, builder.func);
        let call_create = builder.ins().call(
            create,
            &[
                path_bytes,
                generic_write,
                zero32,
                null_ptr,
                create_always,
                attr_normal,
                null_ptr,
            ],
        );
        let handle = builder.inst_results(call_create)[0];
        let free_path = self.module.declare_func_in_func(heap_free_id, builder.func);
        builder.ins().call(free_path, &[heap_path, zero32, path_bytes]);
        let open_failed = builder.ins().icmp(IntCC::Equal, handle, minus_one_ptr);
        builder.ins().brif(open_failed, ret_err_b, &[], setup_b, &[]);

        builder.seal_block(setup_b);
        builder.switch_to_block(setup_b);
        let data = builder.ins().load(ptr_ty, trusted, data_list, 0);
        let len = builder.ins().load(types::I64, trusted, data_list, 8);
        let heap_get = self.module.declare_func_in_func(heap_get_id, builder.func);
        let call_heap = builder.ins().call(heap_get, &[]);
        let heap = builder.inst_results(call_heap)[0];
        let alloc_fn = self.module.declare_func_in_func(heap_alloc_id, builder.func);
        let temp_len = builder.ins().iadd(len, one64);
        let call_temp = builder.ins().call(alloc_fn, &[heap, heap_zero, temp_len]);
        let temp = builder.inst_results(call_temp)[0];
        let call_scratch = builder.ins().call(alloc_fn, &[heap, heap_zero, eight64]);
        let scratch = builder.inst_results(call_scratch)[0];

        builder.ins().jump(pack_b, &[zero64.into()]);
        builder.switch_to_block(pack_b);
        let i = builder.block_params(pack_b)[0];
        let packed = builder.ins().icmp(IntCC::SignedGreaterThanOrEqual, i, len);
        builder.ins().brif(packed, write_b, &[], body_b, &[]);
        builder.seal_block(body_b);
        builder.switch_to_block(body_b);
        let off = builder.ins().imul(i, eight64);
        let src = builder.ins().iadd(data, off);
        let val = builder.ins().load(types::I64, trusted, src, 0);
        let byte = builder.ins().ireduce(types::I8, val);
        let dst = builder.ins().iadd(temp, i);
        builder.ins().store(trusted, byte, dst, 0);
        let next = builder.ins().iadd(i, one64);
        builder.ins().jump(pack_b, &[next.into()]);
        builder.seal_block(pack_b);
        builder.seal_block(write_b);
        builder.switch_to_block(write_b);
        let len32 = builder.ins().ireduce(types::I32, len);
        let write_fn = self.module.declare_func_in_func(write_id, builder.func);
        let call_write = builder
            .ins()
            .call(write_fn, &[handle, temp, len32, scratch, null_ptr]);
        let written = builder.inst_results(call_write)[0];
        let failed = builder.ins().icmp(IntCC::Equal, written, zero32);
        let close_fn = self.module.declare_func_in_func(close_id, builder.func);
        builder.ins().call(close_fn, &[handle]);
        let free_fn = self.module.declare_func_in_func(heap_free_id, builder.func);
        builder.ins().call(free_fn, &[heap, zero32, temp]);
        builder.ins().call(free_fn, &[heap, zero32, scratch]);
        builder.ins().brif(failed, ret_err_b, &[], ret_ok_b, &[]);
        builder.seal_block(ret_ok_b);
        builder.switch_to_block(ret_ok_b);
        builder.ins().return_(&[zero64]);
        builder.seal_block(ret_err_b);
        builder.switch_to_block(ret_err_b);
        builder.ins().return_(&[one64]);

        builder.finalize(self.module.target_config());
        self.module
            .define_function(host_id, &mut ctx)
            .map_err(|e| format!("Failed to define host_write_file: {}", e))?;
        self.module.clear_context(&mut ctx);
        Ok(())
    }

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

    /// Compiles all top-level functions and startup block in a SymbolTable into the object module.
    pub fn compile_symbol_table(&mut self, table: &SymbolTable) -> Result<(), String> {
        self.records = table.records.clone();
        self.functions = table.functions.clone();
        let ptr_ty = self.module.target_config().pointer_type();

        // 1. Declare all functions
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

        // Declare startup function
        if let Some(ref startup) = table.startup {
            let mut sig = self.module.make_signature();
            if let Some(ret_ty) = Self::to_cranelift_type(ptr_ty, &startup.return_type) {
                sig.returns.push(AbiParam::new(ret_ty));
            } else {
                sig.returns.push(AbiParam::new(types::I64));
            }

            let func_id = self
                .module
                .declare_function("sjm_startup", Linkage::Export, &sig)
                .map_err(|e| format!("Failed to declare sjm_startup: {}", e))?;
            self.func_ids.insert("sjm_startup".to_string(), func_id);

            // Also declare standard C main entrypoint
            let mut main_sig = self.module.make_signature();
            main_sig.returns.push(AbiParam::new(types::I32));
            let main_id = self
                .module
                .declare_function("main", Linkage::Export, &main_sig)
                .map_err(|e| format!("Failed to declare main: {}", e))?;
            self.func_ids.insert("main".to_string(), main_id);
        }

        // 2. Define each function body
        for (name, func) in &table.functions {
            if func.body.is_some() {
                self.compile_function(name, func)?;
            }
        }

        // Define startup & main function body
        if let Some(ref startup) = table.startup {
            self.compile_startup(startup)?;
            self.compile_main_entry()?;
        }

        // If sjm_record_new was referenced/declared, compile its builtin body
        if self.func_ids.contains_key("sjm_record_new") {
            self.compile_builtin_record_new()?;
        }
        if self.func_ids.contains_key("host_buf_new")
            || self.func_ids.contains_key("host_buf_push")
            || self.func_ids.contains_key("host_buf_len")
            || self.func_ids.contains_key("host_buf_get")
            || self.func_ids.contains_key("host_buf_set")
            || self.func_ids.contains_key("host_read_file")
            || self.func_ids.contains_key("host_write_file")
        {
            self.compile_host_runtime()?;
        }

        // List literals/indexing require the list runtime to be defined in-object.
        if self.func_ids.contains_key("sjm_list_new")
            || self.func_ids.contains_key("sjm_list_push")
            || self.func_ids.contains_key("sjm_list_len")
            || self.func_ids.contains_key("sjm_list_get")
        {
            self.compile_builtin_list_runtime()?;
        }

        Ok(())
    }

    fn compile_function(&mut self, name: &str, func: &FunctionDef) -> Result<FuncId, String> {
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

        let records = self.records.clone();
        let mut compiler_ctx = FunctionCompileCtx {
            var_map,
            var_custom_types,
            loop_stack: Vec::new(),
            is_terminated: false,
            records: &records,
        };

        if let Some(ref body) = func.body {
            self.compile_block(&mut builder, &mut compiler_ctx, body)?;
        }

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

    fn compile_startup(&mut self, startup: &StartDeclDef) -> Result<FuncId, String> {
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

        let records = self.records.clone();
        let mut compiler_ctx = FunctionCompileCtx {
            var_map: HashMap::new(),
            var_custom_types: HashMap::new(),
            loop_stack: Vec::new(),
            is_terminated: false,
            records: &records,
        };

        if let Some(ref body) = startup.body {
            self.compile_block(&mut builder, &mut compiler_ctx, body)?;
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

    fn compile_main_entry(&mut self) -> Result<(), String> {
        let main_id = *self
            .func_ids
            .get("main")
            .ok_or_else(|| "main not declared".to_string())?;
        let startup_id = *self
            .func_ids
            .get("sjm_startup")
            .ok_or_else(|| "sjm_startup not declared".to_string())?;

        let exit_fn_id = self.ensure_runtime_fn("ExitProcess")?;

        let mut ctx = self.module.make_context();
        ctx.func.signature.returns.push(AbiParam::new(types::I32));

        let mut func_ctx = FunctionBuilderContext::new();
        let mut builder = FunctionBuilder::new(&mut ctx.func, &mut func_ctx);

        let entry_block = builder.create_block();
        builder.switch_to_block(entry_block);
        builder.seal_block(entry_block);

        let startup_func_ref = self.module.declare_func_in_func(startup_id, builder.func);
        let call_inst = builder.ins().call(startup_func_ref, &[]);
        let startup_res = builder.inst_results(call_inst)[0];

        let exit_code_i32 = builder.ins().ireduce(types::I32, startup_res);

        let exit_func_ref = self.module.declare_func_in_func(exit_fn_id, builder.func);
        builder.ins().call(exit_func_ref, &[exit_code_i32]);
        builder.ins().return_(&[exit_code_i32]);

        builder.finalize(self.module.target_config());
        self.module
            .define_function(main_id, &mut ctx)
            .map_err(|e| format!("Failed to define main: {}", e))?;

        self.module.clear_context(&mut ctx);
        Ok(())
    }

    fn compile_block(
        &mut self,
        builder: &mut FunctionBuilder,
        ctx: &mut FunctionCompileCtx,
        block: &BlockDef,
    ) -> Result<(), String> {
        let ptr_ty = self.module.target_config().pointer_type();
        for stmt in &block.stmts {
            if ctx.is_terminated {
                break;
            }
            self.compile_stmt(builder, ctx, ptr_ty, stmt)?;
        }
        Ok(())
    }

    fn compile_stmt(
        &mut self,
        builder: &mut FunctionBuilder,
        ctx: &mut FunctionCompileCtx,
        ptr_ty: Type,
        stmt: &StmtDef,
    ) -> Result<(), String> {
        match stmt {
            StmtDef::Let {
                name,
                is_mutable: _,
                ty,
                init,
            } => {
                let init_val = self.compile_expr(builder, ctx, ptr_ty, init)?;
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
                } else if let ExprDef::Call { func, .. } = init {
                    if let Some(f_def) = self.functions.get(func) {
                        if let HirType::Custom(ref rec_name) = f_def.return_type {
                            ctx.var_custom_types
                                .insert(name.clone(), rec_name.clone());
                        }
                    }
                }
            }
            StmtDef::Assign { target, expr } => {
                let val = self.compile_expr(builder, ctx, ptr_ty, expr)?;
                if let Some((var, _)) = ctx.var_map.get(target) {
                    builder.def_var(*var, val);
                } else {
                    return Err(format!("Undefined variable in assignment: '{}'", target));
                }
            }
            StmtDef::Return { expr } => {
                if let Some(e) = expr {
                    let val = self.compile_expr(builder, ctx, ptr_ty, e)?;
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
                let cond_val = self.compile_expr(builder, ctx, ptr_ty, condition)?;
                let cond_ty = builder.func.dfg.value_type(cond_val);
                let zero = builder.ins().iconst(cond_ty, 0);
                let is_true = builder.ins().icmp(IntCC::NotEqual, cond_val, zero);

                let then_b = builder.create_block();
                let else_b = builder.create_block();
                let merge_b = builder.create_block();

                builder.ins().brif(is_true, then_b, &[], else_b, &[]);

                builder.switch_to_block(then_b);
                builder.seal_block(then_b);
                let prev_term = ctx.is_terminated;
                ctx.is_terminated = false;
                self.compile_block(builder, ctx, then_block)?;
                let then_term = ctx.is_terminated;
                if !then_term {
                    builder.ins().jump(merge_b, &[]);
                }

                builder.switch_to_block(else_b);
                builder.seal_block(else_b);
                ctx.is_terminated = false;
                if let Some(ref oth) = otherwise_block {
                    self.compile_block(builder, ctx, oth)?;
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
                let start_val = self.compile_expr(builder, ctx, ptr_ty, start)?;
                let end_val = self.compile_expr(builder, ctx, ptr_ty, end)?;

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

                self.compile_block(builder, ctx, body)?;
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
            StmtDef::Break => {
                if let Some((_, exit_b)) = ctx.loop_stack.last() {
                    builder.ins().jump(*exit_b, &[]);
                    ctx.is_terminated = true;
                }
            }
            StmtDef::Continue => {
                if let Some((step_b, _)) = ctx.loop_stack.last() {
                    builder.ins().jump(*step_b, &[]);
                    ctx.is_terminated = true;
                }
            }
            StmtDef::Expr(e) => {
                let _ = self.compile_expr(builder, ctx, ptr_ty, e)?;
            }
            StmtDef::Block(b) => {
                self.compile_block(builder, ctx, b)?;
            }
            _ => {}
        }
        Ok(())
    }

    fn compile_expr(
        &mut self,
        builder: &mut FunctionBuilder,
        ctx: &mut FunctionCompileCtx,
        ptr_ty: Type,
        expr: &ExprDef,
    ) -> Result<Value, String> {
        match expr {
            ExprDef::LiteralInt(n) => Ok(builder.ins().iconst(types::I64, *n)),
            ExprDef::LiteralBool(b) => Ok(builder.ins().iconst(types::I64, if *b { 1 } else { 0 })),
            ExprDef::LiteralFloat(f) => {
                let val: f64 = f.parse().unwrap_or(0.0);
                Ok(builder.ins().f64const(val))
            }
            ExprDef::LiteralText(_) | ExprDef::LiteralNull => Ok(builder.ins().iconst(ptr_ty, 0)),
            ExprDef::Var(name) => {
                if let Some((var, _)) = ctx.var_map.get(name) {
                    Ok(builder.use_var(*var))
                } else {
                    Err(format!("Undefined variable '{}'", name))
                }
            }
            ExprDef::Binary { op, left, right } => {
                let lhs = self.compile_expr(builder, ctx, ptr_ty, left)?;
                let rhs = self.compile_expr(builder, ctx, ptr_ty, right)?;
                let ty = builder.func.dfg.value_type(lhs);

                if ty == types::F64 {
                    match op {
                        BinaryOp::Add => Ok(builder.ins().fadd(lhs, rhs)),
                        BinaryOp::Sub => Ok(builder.ins().fsub(lhs, rhs)),
                        BinaryOp::Mul => Ok(builder.ins().fmul(lhs, rhs)),
                        BinaryOp::Div => Ok(builder.ins().fdiv(lhs, rhs)),
                        BinaryOp::Eq => Ok(builder.ins().fcmp(FloatCC::Equal, lhs, rhs)),
                        BinaryOp::NotEq => Ok(builder.ins().fcmp(FloatCC::NotEqual, lhs, rhs)),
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
                if matches!(
                    func.as_str(),
                    "host_buf_new"
                        | "host_buf_push"
                        | "host_buf_len"
                        | "host_buf_get"
                        | "host_buf_set"
                        | "host_read_file"
                        | "host_write_file"
                ) {
                    self.ensure_runtime_fn(func)?;
                }
                let mut arg_vals = Vec::new();
                for a in args {
                    arg_vals.push(self.compile_expr(builder, ctx, ptr_ty, a)?);
                }

                if let Some(func_id) = self.func_ids.get(func) {
                    let local_callee = self.module.declare_func_in_func(*func_id, builder.func);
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
            ExprDef::RecordInit {
                record_name,
                fields,
            } => {
                let total_fields = if let Some(rec) = ctx.records.get(record_name) {
                    rec.fields.len()
                } else {
                    fields.len()
                };

                let callee_rec = self.ensure_runtime_fn("sjm_record_new")?;
                let local_rec = self.module.declare_func_in_func(callee_rec, builder.func);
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
                    let fval = self.compile_expr(builder, ctx, ptr_ty, fexpr)?;
                    let offset = (field_idx * 8) as i32;
                    builder
                        .ins()
                        .store(cranelift::codegen::ir::MemFlagsData::trusted(), fval, rec_ptr, offset);
                }

                Ok(rec_ptr)
            }
            ExprDef::FieldAccess { target, field } => {
                let rec_ptr = self.compile_expr(builder, ctx, ptr_ty, target)?;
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
                    .load(types::I64, cranelift::codegen::ir::MemFlagsData::trusted(), rec_ptr, offset))
            }
            ExprDef::ListLit { elements, .. } => {
                let new_id = self.ensure_runtime_fn("sjm_list_new")?;
                let local_new = self.module.declare_func_in_func(new_id, builder.func);
                let cap = builder.ins().iconst(types::I64, elements.len() as i64);
                let call_new = builder.ins().call(local_new, &[cap]);
                let list_ptr = builder.inst_results(call_new)[0];
                let push_id = self.ensure_runtime_fn("sjm_list_push")?;
                let local_push = self.module.declare_func_in_func(push_id, builder.func);
                for elem in elements {
                    let v = self.compile_expr(builder, ctx, ptr_ty, elem)?;
                    builder.ins().call(local_push, &[list_ptr, v]);
                }
                Ok(list_ptr)
            }
            ExprDef::Index { target, index } => {
                let list_ptr = self.compile_expr(builder, ctx, ptr_ty, target)?;
                let idx = self.compile_expr(builder, ctx, ptr_ty, index)?;
                let get_id = self.ensure_runtime_fn("sjm_list_get")?;
                let local_get = self.module.declare_func_in_func(get_id, builder.func);
                let call_get = builder.ins().call(local_get, &[list_ptr, idx]);
                Ok(builder.inst_results(call_get)[0])
            }
            _ => Ok(builder.ins().iconst(types::I64, 0)),
        }
    }

    /// Emits the native object file bytes.
    pub fn emit_object(self) -> Result<Vec<u8>, String> {
        let product = self.module.finish();
        let bytes = product
            .emit()
            .map_err(|e| format!("Failed to emit native object: {}", e))?;
        Ok(bytes)
    }

    /// Compiles an HIR SymbolTable to a native object file on disk and links it into an independent executable.
    pub fn compile_and_link(
        table: &SymbolTable,
        obj_path: &Path,
        exe_path: &Path,
    ) -> Result<(), String> {
        let mut compiler = Self::new()?;
        compiler.compile_symbol_table(table)?;
        let obj_bytes = compiler.emit_object()?;

        if let Some(parent) = obj_path.parent() {
            fs::create_dir_all(parent).map_err(|e| e.to_string())?;
        }
        fs::write(obj_path, &obj_bytes).map_err(|e| format!("Write object failed: {}", e))?;

        // Link the object into executable
        link_object(obj_path, exe_path)?;

        Ok(())
    }
}

struct FunctionCompileCtx<'a> {
    var_map: HashMap<String, (Variable, Type)>,
    var_custom_types: HashMap<String, String>,
    loop_stack: Vec<(Block, Block)>,
    is_terminated: bool,
    records: &'a HashMap<String, RecordDef>,
}

/// Links a native COFF object file into a standalone Windows executable.
pub fn link_object(obj_path: &Path, exe_path: &Path) -> Result<(), String> {
    let (linker, mut extra_args) = find_linker()?;

    if let Some(parent) = exe_path.parent() {
        fs::create_dir_all(parent).map_err(|e| e.to_string())?;
    }

    let mut cmd = Command::new(&linker);
    for arg in extra_args.drain(..) {
        cmd.arg(arg);
    }

    // Windows PE Linker configuration (with /Brepro for deterministic, bit-identical reproducible builds)
    let out_arg = format!("/out:{}", exe_path.display());
    cmd.arg(obj_path)
        .arg(&out_arg)
        .arg("/subsystem:console")
        .arg("/entry:main")
        .arg("/Brepro")
        .arg("kernel32.lib");

    // Add Windows Kit / MSVC library search paths if available
    let msvc_lib_dir = PathBuf::from(r#"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Tools\MSVC\14.44.35207\lib\x64"#);
    if msvc_lib_dir.exists() {
        cmd.arg(format!("/libpath:{}", msvc_lib_dir.display()));
    }
    let ucrt_lib_dir = PathBuf::from(r#"C:\Program Files (x86)\Windows Kits\10\Lib\10.0.26100.0\ucrt\x64"#);
    if ucrt_lib_dir.exists() {
        cmd.arg(format!("/libpath:{}", ucrt_lib_dir.display()));
    }
    let um_lib_dir = PathBuf::from(r#"C:\Program Files (x86)\Windows Kits\10\Lib\10.0.26100.0\um\x64"#);
    if um_lib_dir.exists() {
        cmd.arg(format!("/libpath:{}", um_lib_dir.display()));
    }

    let output = cmd
        .output()
        .map_err(|e| format!("Failed to execute linker {:?}: {}", linker, e))?;

    if !output.status.success() {
        let stderr = String::from_utf8_lossy(&output.stderr);
        let stdout = String::from_utf8_lossy(&output.stdout);
        return Err(format!(
            "Linking failed with code {:?}:\nSTDOUT: {}\nSTDERR: {}",
            output.status.code(),
            stdout,
            stderr
        ));
    }

    Ok(())
}

/// Discovers the path to rust-lld or MSVC link.exe
pub fn find_linker() -> Result<(PathBuf, Vec<String>), String> {
    // 1. Try rust-lld in active Rust toolchain
    if let Ok(sysroot_out) = Command::new("rustc").arg("--print").arg("sysroot").output() {
        if sysroot_out.status.success() {
            let sysroot = String::from_utf8_lossy(&sysroot_out.stdout).trim().to_string();
            let rust_lld = Path::new(&sysroot)
                .join("lib")
                .join("rustlib")
                .join("x86_64-pc-windows-msvc")
                .join("bin")
                .join("rust-lld.exe");
            if rust_lld.exists() {
                return Ok((rust_lld, vec!["-flavor".to_string(), "link".to_string()]));
            }
        }
    }

    // 2. Try MSVC link.exe if present
    let msvc_default = PathBuf::from(r#"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Tools\MSVC\14.44.35207\bin\Hostx64\x64\link.exe"#);
    if msvc_default.exists() {
        return Ok((msvc_default, vec![]));
    }

    Err("No compatible Windows linker (rust-lld or MSVC link.exe) found".to_string())
}

#[cfg(test)]
mod tests {
    use super::*;
    use cranelift_object::object::{self, Object, ObjectSection, ObjectSymbol};
    use sajimora_hir::{BlockDef, ExprDef, HirType, PrimitiveType, StartDeclDef, StmtDef, SymbolTable};

    #[test]
    fn test_native_object_emission_coff_x86_64() {
        let mut table = SymbolTable::default();
        table.has_startup = true;
        table.startup = Some(StartDeclDef {
            is_service: false,
            permissions: Vec::new(),
            return_type: HirType::Primitive(PrimitiveType::Int),
            body: Some(BlockDef {
                stmts: vec![StmtDef::Return {
                    expr: Some(ExprDef::LiteralInt(42)),
                }],
            }),
        });

        let mut compiler = NativeObjectCompiler::new().expect("Init NativeObjectCompiler");
        compiler
            .compile_symbol_table(&table)
            .expect("Compile symbol table");

        let obj_bytes = compiler.emit_object().expect("Emit native object bytes");
        assert!(!obj_bytes.is_empty(), "Object bytes should not be empty");

        // Parse with 'object' crate to verify PE/COFF layout
        let obj_file = object::File::parse(&*obj_bytes).expect("Parse COFF object file");
        assert_eq!(obj_file.format(), object::BinaryFormat::Coff);
        assert_eq!(obj_file.architecture(), object::Architecture::X86_64);

        // Verify sections
        let section_names: Vec<_> = obj_file.sections().filter_map(|s| s.name().ok()).collect();
        assert!(
            section_names.iter().any(|name| name.starts_with(".text")),
            "Object file must contain .text section: {:?}",
            section_names
        );

        // Verify symbols
        let symbol_names: Vec<_> = obj_file.symbols().filter_map(|s| s.name().ok()).collect();
        assert!(
            symbol_names.contains(&"main"),
            "COFF symbol table must export 'main': {:?}",
            symbol_names
        );
        assert!(
            symbol_names.contains(&"sjm_startup"),
            "COFF symbol table must export 'sjm_startup': {:?}",
            symbol_names
        );
    }

    #[test]
    fn test_native_object_link_and_run() {
        let mut table = SymbolTable::default();
        table.has_startup = true;
        table.startup = Some(StartDeclDef {
            is_service: false,
            permissions: Vec::new(),
            return_type: HirType::Primitive(PrimitiveType::Int),
            body: Some(BlockDef {
                stmts: vec![StmtDef::Return {
                    expr: Some(ExprDef::LiteralInt(42)),
                }],
            }),
        });

        let target_dir = PathBuf::from("target/native_test");
        fs::create_dir_all(&target_dir).unwrap();
        let obj_path = target_dir.join("test_app.obj");
        let exe_path = target_dir.join("test_app.exe");

        let link_res = NativeObjectCompiler::compile_and_link(&table, &obj_path, &exe_path);
        assert!(link_res.is_ok(), "Linking failed: {:?}", link_res);
        assert!(exe_path.exists(), "Executable file was not created");

        // Execute the native binary independently
        let run_status = Command::new(&exe_path)
            .status()
            .expect("Failed to execute native executable");
        assert_eq!(
            run_status.code(),
            Some(42),
            "Native standalone binary must exit cleanly with code 42"
        );
    }
}

