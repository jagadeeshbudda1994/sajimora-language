pub fn execute() -> miette::Result<()> {
    let mut server = sajimora_lsp::LspServer::new();
    server
        .run()
        .map_err(|e| miette::miette!("LSP server error: {}", e))?;
    Ok(())
}

