use clap::{Parser, Subcommand};
use sajimora_syntax::{SyntaxKind, SyntaxNode};

#[derive(Parser)]
#[command(
    name = "sjm",
    version = "0.5.0",
    about = "Sajimora Language Toolchain (Contract-First Systems & Services)"
)]
pub struct Cli {
    #[command(subcommand)]
    pub command: Commands,
}

#[derive(Subcommand)]
pub enum Commands {
    /// Parse a .sjm file and display the lossless Rowan CST
    Parse {
        /// Path to .sjm file
        file: String,
        /// Show full token trivia
        #[arg(short, long)]
        trivia: bool,
    },
    /// Check syntax, semantic types, capabilities, unexpanded intents, and wire contracts
    Check {
        /// Path to .sjm file
        file: String,
        /// Target mode: standalone or service
        #[arg(long)]
        target: Option<String>,
        /// Output machine-readable JSON for CI/Azure automation
        #[arg(long)]
        json: bool,
    },
    /// Inspect HIR symbols and inferred capabilities
    Symbols {
        /// Path to .sjm file
        file: String,
    },
    /// Generate or update the .sajimora/contract.lock baseline
    Lock {
        /// Path to .sjm file
        file: String,
        /// Output lockfile path (defaults to .sajimora/contract.lock)
        #[arg(short, long)]
        output: Option<String>,
    },
    /// Compile and execute an endpoint natively in-process using Cranelift JIT
    Run {
        /// Path to .sjm file
        file: String,
        /// Route ID parameter to pass into the endpoint (service target)
        #[arg(long, default_value = "42")]
        id: u64,
        /// Target mode: standalone or service
        #[arg(long)]
        target: Option<String>,
    },
    /// Expand all inline '?>' intent blocks in-place into grounded, verified Sajimora code
    Expand {
        /// Path to .sjm file
        file: String,
    },
    /// Start the native HTTP/1.1 server and bind service routes to a TCP port
    Serve {
        /// Path to .sjm file
        file: String,
        /// Port to bind the HTTP server to
        #[arg(short, long, default_value = "8080")]
        port: u16,
    },
    /// Compile a .sjm program into an independent native binary executable
    Build {
        /// Path to .sjm file
        file: String,
        /// Output binary path (defaults to target/<app_name>.exe)
        #[arg(short, long)]
        output: Option<String>,
        /// Target mode: standalone (Native AOT via StandaloneAotEmitter) or service (Cranelift JIT Daemon)
        #[arg(long, default_value = "standalone")]
        target: String,
    },
    /// Start the Language Server Protocol (LSP) daemon communicating over stdio for IDE integration
    Lsp,
    /// Export standard ANSI C99 / C++ compatible C-ABI header file (.h)
    ExportC {
        /// Path to .sjm file
        file: String,
        /// Destination C header output file (defaults to target/<service_name>.h)
        #[arg(short, long)]
        output: Option<String>,
    },
    /// Verify two-tier native library isolation (InProcess vs SubprocessWorker) and capabilities
    VerifyNative {
        /// Path to .sjm file
        file: String,
    },
    /// Analyze inter-service dependencies, shared wire schemas, and capability graph
    Graph {
        /// Paths to .sjm service files or directories
        #[arg(required = true)]
        paths: Vec<String>,
        /// Output machine-readable JSON
        #[arg(long)]
        json: bool,
    },
    /// Run automated performance benchmark suite measuring compiler, JIT, and arena latency
    Bench {
        /// Path to .sjm file
        #[arg(default_value = "examples/user_service.sjm")]
        file: String,
        /// Output machine-readable JSON
        #[arg(long)]
        json: bool,
    },
}

pub fn print_tree(node: &SyntaxNode, indent: usize, show_trivia: bool) {
    let indent_str = "  ".repeat(indent);
    println!("{}{:?}", indent_str, node.kind());
    for child in node.children_with_tokens() {
        match child {
            rowan::NodeOrToken::Node(n) => print_tree(&n, indent + 1, show_trivia),
            rowan::NodeOrToken::Token(t) => {
                let kind = t.kind();
                let is_trivia = matches!(kind, SyntaxKind::Whitespace | SyntaxKind::Newline);
                if show_trivia || !is_trivia {
                    println!("{}  {:?} {:?}", indent_str, kind, t.text());
                }
            }
        }
    }
}

