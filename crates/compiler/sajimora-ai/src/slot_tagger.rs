//! Single-Pass Intent Slot-Tagging Runtime
//!
//! Extracts structured slots (action, entity, route, error status, capabilities)
//! from inline `?>` intent blocks with single-pass matrix/tokenizer efficiency (< 1ms).

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum IntentAction {
    Get,
    Create,
    Update,
    Delete,
    Find,
    Send,
    Custom(String),
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct IntentSlots {
    pub raw_prompt: String,
    pub action: IntentAction,
    pub entity: String,
    pub http_method: Option<String>,
    pub route_path: Option<String>,
    pub param_name: Option<String>,
    pub param_type: Option<String>,
    pub body_param: Option<(String, String)>,
    pub returns_type: Option<String>,
    pub error_type: Option<String>,
    pub error_status: Option<u16>,
    pub target_storage: Option<String>,
}

pub struct SlotTagger;

impl SlotTagger {
    /// Extracts structured intent slots from a single-line prompt string.
    pub fn extract_slots(prompt: &str) -> IntentSlots {
        let clean = prompt.trim().trim_start_matches("?>").trim();
        let words: Vec<&str> = clean.split_whitespace().collect();

        let mut action = IntentAction::Custom("unknown".to_string());
        let mut entity = String::new();
        let mut http_method = None;
        let mut route_path = None;
        let mut param_name = None;
        let mut param_type = None;
        let mut body_param = None;
        let mut returns_type = None;
        let error_type = None;
        let mut error_status = None;
        let mut target_storage = None;

        // 1. Extract action & entity
        if let Some(&first) = words.first() {
            let lower = first.to_lowercase();
            match lower.as_str() {
                "get" | "fetch" | "retrieve" => action = IntentAction::Get,
                "create" | "add" | "new" | "post" => action = IntentAction::Create,
                "update" | "modify" | "put" | "patch" => action = IntentAction::Update,
                "delete" | "remove" => action = IntentAction::Delete,
                "find" => action = IntentAction::Find,
                "send" => action = IntentAction::Send,
                other => action = IntentAction::Custom(other.to_string()),
            }

            if words.len() > 1 {
                let candidate = words[1];
                if !matches!(
                    candidate.to_lowercase().as_str(),
                    "from" | "with" | "into" | "on" | "in" | "by"
                ) {
                    entity = candidate.to_string();
                }
            }
        }

        // 2. Extract quoted string (typically route path like "/api/users/{id}")
        if let Some(start_quote) = clean.find('"') {
            if let Some(end_quote) = clean[start_quote + 1..].find('"') {
                let path = &clean[start_quote + 1..start_quote + 1 + end_quote];
                route_path = Some(format!("\"{}\"", path));

                // Inspect `{param}` in route path
                if let Some(brace_start) = path.find('{') {
                    if let Some(brace_end) = path[brace_start..].find('}') {
                        let inner = &path[brace_start + 1..brace_start + brace_end];
                        if let Some((name, ty)) = inner.split_once(':') {
                            param_name = Some(name.trim().to_string());
                            param_type = Some(ty.trim().to_string());
                        } else {
                            param_name = Some(inner.trim().to_string());
                        }
                    }
                }
            }
        }

        // 3. Scan tokens for keywords: method, error status, body, target storage
        let mut i = 0;
        while i < words.len() {
            let w = words[i];
            let lower = w.to_lowercase();

            if matches!(lower.as_str(), "get" | "post" | "put" | "delete") && i > 0 {
                http_method = Some(w.to_uppercase());
            } else if (lower == "by" || lower == "where") && i + 1 < words.len() {
                let p = words[i + 1].trim_matches(|c: char| !c.is_alphanumeric());
                if !p.is_empty() && param_name.is_none() {
                    param_name = Some(p.to_string());
                }
            } else if (lower == "in" || lower == "into") && i + 1 < words.len() {
                let s = words[i + 1];
                if s.contains('.') {
                    target_storage = Some(s.to_string());
                }
            } else if lower == "with" && i + 1 < words.len() {
                if words[i + 1].to_lowercase() == "body"
                    && i + 3 < words.len()
                    && words[i + 2].to_lowercase() == "as"
                {
                    body_param = Some(("body".to_string(), words[i + 3].to_string()));
                }
            } else if lower == "404" || lower == "409" || lower == "401" || lower == "500" {
                if let Ok(code) = lower.parse::<u16>() {
                    error_status = Some(code);
                }
            } else if lower == "returns" && i + 1 < words.len() {
                returns_type = Some(words[i + 1].to_string());
            }

            i += 1;
        }

        // Default HTTP method if not explicit
        if http_method.is_none() {
            http_method = match action {
                IntentAction::Get | IntentAction::Find => Some("GET".to_string()),
                IntentAction::Create => Some("POST".to_string()),
                IntentAction::Update => Some("PUT".to_string()),
                IntentAction::Delete => Some("DELETE".to_string()),
                _ => None,
            };
        }

        IntentSlots {
            raw_prompt: clean.to_string(),
            action,
            entity,
            http_method,
            route_path,
            param_name,
            param_type,
            body_param,
            returns_type,
            error_type,
            error_status,
            target_storage,
        }
    }
}
