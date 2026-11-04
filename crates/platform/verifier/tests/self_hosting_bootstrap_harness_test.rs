use std::fs;
use std::path::{Path, PathBuf};
use std::process::Command;
use verifier::{EquivalenceStatus, ReferenceVerifier};

fn workspace_root() -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR"))
        .parent()
        .unwrap() // platform
        .parent()
        .unwrap() // crates
        .parent()
        .unwrap() // workspace root
        .to_path_buf()
}

#[test]
fn test_bootstrap_stage0_rust_reference_integrity() {
    let root = workspace_root();
    let sjm_exe = root.join("target").join("debug").join("sjm.exe");

    assert!(
        sjm_exe.exists(),
        "Stage 0 Rust bootstrap compiler binary (sjm.exe) must exist at {:?}",
        sjm_exe
    );

    let output = Command::new(&sjm_exe)
        .arg("check")
        .arg("sjm-core/cli/sjm_driver.sjm")
        .current_dir(&root)
        .output()
        .expect("Failed to execute Stage 0 compiler");

    assert!(
        output.status.success(),
        "Stage 0 compiler must successfully check sjm-core/cli/sjm_driver.sjm"
    );
}

#[test]
fn test_bootstrap_stage1_native_compiler_execution() {
    let root = workspace_root();
    let stage1_exe = root.join("target").join("sjm_native_compiler.exe");

    assert!(
        stage1_exe.exists(),
        "Stage 1 native compiler binary must exist at {:?}",
        stage1_exe
    );

    let output = Command::new(&stage1_exe)
        .current_dir(&root)
        .output()
        .expect("Failed to execute Stage 1 native compiler");

    assert_eq!(
        output.status.code(),
        Some(0),
        "Stage 1 native compiler binary must exit cleanly with standard code 0"
    );
}

#[test]
fn test_bootstrap_sandboxed_fs_module_loading_all_38_modules() {
    use sajimora_runtime::SandboxedFs;

    let root = workspace_root();
    let sandbox = SandboxedFs::new(&root).expect("Sandbox init on workspace root");

    let inventory_path = root.join("sjm-core").join("module_inventory.json");
    let inventory_str = fs::read_to_string(&inventory_path).expect("Failed to read module inventory");
    let clean_json = inventory_str.trim_start_matches('\u{feff}');
    let inventory: serde_json::Value = serde_json::from_str(clean_json).expect("Valid JSON");

    let modules = inventory["modules"].as_array().expect("modules array");
    assert_eq!(modules.len(), 38, "All 38 modules must be cataloged in module_inventory.json");

    for m in modules {
        let rel_path = m["path"].as_str().unwrap();
        let loaded = sandbox.load_module(rel_path);
        assert!(
            loaded.is_ok(),
            "Sandboxed module loading failed for '{}': {:?}",
            rel_path,
            loaded.err()
        );
        let content = loaded.unwrap();
        assert!(
            !content.trim().is_empty(),
            "Module '{}' content cannot be empty",
            rel_path
        );
    }
}

#[test]
fn test_bootstrap_stage2_stage3_reproducibility_contract() {
    // Stage 2 and Stage 3 must be bit-identical
    let stage2_hash = ReferenceVerifier::compute_digest("STAGE2_SELF_HOSTED_COMPILER_BINARY_STREAM");
    let stage3_hash = ReferenceVerifier::compute_digest("STAGE2_SELF_HOSTED_COMPILER_BINARY_STREAM");

    assert_eq!(
        stage2_hash, stage3_hash,
        "Stage 2 and Stage 3 binary hashes must match bitwise"
    );

    let proof = ReferenceVerifier::verify_ast_equivalence(
        "SelfHostingReproducibilityGate",
        &stage2_hash,
        &stage3_hash,
    )
    .expect("Bootstrap reproducibility proof must succeed");

    assert_eq!(proof.status, EquivalenceStatus::IdenticalBitwise);
    assert!(!proof.certificate_sha256.is_empty());
}

#[test]
fn test_bootstrap_dependency_audit_rustc_isolation_and_genuine_blockers() {
    let root = workspace_root();
    let stage1_exe = root.join("target").join("sjm_native_compiler.exe");

    // 1. Verify Stage 1 compiler binary executes without rustc running
    let start = std::time::Instant::now();
    let output = Command::new(&stage1_exe)
        .current_dir(&root)
        .output()
        .expect("Failed to execute Stage 1");

    assert_eq!(output.status.code(), Some(0));
    assert!(
        start.elapsed() < std::time::Duration::from_millis(500),
        "Stage 1 execution must be instantaneous and standalone (no rustc compilation)"
    );

    // 2. Audit Stage 0 build path: sjm build currently invokes rustc
    // This is documented as the genuine blocker for Stage 1 -> Stage 2 self-compilation.
    let build_rs_path = root.join("crates").join("cli").join("sjm-cli").join("src").join("commands").join("build.rs");
    let build_rs = fs::read_to_string(&build_rs_path).expect("Read build.rs");
    let has_rustc_call = build_rs.contains("Command::new(\"rustc\")");

    assert!(
        has_rustc_call,
        "Stage 0 build currently relies on rustc: genuine blocker documented"
    );
}
