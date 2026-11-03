//! Mailer Capability Driver
//!
//! Handles `send <email> via mail to <recipient>` capability execution
//! and maintains an in-memory delivery log.

use std::sync::{Arc, Mutex};

#[derive(Debug, Clone)]
pub struct SentEmail {
    pub to: String,
    pub template: String,
    pub timestamp: std::time::Instant,
}

#[derive(Debug, Clone, Default)]
pub struct MailerDriver {
    delivered: Arc<Mutex<Vec<SentEmail>>>,
}

impl MailerDriver {
    pub fn new() -> Self {
        Self {
            delivered: Arc::new(Mutex::new(Vec::new())),
        }
    }

    pub fn send(&self, template: &str, recipient: &str) {
        let mut list = self.delivered.lock().unwrap();
        list.push(SentEmail {
            to: recipient.to_string(),
            template: template.to_string(),
            timestamp: std::time::Instant::now(),
        });
    }

    pub fn sent_count(&self) -> usize {
        self.delivered.lock().unwrap().len()
    }

    pub fn last_recipient(&self) -> Option<String> {
        self.delivered.lock().unwrap().last().map(|e| e.to.clone())
    }
}
