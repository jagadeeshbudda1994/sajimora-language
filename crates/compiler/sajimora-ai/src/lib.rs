pub mod expand;
pub mod gate;
pub mod grounding;
pub mod knowledge_governor;
pub mod slot_tagger;

pub use expand::ExpandEngine;
pub use gate::TruthGate;
pub use grounding::Grounder;
pub use knowledge_governor::{FilteringVerdict, KnowledgeGovernor, KnowledgeLevel};
pub use slot_tagger::{IntentAction, IntentSlots, SlotTagger};

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_slot_tagging_get_route() {
        let prompt = "?> get user by id from \"/api/users/{id}\" or fail with 404";
        let slots = SlotTagger::extract_slots(prompt);
        assert_eq!(slots.action, IntentAction::Get);
        assert_eq!(slots.entity, "user");
        assert_eq!(slots.http_method, Some("GET".to_string()));
        assert_eq!(slots.route_path, Some("\"/api/users/{id}\"".to_string()));
        assert_eq!(slots.param_name, Some("id".to_string()));
        assert_eq!(slots.error_status, Some(404));
    }

    #[test]
    fn test_slot_tagging_create_route() {
        let prompt = "?> create user with body as User -> returns User or fail with 409";
        let slots = SlotTagger::extract_slots(prompt);
        assert_eq!(slots.action, IntentAction::Create);
        assert_eq!(slots.entity, "user");
        assert_eq!(slots.http_method, Some("POST".to_string()));
        assert_eq!(slots.error_status, Some(409));
    }

    #[test]
    fn test_expand_engine_e2e() {
        let sjm_with_intent = r#"
define choices for Role:
    Admin, Member

define choices for AccountStatus:
    Active, Suspended

define schema User version 1:
    id is UUID
    email is Email

define error ApiError:
    NotFound(message is Text) with status 404
    Conflict(message is Text) with status 409

define service UserService using database as db (read, write):
    ?> get user by id from "/api/users/{id}" or fail with 404
"#;

        let (expanded, count) =
            ExpandEngine::expand_source(sjm_with_intent, "test.sjm").expect("Expansion failed");
        assert_eq!(count, 1);
        assert!(!expanded.contains("?>"));
        assert!(expanded.contains(
            "to get user from GET \"/api/users/{id: UUID}\" -> returns User or ApiError:"
        ));
        assert!(expanded.contains("find record in db.users where id is id into found_user"));
        assert!(expanded.contains("otherwise fail with ApiError.NotFound(\"User not found\")"));
    }
}
