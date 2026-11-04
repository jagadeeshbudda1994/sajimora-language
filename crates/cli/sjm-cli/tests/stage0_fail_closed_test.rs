use std::fs;
use std::path::{Path, PathBuf};
use std::process::{Command, Output};

fn sjm() -> &'static str {
    env!("CARGO_BIN_EXE_sjm")
}

fn temp_dir(name: &str) -> PathBuf {
    let dir = std::env::temp_dir().join(format!("sjm-stage0-{}-{}", std::process::id(), name));
    fs::create_dir_all(&dir).expect("create temp dir");
    dir
}

fn write_source(dir: &Path, name: &str, contents: &str) -> PathBuf {
    let path = dir.join(name);
    fs::write(&path, contents).expect("write source");
    path
}

fn run(args: &[&str], cwd: &Path) -> Output {
    Command::new(sjm())
        .args(args)
        .current_dir(cwd)
        .output()
        .expect("run sjm")
}

fn text(output: &Output) -> String {
    format!(
        "{}\n{}",
        String::from_utf8_lossy(&output.stdout),
        String::from_utf8_lossy(&output.stderr)
    )
}

const PARSE_ERROR: &str = "import other\n\nto start application -> returns Int:\n    return 7\n";
const TYPE_ERROR: &str = "to f with a as Int -> returns Int:\n    return \"not an int\"\n";
const VALID: &str = "to start application -> returns Int:\n    return 7\n";

#[test]
fn test_run_rejects_parse_errors_without_execution() {
    let dir = temp_dir("run-parse");
    let source = write_source(&dir, "parse_error.sjm", PARSE_ERROR);

    let check = run(&["check", source.to_str().unwrap()], &dir);
    assert_ne!(check.status.code(), Some(0), "check must reject parse errors");

    let out = run(&["run", source.to_str().unwrap()], &dir);
    let log = text(&out);
    assert_ne!(out.status.code(), Some(0), "run must fail on parse errors");
    assert!(
        !log.contains("Exit Status Code:") && !log.contains("Native Execution Result"),
        "run must not execute after a parse error:\n{}",
        log
    );
}

#[test]
fn test_run_rejects_type_errors_without_execution() {
    let dir = temp_dir("run-type");
    let source = write_source(&dir, "type_error.sjm", TYPE_ERROR);

    let out = run(&["run", source.to_str().unwrap()], &dir);
    let log = text(&out);
    assert_ne!(out.status.code(), Some(0), "run must fail on type errors");
    assert!(
        !log.contains("Exit Status Code:") && !log.contains("Native Execution Result"),
        "run must not execute after a type error:\n{}",
        log
    );
}

#[test]
fn test_run_executes_valid_program() {
    let dir = temp_dir("run-valid");
    let source = write_source(&dir, "valid.sjm", VALID);
    let out = run(&["run", source.to_str().unwrap()], &dir);
    let log = text(&out);
    assert_eq!(out.status.code(), Some(0), "valid run should succeed:\n{}", log);
    assert!(
        log.contains("Exit Status Code:") && log.contains('7'),
        "valid program must execute and report exit code 7:\n{}",
        log
    );
}

#[test]
fn test_build_fails_closed_for_invalid_sources() {
    let dir = temp_dir("build-invalid");
    for (name, source) in [("parse", PARSE_ERROR), ("type", TYPE_ERROR)] {
        let src = write_source(&dir, &format!("{name}.sjm"), source);
        let exe = dir.join(format!("{name}.exe"));
        let out = run(
            &["build", src.to_str().unwrap(), "-o", exe.to_str().unwrap()],
            &dir,
        );
        assert_ne!(
            out.status.code(),
            Some(0),
            "build must fail for {name}: {}",
            text(&out)
        );
        assert!(!exe.exists(), "build must not emit an executable for {name}");
    }
}

#[test]
fn test_build_produces_executable_for_valid_source() {
    let dir = temp_dir("build-valid");
    let src = write_source(&dir, "valid.sjm", VALID);
    let exe = dir.join("valid.exe");
    let out = run(
        &["build", src.to_str().unwrap(), "-o", exe.to_str().unwrap()],
        &dir,
    );
    assert!(
        out.status.success() && exe.exists(),
        "build failed:\n{}",
        text(&out)
    );
    let executed = Command::new(&exe).output().expect("run built executable");
    assert_eq!(executed.status.code(), Some(7));
}
