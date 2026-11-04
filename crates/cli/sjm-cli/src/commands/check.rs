use sajimora_ai::ExpandEngine;
use sajimora_contract::{ContractArtifactEnvelope, Verdict, VerdictAuthority};
use sajimora_parser::parse;
use serde::Serialize;
use std::fs;
use std::path::{Path, PathBuf};

#[derive(Serialize)]
pub struct CheckReport {
    pub file: String,
    pub success: bool,
    pub parse_errors: Vec<String>,
    pub type_errors: Vec<String>,
    pub warnings: Vec<String>,
    pub unexpanded_intents: Vec<String>,
    pub contract_verdict: String,
    pub contract_violations: Vec<String>,
}

pub fn execute(file: String, target: Option<String>, json: bool) -> miette::Result<()> {
    if let Some(ref t) = target {
        if t != "standalone" && t != "service" {
            return Err(miette::miette!(
                "Invalid target '{}'. Valid options are: 'standalone', 'service'",
                t
            ));
        }
    }
    let path = Path::new(&file);
    let content = fs::read_to_string(path)
        .map_err(|e| miette::miette!("Failed to read file '{}': {}", file, e))?;

    let mut report = CheckReport {
        file: file.clone(),
        success: true,
        parse_errors: Vec::new(),
        type_errors: Vec::new(),
        warnings: Vec::new(),
        unexpanded_intents: Vec::new(),
        contract_verdict: "PASS".to_string(),
        contract_violations: Vec::new(),
    };

    // 1. Fail-Closed CI Gate: Detect Unexpanded Inline Intent Blocks [E042]
    let unexpanded = ExpandEngine::find_unexpanded_intents(&content);
    if !unexpanded.is_empty() {
        report.success = false;
        for (line_no, line_text) in &unexpanded {
            report.unexpanded_intents.push(format!(
                "FATAL ERROR [E042]: Unexpanded intent block at {}:{}: {}",
                file,
                line_no,
                line_text.trim()
            ));
        }
    }

    // 2. Syntax & CST Parse Check
    let (_tree, parse_errors) = parse(&content);
    if !parse_errors.is_empty() {
        report.success = false;
        report.parse_errors = parse_errors.iter().map(|e| format!("{:?}", e)).collect();
    }

    // 3. HIR Lowering & Semantic Type / Capability Check
    let db = sajimora_hir::Database::default();
    let source_file = sajimora_hir::SourceFile::new(&db, file.clone(), content);
    let table = sajimora_hir::lower_hir_query(&db, source_file);

    let (type_errors, type_warnings) =
        sajimora_types::TypeChecker::new(&table).check_with_warnings();
    if !type_errors.is_empty() {
        report.success = false;
        report.type_errors = type_errors.iter().map(|e| format!("{}", e)).collect();
    }
    if !type_warnings.is_empty() {
        report.warnings = type_warnings.iter().map(|w| format!("{}", w)).collect();
    }

    // 4. Bidirectional Wire Contract Lock Verification (Gate 2)
    let is_standalone = target.as_deref() == Some("standalone");
    if !is_standalone || !table.services.is_empty() {
        let lock_path = PathBuf::from(".sajimora/contract.lock");
        let existing_envelope: Option<ContractArtifactEnvelope> = if lock_path.exists() {
            fs::read_to_string(&lock_path)
                .ok()
                .and_then(|data| serde_json::from_str(&data).ok())
        } else {
            None
        };

        let verdict = VerdictAuthority::evaluate_evolution(&table, existing_envelope.as_ref());
        match &verdict {
            Verdict::Pass => {}
            Verdict::Fail(violations) => {
                report.success = false;
                report.contract_verdict = "FAIL".to_string();
                report.contract_violations = violations.iter().map(|v| format!("{}", v)).collect();
            }
            Verdict::Inconclusive(msg) => {
                report.success = false;
                report.contract_verdict = "INCONCLUSIVE".to_string();
                report.contract_violations.push(msg.clone());
            }
        }
    }

    if json {
        println!("{}", serde_json::to_string_pretty(&report).unwrap_or_default());
    } else if report.success {
        if report.warnings.is_empty() {
            println!(
                "[OK] {}: Syntax, types, capabilities, and contracts verified with 0 errors.",
                file
            );
        } else {
            println!(
                "[OK] {}: Syntax, types, capabilities, and contracts verified with 0 errors ({} warning(s)):",
                file,
                report.warnings.len()
            );
            for w in &report.warnings {
                println!("  • [Warning] {}", w);
            }
        }
    } else {
        eprintln!("[FAIL] {} failed verification:\n", file);
        for intent in &report.unexpanded_intents {
            eprintln!("{}", intent);
            eprintln!(
                "Hint: Run 'sjm expand {}' and commit the verified code. Unexpanded intents are rejected in production builds.\n",
                file
            );
        }
        for err in &report.parse_errors {
            eprintln!("  • [Syntax] {}", err);
        }
        for err in &report.type_errors {
            eprintln!("  • [Type/Cap] {}", err);
        }
        for w in &report.warnings {
            eprintln!("  • [Warning] {}", w);
        }
        for err in &report.contract_violations {
            eprintln!("  • [Contract] {}", err);
        }
        std::process::exit(1);
    }

    Ok(())
}

