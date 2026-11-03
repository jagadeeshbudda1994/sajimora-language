use crate::hir::SymbolTable;
use crate::lower::lower_source_file;
use sajimora_parser::parse;

#[salsa::input]
pub struct SourceFile {
    pub path: String,
    pub text: String,
}

#[salsa::tracked]
pub fn lower_hir_query(db: &dyn HirDb, file: SourceFile) -> SymbolTable {
    let text = file.text(db);
    let (cst, _errors) = parse(text);
    lower_source_file(&cst)
}

#[salsa::db]
pub trait HirDb: salsa::Database {}

#[salsa::db]
#[derive(Default)]
pub struct Database {
    storage: salsa::Storage<Self>,
}

#[salsa::db]
impl salsa::Database for Database {}

#[salsa::db]
impl HirDb for Database {}
