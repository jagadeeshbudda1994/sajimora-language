//! Application Store & Database Driver
//!
//! Provides transactional in-memory / embedded record storage with primary
//! and unique index lookups matching Sajimora's `db.read` and `db.write` capabilities.

use serde_json::Value;
use std::collections::HashMap;
use std::sync::{Arc, RwLock};

#[derive(Debug, Clone, Default)]
pub struct DatabaseDriver {
    tables: Arc<RwLock<HashMap<String, TableStore>>>,
}

#[derive(Debug, Clone, Default)]
pub struct TableStore {
    records: Vec<Value>,
    id_index: HashMap<String, usize>,
    email_index: HashMap<String, usize>,
}

impl DatabaseDriver {
    pub fn new() -> Self {
        Self {
            tables: Arc::new(RwLock::new(HashMap::new())),
        }
    }

    /// Checks if a record exists matching the given key/value condition:
    /// e.g. `if db has record in users where email is body.email:`
    pub fn has_record(&self, table: &str, key: &str, value: &str) -> bool {
        let tables = self.tables.read().unwrap();
        if let Some(t) = tables.get(table) {
            match key {
                "id" => t.id_index.contains_key(value),
                "email" => t.email_index.contains_key(value),
                _ => t.records.iter().any(|r| {
                    r.get(key)
                        .and_then(|v| v.as_str())
                        .map(|s| s == value)
                        .unwrap_or(false)
                }),
            }
        } else {
            false
        }
    }

    /// Finds a record matching the given key/value condition:
    /// e.g. `find record in db.users where id is id into found_user`
    pub fn find_record(&self, table: &str, key: &str, value: &str) -> Option<Value> {
        let tables = self.tables.read().unwrap();
        let t = tables.get(table)?;
        match key {
            "id" => {
                let idx = t.id_index.get(value)?;
                t.records.get(*idx).cloned()
            }
            "email" => {
                let idx = t.email_index.get(value)?;
                t.records.get(*idx).cloned()
            }
            _ => t
                .records
                .iter()
                .find(|r| {
                    r.get(key)
                        .and_then(|v| v.as_str())
                        .map(|s| s == value)
                        .unwrap_or(false)
                })
                .cloned(),
        }
    }

    /// Saves a record into storage:
    /// e.g. `save body into db.users as saved_user`
    pub fn save_record(&self, table: &str, mut record: Value) -> Result<Value, String> {
        let mut tables = self.tables.write().unwrap();
        let t = tables.entry(table.to_string()).or_default();

        // Auto-assign UUID id if missing
        if record.get("id").is_none() {
            let id = uuid::Uuid::new_v4().to_string();
            record["id"] = Value::String(id);
        }

        let id = record
            .get("id")
            .and_then(|v| v.as_str())
            .map(|s| s.to_string());
        let email = record
            .get("email")
            .and_then(|v| v.as_str())
            .map(|s| s.to_string());

        // Check unique email conflict
        if let Some(ref em) = email {
            if t.email_index.contains_key(em) {
                return Err(format!("Record with email '{}' already exists", em));
            }
        }

        let idx = t.records.len();
        if let Some(ref i) = id {
            t.id_index.insert(i.clone(), idx);
        }
        if let Some(ref em) = email {
            t.email_index.insert(em.clone(), idx);
        }

        t.records.push(record.clone());
        Ok(record)
    }

    /// Returns the number of records in a table
    pub fn count(&self, table: &str) -> usize {
        let tables = self.tables.read().unwrap();
        tables.get(table).map(|t| t.records.len()).unwrap_or(0)
    }
}
