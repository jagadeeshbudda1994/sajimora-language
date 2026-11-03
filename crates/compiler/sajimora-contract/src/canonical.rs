//! canonical.rs — Canonical JSON serialization (RFC 8785 key-sort, JS-compatible).
//! Extracted and embedded directly from sajimora-v32 for 100% binary compatibility.

use serde_json::Value;
use sha2::{Digest, Sha256};

/// Sort two JSON object keys using JavaScript UTF-16 code unit comparison.
/// This matches `Array.prototype.sort` on strings in V8.
pub fn js_key_cmp(a: &str, b: &str) -> std::cmp::Ordering {
    let a_utf16: Vec<u16> = a.encode_utf16().collect();
    let b_utf16: Vec<u16> = b.encode_utf16().collect();
    a_utf16.cmp(&b_utf16)
}

pub fn format_ecmascript_number(n: &serde_json::Number) -> String {
    match n.as_f64() {
        Some(f) if f.is_finite() => {
            if f == 0.0 {
                "0".to_owned()
            } else {
                ryu_js::Buffer::new().format(f).to_owned()
            }
        }
        _ => "null".to_owned(),
    }
}

/// Produce a deterministic canonical JSON string compatible with sajimora-v32.
pub fn canonical_json(value: &Value) -> String {
    match value {
        Value::Null => "null".to_string(),
        Value::Bool(b) => {
            if *b {
                "true".to_string()
            } else {
                "false".to_string()
            }
        }
        Value::Number(n) => format_ecmascript_number(n),
        Value::String(_s) => serde_json::to_string(value).unwrap_or_else(|_| "null".to_string()),
        Value::Array(arr) => {
            let inner: Vec<String> = arr.iter().map(canonical_json).collect();
            format!("[{}]", inner.join(","))
        }
        Value::Object(map) => {
            let mut keys: Vec<&str> = map.keys().map(|k| k.as_str()).collect();
            keys.sort_by(|a, b| js_key_cmp(a, b));

            let inner: Vec<String> = keys
                .into_iter()
                .map(|k| {
                    let v = &map[k];
                    let key_json =
                        serde_json::to_string(k).unwrap_or_else(|_| format!("\"{}\"", k));
                    format!("{}:{}", key_json, canonical_json(v))
                })
                .collect();

            format!("{{{}}}", inner.join(","))
        }
    }
}

/// Compute the SHA-256 hex digest of a canonical JSON value.
pub fn compute_canonical_digest(value: &Value) -> String {
    let canonical = canonical_json(value);
    let hash = Sha256::digest(canonical.as_bytes());
    hex::encode(hash)
}
