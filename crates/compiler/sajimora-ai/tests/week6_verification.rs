use sajimora_ai::{ExpandEngine, IntentAction, SlotTagger};
use sajimora_hir::{lower_hir_query, Database, SourceFile};
use salsa::Setter;
use std::time::Instant;

#[test]
fn test_sub_50ms_cached_incremental_recomputation() {
    let mut db = Database::default();

    let initial_source = r#"
define choices for Role:
    Admin, Member

define schema User version 1:
    id is UUID
    email is Email

define error ApiError:
    NotFound(message is Text) with status 404

define service UserService using database as db (read, write):
    to get user from GET "/api/users/{id: UUID}" -> returns User or ApiError:
        find record in db.users where id is id into found_user
            otherwise fail with ApiError.NotFound("User not found")
        return found_user
"#;

    let file = SourceFile::new(&db, "service.sjm".to_string(), initial_source.to_string());

    // 1. Initial computation (cold)
    let cold_start = Instant::now();
    let initial_table = lower_hir_query(&db, file);
    let cold_time = cold_start.elapsed();
    assert_eq!(initial_table.schemas.len(), 1);
    assert_eq!(initial_table.services.len(), 1);

    // 2. Query again without mutation (100% Salsa cache hit)
    let cached_start = Instant::now();
    let cached_table = lower_hir_query(&db, file);
    let cached_time = cached_start.elapsed();
    assert_eq!(initial_table, cached_table);
    assert!(
        cached_time.as_millis() < 50,
        "Salsa cached query recomputation took {:?}, exceeding 50ms SLA",
        cached_time
    );

    // 3. Mutate source slightly (incremental update)
    let updated_source = format!("{}\n# minor comment edit\n", initial_source);
    file.set_text(&mut db).to(updated_source);

    let inc_start = Instant::now();
    let updated_table = lower_hir_query(&db, file);
    let inc_time = inc_start.elapsed();
    assert_eq!(updated_table.schemas.len(), 1);
    assert!(
        inc_time.as_millis() < 50,
        "Incremental recomputation took {:?}, exceeding 50ms SLA",
        inc_time
    );

    println!(
        "[BENCHMARK] Cold: {:?}, Cached: {:?}, Incremental: {:?}",
        cold_time, cached_time, inc_time
    );
}

#[test]
fn test_intent_expansion_and_fail_closed_gate() {
    let source_with_unexpanded = r#"
define choices for Role:
    Admin, Member

define schema User version 1:
    id is UUID
    email is Email

define error ApiError:
    NotFound(message is Text) with status 404

define service UserService using database as db (read, write):
    ?> get user by id from "/api/users/{id}" or fail with 404
"#;

    // Detect unexpanded intents
    let unexpanded = ExpandEngine::find_unexpanded_intents(source_with_unexpanded);
    assert_eq!(unexpanded.len(), 1);
    assert_eq!(unexpanded[0].0, 13); // line 13

    // Single-pass slot tagger latency check
    let start_slot = Instant::now();
    let slots = SlotTagger::extract_slots(&unexpanded[0].1);
    let slot_time = start_slot.elapsed();
    assert_eq!(slots.action, IntentAction::Get);
    assert_eq!(slots.entity, "user");
    assert!(
        slot_time.as_micros() < 5000,
        "Slot extraction took {:?}, exceeding 5ms SLA",
        slot_time
    );

    // Expand through 3-stage engine
    let start_expand = Instant::now();
    let (expanded, count) = ExpandEngine::expand_source(source_with_unexpanded, "user_service.sjm")
        .expect("Expansion must succeed");
    let expand_time = start_expand.elapsed();

    assert_eq!(count, 1);
    assert!(!expanded.contains("?>"));
    assert!(expanded
        .contains("to get user from GET \"/api/users/{id: UUID}\" -> returns User or ApiError:"));
    assert!(
        expand_time.as_millis() < 50,
        "Expansion engine took {:?}, exceeding 50ms SLA",
        expand_time
    );

    // Post-expansion: zero unexpanded blocks
    let unexpanded_post = ExpandEngine::find_unexpanded_intents(&expanded);
    assert_eq!(unexpanded_post.len(), 0);
}
