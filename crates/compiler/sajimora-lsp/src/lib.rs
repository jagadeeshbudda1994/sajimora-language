pub mod analysis;
pub mod diagnostics;
pub mod protocol;
pub mod server;

pub use analysis::AnalysisEngine;
pub use diagnostics::DiagnosticEngine;
pub use protocol::{CodeAction, Diagnostic, Hover, Position, Range};
pub use server::LspServer;

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    #[test]
    fn test_lsp_diagnostics_unexpanded_intent() {
        let code = r#"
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

        let diags = DiagnosticEngine::compute_diagnostics(code, "test://service.sjm");
        assert_eq!(diags.len(), 1);
        assert_eq!(diags[0].code, Some("E042".to_string()));
        assert_eq!(diags[0].severity, 2); // Warning
        assert!(diags[0].message.contains("Unexpanded intent block"));
    }

    #[test]
    fn test_lsp_hover_schema_and_choice() {
        let code = r#"
define choices for Role:
    Admin, Member

define schema User version 1:
    id is UUID
    email is Email
"#;

        // Hover over "User" on line 4 (define schema User version 1:)
        let hover_user = AnalysisEngine::compute_hover(
            code,
            "test://service.sjm",
            Position {
                line: 4,
                character: 15,
            },
        );
        assert!(hover_user.is_some());
        let val = hover_user.unwrap().contents.value;
        assert!(val.contains("### Schema `User` (version 1)"));
        assert!(val.contains("`id`: `Primitive(UUID)`"));

        // Hover over "Role"
        let hover_role = AnalysisEngine::compute_hover(
            code,
            "test://service.sjm",
            Position {
                line: 1,
                character: 20,
            },
        );
        assert!(hover_role.is_some());
        let role_val = hover_role.unwrap().contents.value;
        assert!(role_val.contains("### Choice `Role`"));
        assert!(role_val.contains("Admin"));
    }

    #[test]
    fn test_lsp_code_action_expand_intent() {
        let code = r#"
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

        let actions = AnalysisEngine::compute_code_actions(
            code,
            "test://service.sjm",
            Range::new(12, 4, 12, 10),
        );
        assert_eq!(actions.len(), 1);
        assert!(actions[0].title.contains("Expand Intent"));
        let edit = actions[0].edit.as_ref().unwrap();
        let changes = edit.changes.as_ref().unwrap();
        let text_edits = &changes["test://service.sjm"];
        assert!(!text_edits.is_empty());
        assert!(text_edits[0].new_text.contains("to get user from GET"));
    }

    #[test]
    fn test_lsp_server_initialize_roundtrip() {
        let mut server = LspServer::new();
        let init_req = json!({
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {}
        });

        let resp = server.handle_message(&init_req).expect("Expected response");
        assert_eq!(resp["id"], 1);
        assert_eq!(resp["result"]["serverInfo"]["name"], "sajimora-lsp");
        assert_eq!(resp["result"]["capabilities"]["hoverProvider"], true);
    }
}
