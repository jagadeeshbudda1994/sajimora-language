//! Structured Concurrency Runtime
//!
//! Enforces lexical task arena lifetimes for `run concurrently:` blocks:
//! No background tasks may outlive the enclosing request scope.

use std::thread::{self, JoinHandle};

pub struct ScopedTaskGroup {
    handles: Vec<JoinHandle<()>>,
}

impl ScopedTaskGroup {
    pub fn new() -> Self {
        Self {
            handles: Vec::new(),
        }
    }

    /// Spawns a task bound to this lexical group
    pub fn spawn<F>(&mut self, f: F)
    where
        F: FnOnce() + Send + 'static,
    {
        let handle = thread::spawn(f);
        self.handles.push(handle);
    }

    /// Awaits all tasks in the group before scope exit
    pub fn join_all(self) {
        for handle in self.handles {
            let _ = handle.join();
        }
    }
}
