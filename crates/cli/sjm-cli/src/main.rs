mod cli;
mod commands;

use clap::Parser;
use cli::{Cli, Commands};

fn main() -> miette::Result<()> {
    let cli = Cli::parse();
    match cli.command {
        Commands::Parse { file, trivia } => commands::parse::execute(file, trivia),
        Commands::Check { file, target, json } => commands::check::execute(file, target, json),
        Commands::Symbols { file } => commands::symbols::execute(file),
        Commands::Lock { file, output } => commands::lock::execute(file, output),
        Commands::Run { file, id, target } => commands::run::execute(file, id, target),
        Commands::Expand { file } => commands::expand::execute(file),
        Commands::Serve { file, port } => commands::serve::execute(file, port),
        Commands::Build {
            file,
            output,
            target,
        } => commands::build::execute(file, output, target),
        Commands::Lsp => commands::lsp::execute(),
        Commands::ExportC { file, output } => commands::export_c::execute(file, output),
        Commands::VerifyNative { file } => commands::verify_native::execute(file),
        Commands::Graph { paths, json } => commands::graph::execute(paths, json),
        Commands::Bench { file, json } => commands::bench::execute(file, json),
    }
}
