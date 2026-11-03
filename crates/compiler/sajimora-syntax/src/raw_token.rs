use crate::syntax_kind::SyntaxKind;
use logos::Logos;

#[derive(Logos, Debug, Clone, Copy, PartialEq, Eq)]
pub enum RawToken {
    #[regex(r"[ \t]+")]
    Whitespace,

    #[regex(r"\r?\n")]
    Newline,

    #[regex(r"#[^\r\n]*", allow_greedy = true)]
    Comment,

    #[token("?>")]
    IntentPrompt,

    // Keywords
    #[token("define")]
    KwDefine,
    #[token("choices")]
    KwChoices,
    #[token("for")]
    KwFor,
    #[token("schema")]
    KwSchema,
    #[token("version")]
    KwVersion,
    #[token("is")]
    KwIs,
    #[token("default")]
    KwDefault,
    #[token("previously")]
    KwPreviously,
    #[token("in")]
    KwIn,
    #[token("upcast")]
    KwUpcast,
    #[token("from")]
    KwFrom,
    #[token("as")]
    KwAs,
    #[token("set")]
    KwSet,
    #[token("to")]
    KwTo,
    #[token("downcast")]
    KwDowncast,
    #[token("error")]
    KwError,
    #[token("with")]
    KwWith,
    #[token("status")]
    KwStatus,
    #[token("native")]
    KwNative,
    #[token("library")]
    KwLibrary,
    #[token("source")]
    KwSource,
    #[token("isolation")]
    KwIsolation,
    #[token("requires")]
    KwRequires,
    #[token("capabilities")]
    KwCapabilities,
    #[token("InProcess")]
    KwInProcess,
    #[token("SubprocessWorker")]
    KwSubprocessWorker,
    #[token("service")]
    KwService,
    #[token("using")]
    KwUsing,
    #[token("returns")]
    KwReturns,
    #[token("or")]
    KwOr,
    #[token("and")]
    KwAnd,
    #[token("not")]
    KwNot,
    #[token("body")]
    KwBody,
    #[token("if")]
    KwIf,
    #[token("otherwise")]
    KwOtherwise,
    #[token("fail")]
    KwFail,
    #[token("return")]
    KwReturn,
    #[token("has")]
    KwHas,
    #[token("record")]
    KwRecord,
    #[token("where")]
    KwWhere,
    #[token("save")]
    KwSave,
    #[token("into")]
    KwInto,
    #[token("find")]
    KwFind,
    #[token("run")]
    KwRun,
    #[token("concurrently")]
    KwConcurrently,
    #[token("send")]
    KwSend,
    #[token("via")]
    KwVia,
    #[token("read")]
    KwRead,
    #[token("start")]
    KwStart,
    #[token("application")]
    KwApplication,
    #[token("secret")]
    KwSecret,
    #[token("env")]
    KwEnv,
    #[token("connect")]
    KwConnect,
    #[token("database")]
    KwDatabase,
    #[token("mailer")]
    KwMailer,
    #[token("at")]
    KwAt,
    #[token("password")]
    KwPassword,
    #[token("server")]
    KwServer,
    #[token("on")]
    KwOn,
    #[token("port")]
    KwPort,
    #[token("mount")]
    KwMount,
    #[token("detach")]
    KwDetach,
    #[token("self")]
    KwSelf,
    #[token("true")]
    KwTrue,
    #[token("false")]
    KwFalse,
    #[token("null")]
    KwNull,
    #[token("public")]
    KwPublic,
    #[token("permission")]
    KwPermission,
    #[token("each")]
    KwEach,
    #[token("of")]
    KwOf,
    #[token("break")]
    KwBreak,
    #[token("continue")]
    KwContinue,

    // HTTP methods
    #[token("GET")]
    KwGet,
    #[token("POST")]
    KwPost,
    #[token("PUT")]
    KwPut,
    #[token("PATCH")]
    KwPatch,
    #[token("DELETE")]
    KwDelete,

