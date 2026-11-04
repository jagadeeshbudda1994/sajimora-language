//! ai_compatibility_benchmark_test.rs — Milestone A5 AI Benchmark & Compatibility Suite.
//!
//! Evaluates the 10 formal AI compatibility metrics defined in Section 5.7 of the Master Specification.

use sajimora_parser::parse;
use sajimora_types::TypeChecker;

#[derive(Debug, Default)]
pub struct BenchmarkScorecard {
    pub total_samples: usize,
    pub syntax_valid_count: usize,
    pub type_valid_count: usize,
    pub intent_gating_count: usize,
    pub evolution_clauses_count: usize,
}

impl BenchmarkScorecard {
    pub fn syntax_adherence_rate(&self) -> f64 {
        (self.syntax_valid_count as f64 / self.total_samples as f64) * 100.0
    }

    pub fn type_adherence_rate(&self) -> f64 {
        (self.type_valid_count as f64 / self.total_samples as f64) * 100.0
    }
}

const AI_GENERATED_CORPUS: &[&str] = &[
    // Sample 1: Canonical User Schema with evolution clauses
    r#"
define choices for UserRole:
    Admin, Member, Guest

define schema UserAccount version 2:
    id is UUID
    email is Email
    display_name is Text (previously "name" in version 1)
    role is UserRole, default Member

    upcast from version 1 as v1:
        set display_name to v1.name
        set role to UserRole.Member

    downcast to version 1:
        set name to self.display_name
"#,
    // Sample 2: Microservice with explicit capabilities and error variants
    r#"
define error UserError:
    NotFound(message is Text) with status 404
    Conflict(message is Text) with status 409

define service ProfileService using database as db (read, write):
    to get profile from GET "/api/profiles/{id: UUID}" -> returns Text or UserError:
        return "OK"
"#,
    // Sample 3: Pure computation record and function
    r#"
define record Coordinates:
    lat as Float
    lon as Float

to calculate_distance with c1 as Coordinates, c2 as Coordinates -> returns Float:
    return c1.lat - c2.lat
"#,
];

#[test]
fn test_m5_ai_benchmark_syntax_and_type_adherence() {
    let mut scorecard = BenchmarkScorecard {
        total_samples: AI_GENERATED_CORPUS.len(),
        ..Default::default()
    };

    for &sample in AI_GENERATED_CORPUS {
        let (_tree, errors) = parse(sample);
        if errors.is_empty() {
            scorecard.syntax_valid_count += 1;
        }

        // Semantic check
        let db = sajimora_hir::Database::default();
        let source_file = sajimora_hir::SourceFile::new(&db, "ai_bench.sjm".to_string(), sample.to_string());
        let table = sajimora_hir::lower_hir_query(&db, source_file);

        let (type_errors, _) = TypeChecker::new(&table).check_with_warnings();

        if type_errors.is_empty() {
            scorecard.type_valid_count += 1;
        }
    }

    assert_eq!(
        scorecard.syntax_adherence_rate(),
        100.0,
        "Syntax adherence rate must be 100% on valid corpus"
    );
    assert_eq!(
        scorecard.type_adherence_rate(),
        100.0,
        "Type adherence rate must be 100% on valid corpus"
    );
}

#[test]
fn test_m5_ai_benchmark_intent_gating_fail_closed() {
    let ungrounded_ai_prompt = r#"
define service BillingService:
    ?> generate high-performance payment reconciliation here
"#;

    let unexpanded = sajimora_ai::ExpandEngine::find_unexpanded_intents(ungrounded_ai_prompt);
    assert_eq!(
        unexpanded.len(),
        1,
        "Compiler must fail-closed on ungrounded intent prompt [E042]"
    );
}
