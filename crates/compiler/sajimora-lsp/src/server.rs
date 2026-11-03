//! Language Server JSON-RPC Stdio Loop

use crate::analysis::AnalysisEngine;
use crate::diagnostics::DiagnosticEngine;
use crate::protocol::{Position, Range};
use serde_json::{json, Value};
use std::collections::HashMap;
use std::io::{self, BufRead, Read, Write};

pub struct LspServer {
    documents: HashMap<String, String>,
}

impl LspServer {
    pub fn new() -> Self {
        Self {
            documents: HashMap::new(),
        }
    }

    /// Runs the stdio event loop
    pub fn run(&mut self) -> io::Result<()> {
        let stdin = io::stdin();
        let mut reader = stdin.lock();
        let stdout = io::stdout();
        let mut writer = stdout.lock();

        loop {
            // 1. Read Content-Length header
            let mut line = String::new();
            if reader.read_line(&mut line)? == 0 {
                break; // EOF
            }

            if !line.starts_with("Content-Length:") {
                continue;
            }

            let len_str = line.trim_start_matches("Content-Length:").trim();
            let content_len: usize = match len_str.parse() {
                Ok(l) => l,
                Err(_) => continue,
            };

            // Read blank line separating header and payload
            line.clear();
            reader.read_line(&mut line)?;

            // Read message payload
            let mut payload = vec![0u8; content_len];
            reader.read_exact(&mut payload)?;

            if let Ok(msg) = serde_json::from_slice::<Value>(&payload) {
                if let Some(resp) = self.handle_message(&msg) {
                    Self::send_response(&mut writer, &resp)?;
                }
            }
        }
        Ok(())
    }

    pub fn handle_message(&mut self, msg: &Value) -> Option<Value> {
        let id = msg.get("id");
        let method = msg.get("method").and_then(|m| m.as_str()).unwrap_or("");
        let params = msg.get("params").cloned().unwrap_or(Value::Null);

        match method {
            "initialize" => {
                let result = json!({
                    "capabilities": {
                        "textDocumentSync": 1, // Full document sync
                        "hoverProvider": true,
                        "codeActionProvider": true
                    },
                    "serverInfo": {
                        "name": "sajimora-lsp",
                        "version": "0.5.0"
                    }
                });
                Some(json!({
                    "jsonrpc": "2.0",
                    "id": id,
                    "result": result
                }))
            }
            "initialized" => None,
            "textDocument/didOpen" => {
                let doc = params.get("textDocument")?;
                let uri = doc.get("uri")?.as_str()?.to_string();
                let text = doc.get("text")?.as_str()?.to_string();
                self.documents.insert(uri.clone(), text.clone());

                // Broadcast diagnostics notification
                let diags = DiagnosticEngine::compute_diagnostics(&text, &uri);
                Some(json!({
                    "jsonrpc": "2.0",
                    "method": "textDocument/publishDiagnostics",
                    "params": {
                        "uri": uri,
                        "diagnostics": diags
                    }
                }))
            }
            "textDocument/didChange" => {
                let doc = params.get("textDocument")?;
                let uri = doc.get("uri")?.as_str()?.to_string();
                let changes = params.get("contentChanges")?.as_array()?;
                if let Some(first_change) = changes.first() {
                    let text = first_change.get("text")?.as_str()?.to_string();
                    self.documents.insert(uri.clone(), text.clone());

                    let diags = DiagnosticEngine::compute_diagnostics(&text, &uri);
                    return Some(json!({
                        "jsonrpc": "2.0",
                        "method": "textDocument/publishDiagnostics",
                        "params": {
                            "uri": uri,
                            "diagnostics": diags
                        }
                    }));
                }
                None
            }
            "textDocument/hover" => {
                let doc = params.get("textDocument")?;
                let uri = doc.get("uri")?.as_str()?;
                let pos_val = params.get("position")?;
                let line = pos_val.get("line")?.as_u64()? as u32;
                let char = pos_val.get("character")?.as_u64()? as u32;

                let source = self.documents.get(uri)?;
                let hover = AnalysisEngine::compute_hover(
                    source,
                    uri,
                    Position {
                        line,
                        character: char,
                    },
                );

                Some(json!({
                    "jsonrpc": "2.0",
                    "id": id,
                    "result": hover
                }))
            }
            "textDocument/codeAction" => {
                let doc = params.get("textDocument")?;
                let uri = doc.get("uri")?.as_str()?;
                let range_val = params.get("range")?;
                let start_line = range_val.get("start")?.get("line")?.as_u64()? as u32;
                let start_char = range_val.get("start")?.get("character")?.as_u64()? as u32;
                let end_line = range_val.get("end")?.get("line")?.as_u64()? as u32;
                let end_char = range_val.get("end")?.get("character")?.as_u64()? as u32;

                let range = Range::new(start_line, start_char, end_line, end_char);
                let source = self.documents.get(uri)?;
                let actions = AnalysisEngine::compute_code_actions(source, uri, range);

                Some(json!({
                    "jsonrpc": "2.0",
                    "id": id,
                    "result": actions
                }))
            }
            "shutdown" => Some(json!({
                "jsonrpc": "2.0",
                "id": id,
                "result": Value::Null
            })),
            _ => None,
        }
    }

    pub fn send_response<W: Write>(writer: &mut W, resp: &Value) -> io::Result<()> {
        let body = serde_json::to_string(resp)?;
        write!(writer, "Content-Length: {}\r\n\r\n{}", body.len(), body)?;
        writer.flush()
    }
}