    // Punctuation & Operators
    #[token(":")]
    Colon,
    #[token(",")]
    Comma,
    #[token(".")]
    Dot,
    #[token("(")]
    LParen,
    #[token(")")]
    RParen,
    #[token("[")]
    LBracket,
    #[token("]")]
    RBracket,
    #[token("{")]
    LBrace,
    #[token("}")]
    RBrace,
    #[token("->")]
    Arrow,
    #[token("==")]
    EqEq,
    #[token("!=")]
    BangEq,
    #[token("<=")]
    LtEq,
    #[token(">=")]
    GtEq,
    #[token("<")]
    Lt,
    #[token(">")]
    Gt,
    #[token("+")]
    Plus,
    #[token("-")]
    Minus,
    #[token("*")]
    Star,
    #[token("/")]
    Slash,
    #[token("&")]
    Amp,

    // Identifiers & Literals
    #[regex(r"[a-zA-Z_][a-zA-Z0-9_]*")]
    Ident,

    #[regex(r#""([^"\\]|\\.)*""#)]
    StringLit,

    #[regex(r"[0-9]+\.[0-9]+")]
    FloatLit,

    #[regex(r"[0-9]+")]
    IntLit,
}

impl RawToken {
    pub fn to_syntax_kind(self) -> SyntaxKind {
        match self {
            RawToken::Whitespace => SyntaxKind::Whitespace,
            RawToken::Newline => SyntaxKind::Newline,
            RawToken::Comment => SyntaxKind::Comment,
            RawToken::IntentPrompt => SyntaxKind::IntentPrompt,
            RawToken::KwDefine => SyntaxKind::KwDefine,
            RawToken::KwChoices => SyntaxKind::KwChoices,
            RawToken::KwFor => SyntaxKind::KwFor,
            RawToken::KwSchema => SyntaxKind::KwSchema,
            RawToken::KwVersion => SyntaxKind::KwVersion,
            RawToken::KwIs => SyntaxKind::KwIs,
            RawToken::KwDefault => SyntaxKind::KwDefault,
            RawToken::KwPreviously => SyntaxKind::KwPreviously,
            RawToken::KwIn => SyntaxKind::KwIn,
            RawToken::KwUpcast => SyntaxKind::KwUpcast,
            RawToken::KwFrom => SyntaxKind::KwFrom,
            RawToken::KwAs => SyntaxKind::KwAs,
            RawToken::KwSet => SyntaxKind::KwSet,
            RawToken::KwTo => SyntaxKind::KwTo,
            RawToken::KwDowncast => SyntaxKind::KwDowncast,
            RawToken::KwError => SyntaxKind::KwError,
            RawToken::KwWith => SyntaxKind::KwWith,
            RawToken::KwStatus => SyntaxKind::KwStatus,
            RawToken::KwNative => SyntaxKind::KwNative,
            RawToken::KwLibrary => SyntaxKind::KwLibrary,
            RawToken::KwSource => SyntaxKind::KwSource,
            RawToken::KwIsolation => SyntaxKind::KwIsolation,
            RawToken::KwRequires => SyntaxKind::KwRequires,
            RawToken::KwCapabilities => SyntaxKind::KwCapabilities,
            RawToken::KwInProcess => SyntaxKind::KwInProcess,
            RawToken::KwSubprocessWorker => SyntaxKind::KwSubprocessWorker,
            RawToken::KwService => SyntaxKind::KwService,
            RawToken::KwUsing => SyntaxKind::KwUsing,
            RawToken::KwReturns => SyntaxKind::KwReturns,
            RawToken::KwOr => SyntaxKind::KwOr,
            RawToken::KwAnd => SyntaxKind::KwAnd,
            RawToken::KwNot => SyntaxKind::KwNot,
            RawToken::KwBody => SyntaxKind::KwBody,
            RawToken::KwIf => SyntaxKind::KwIf,
            RawToken::KwOtherwise => SyntaxKind::KwOtherwise,
            RawToken::KwFail => SyntaxKind::KwFail,
            RawToken::KwReturn => SyntaxKind::KwReturn,
            RawToken::KwHas => SyntaxKind::KwHas,
            RawToken::KwRecord => SyntaxKind::KwRecord,
            RawToken::KwWhere => SyntaxKind::KwWhere,
            RawToken::KwSave => SyntaxKind::KwSave,
            RawToken::KwInto => SyntaxKind::KwInto,
            RawToken::KwFind => SyntaxKind::KwFind,
            RawToken::KwRun => SyntaxKind::KwRun,
            RawToken::KwConcurrently => SyntaxKind::KwConcurrently,
            RawToken::KwSend => SyntaxKind::KwSend,
            RawToken::KwVia => SyntaxKind::KwVia,
            RawToken::KwRead => SyntaxKind::KwRead,
            RawToken::KwStart => SyntaxKind::KwStart,
            RawToken::KwApplication => SyntaxKind::KwApplication,
            RawToken::KwSecret => SyntaxKind::KwSecret,
            RawToken::KwEnv => SyntaxKind::KwEnv,
            RawToken::KwConnect => SyntaxKind::KwConnect,
            RawToken::KwDatabase => SyntaxKind::KwDatabase,
            RawToken::KwMailer => SyntaxKind::KwMailer,
            RawToken::KwAt => SyntaxKind::KwAt,
            RawToken::KwPassword => SyntaxKind::KwPassword,
            RawToken::KwServer => SyntaxKind::KwServer,
            RawToken::KwOn => SyntaxKind::KwOn,
            RawToken::KwPort => SyntaxKind::KwPort,
            RawToken::KwMount => SyntaxKind::KwMount,
            RawToken::KwDetach => SyntaxKind::KwDetach,
            RawToken::KwSelf => SyntaxKind::KwSelf,
            RawToken::KwTrue => SyntaxKind::KwTrue,
            RawToken::KwFalse => SyntaxKind::KwFalse,
            RawToken::KwNull => SyntaxKind::KwNull,
            RawToken::KwPublic => SyntaxKind::KwPublic,
            RawToken::KwPermission => SyntaxKind::KwPermission,
            RawToken::KwEach => SyntaxKind::KwEach,
            RawToken::KwOf => SyntaxKind::KwOf,
            RawToken::KwBreak => SyntaxKind::KwBreak,
            RawToken::KwContinue => SyntaxKind::KwContinue,
            RawToken::KwGet => SyntaxKind::KwGet,
            RawToken::KwPost => SyntaxKind::KwPost,
            RawToken::KwPut => SyntaxKind::KwPut,
            RawToken::KwPatch => SyntaxKind::KwPatch,
            RawToken::KwDelete => SyntaxKind::KwDelete,
            RawToken::Colon => SyntaxKind::Colon,
            RawToken::Comma => SyntaxKind::Comma,
            RawToken::Dot => SyntaxKind::Dot,
            RawToken::LParen => SyntaxKind::LParen,
            RawToken::RParen => SyntaxKind::RParen,
            RawToken::LBracket => SyntaxKind::LBracket,
            RawToken::RBracket => SyntaxKind::RBracket,
            RawToken::LBrace => SyntaxKind::LBrace,
            RawToken::RBrace => SyntaxKind::RBrace,
            RawToken::Arrow => SyntaxKind::Arrow,
            RawToken::EqEq => SyntaxKind::EqEq,
            RawToken::BangEq => SyntaxKind::BangEq,
            RawToken::LtEq => SyntaxKind::LtEq,
            RawToken::GtEq => SyntaxKind::GtEq,
            RawToken::Lt => SyntaxKind::Lt,
            RawToken::Gt => SyntaxKind::Gt,
            RawToken::Plus => SyntaxKind::Plus,
            RawToken::Minus => SyntaxKind::Minus,
            RawToken::Star => SyntaxKind::Star,
            RawToken::Slash => SyntaxKind::Slash,
            RawToken::Amp => SyntaxKind::Amp,
            RawToken::Ident => SyntaxKind::Ident,
            RawToken::StringLit => SyntaxKind::StringLit,
            RawToken::FloatLit => SyntaxKind::FloatLit,
            RawToken::IntLit => SyntaxKind::IntLit,
        }
    }
}
