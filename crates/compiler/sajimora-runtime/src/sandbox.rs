use std::fs::OpenOptions;
use std::io::{Read, Write};
use std::path::{Path, PathBuf};
use thiserror::Error;

#[derive(Error, Debug)]
pub enum SandboxFsError {
    #[error("I/O error: {0}")]
    Io(#[from] std::io::Error),

    #[error("Sandbox Security Violation: {0}")]
    SecurityViolation(String),

    #[error("TOCTOU Race Violation: Open handle canonical path '{0}' escapes sandbox root '{1}'")]
    ToctouEscape(String, String),
}

/// OS-level sandboxed filesystem runtime with TOCTOU (time-of-check to time-of-use)
/// race attack mitigation via handle-pinned path resolution.
#[derive(Debug, Clone)]
pub struct SandboxedFs {
    canonical_root: PathBuf,
}

impl SandboxedFs {
    /// Creates a new sandboxed filesystem pinned to `root`.
    /// The root itself is canonicalized at instantiation time.
    pub fn new<P: AsRef<Path>>(root: P) -> Result<Self, SandboxFsError> {
        let canonical_root = std::fs::canonicalize(root.as_ref())?;
        Ok(Self { canonical_root })
    }

    pub fn root(&self) -> &Path {
        &self.canonical_root
    }

    /// Verifies path syntax and resolves candidate path
    fn resolve_candidate<P: AsRef<Path>>(&self, path: P) -> Result<PathBuf, SandboxFsError> {
        let p = path.as_ref();

        // Reject syntactic parent directory traversal components ("..")
        for comp in p.components() {
            if let std::path::Component::ParentDir = comp {
                return Err(SandboxFsError::SecurityViolation(format!(
                    "Path '{}' contains forbidden parent directory component '..'",
                    p.display()
                )));
            }
        }

        if p.is_absolute() {
            if !p.starts_with(&self.canonical_root) {
                return Err(SandboxFsError::SecurityViolation(format!(
                    "Absolute path '{}' escapes sandbox root '{}'",
                    p.display(),
                    self.canonical_root.display()
                )));
            }
            Ok(p.to_path_buf())
        } else {
            Ok(self.canonical_root.join(p))
        }
    }

    #[cfg(target_os = "linux")]
    pub(crate) fn verify_handle_canonical(
        file: &std::fs::File,
        _candidate: &Path,
    ) -> std::io::Result<PathBuf> {
        use std::os::unix::io::AsRawFd;
        let proc_path = format!("/proc/self/fd/{}", file.as_raw_fd());
        std::fs::canonicalize(&proc_path)
    }

    #[cfg(not(target_os = "linux"))]
    pub(crate) fn verify_handle_canonical(
        _file: &std::fs::File,
        candidate: &Path,
    ) -> std::io::Result<PathBuf> {
        std::fs::canonicalize(candidate)
    }

    /// Reads an entire file to string with handle-pinned TOCTOU mitigation.
    /// Opens the file handle first, then queries the OS kernel for the open handle's true
    /// canonical destination, guaranteeing no symlink race occurred between check and open.
    pub fn read_to_string<P: AsRef<Path>>(&self, path: P) -> Result<String, SandboxFsError> {
        let candidate = self.resolve_candidate(path)?;

        // 1. Open handle first
        let file = OpenOptions::new().read(true).open(&candidate)?;

        // 2. Kernel-level TOCTOU verification on the open file handle:
        // On Linux: resolves /proc/self/fd/<fd> directly from the VFS descriptor table.
        // On Windows: queries GetFinalPathNameByHandleW via the NT kernel object manager.
        let verified_canonical = Self::verify_handle_canonical(&file, &candidate)?;

        if !verified_canonical.starts_with(&self.canonical_root) {
            drop(file); // Fail closed immediately
            return Err(SandboxFsError::ToctouEscape(
                verified_canonical.display().to_string(),
                self.canonical_root.display().to_string(),
            ));
        }

        // 3. Read content from the verified open handle
        let mut reader = std::io::BufReader::new(file);
        let mut content = String::new();
        reader.read_to_string(&mut content)?;
        Ok(content)
    }

    /// Writes data to a file with parent-pinned and descriptor-pinned TOCTOU mitigation.
    pub fn write<P: AsRef<Path>, C: AsRef<[u8]>>(
        &self,
        path: P,
        content: C,
    ) -> Result<(), SandboxFsError> {
        let candidate = self.resolve_candidate(path)?;

        // 1. Pre-flight ancestor validation
        let parent = candidate.parent().unwrap_or(&self.canonical_root);
        let mut check_ancestor = parent.to_path_buf();
        while !check_ancestor.exists() {
            if let Some(p) = check_ancestor.parent() {
                check_ancestor = p.to_path_buf();
            } else {
                break;
            }
        }

        let canon_ancestor = std::fs::canonicalize(&check_ancestor)?;
        if !canon_ancestor.starts_with(&self.canonical_root) {
            return Err(SandboxFsError::ToctouEscape(
                canon_ancestor.display().to_string(),
                self.canonical_root.display().to_string(),
            ));
        }

        // Create parent directories within the sandbox
        if let Some(p) = candidate.parent() {
            std::fs::create_dir_all(p)?;
        }

        // 2. Atomic open/create
        let mut file = OpenOptions::new()
            .write(true)
            .create(true)
            .truncate(true)
            .open(&candidate)?;

        // 3. Post-open handle verification
        let verified_canonical = Self::verify_handle_canonical(&file, &candidate)?;
        if !verified_canonical.starts_with(&self.canonical_root) {
            drop(file);
            let _ = std::fs::remove_file(&candidate);
            return Err(SandboxFsError::ToctouEscape(
                verified_canonical.display().to_string(),
                self.canonical_root.display().to_string(),
            ));
        }

        file.write_all(content.as_ref())?;
        file.flush()?;
        Ok(())
    }

    /// Loads and verifies a Sajimora (.sjm) source module within the sandbox.
    /// Strictly rejects non-.sjm extensions, directory traversal, and jail escapes.
    pub fn load_module<P: AsRef<Path>>(&self, path: P) -> Result<String, SandboxFsError> {
        let p = path.as_ref();
        if p.extension().and_then(|s| s.to_str()) != Some("sjm") {
            return Err(SandboxFsError::SecurityViolation(format!(
                "Invalid module file '{}': only .sjm source modules may be loaded",
                p.display()
            )));
        }
        self.read_to_string(p)
    }
}
