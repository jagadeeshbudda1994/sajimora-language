#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
#[repr(u16)]
pub enum SyntaxKind {
    // -------------------------------------------------------------------------
    // Trivia & Special Tokens
    // -------------------------------------------------------------------------
    Whitespace = 0,
    Newline,
    Comment,
    Indent,
    Dedent,
    Error,

    // -------------------------------------------------------------------------
    // Intent Block
    // -------------------------------------------------------------------------
    IntentPrompt, // ?>

    // -------------------------------------------------------------------------
    // Keywords
    // -------------------------------------------------------------------------
    KwDefine,
    KwChoices,
    KwFor,
    KwSchema,
    KwVersion,
    KwIs,
    KwDefault,
    KwPreviously,
    KwIn,
    KwUpcast,
    KwFrom,
    KwAs,
    KwSet,
    KwTo,
    KwDowncast,
    KwError,
    KwWith,
    KwStatus,
    KwNative,
    KwLibrary,
    KwSource,
    KwIsolation,
    KwRequires,
    KwCapabilities,
    KwInProcess,
    KwSubprocessWorker,
    KwService,
    KwUsing,
    KwReturns,
    KwOr,
    KwAnd,
    KwNot,
    KwBody,
    KwIf,
    KwOtherwise,
    KwFail,
    KwReturn,
    KwHas,
    KwRecord,
    KwWhere,
    KwSave,
    KwInto,
    KwFind,
    KwRun,
    KwConcurrently,
    KwSend,
    KwVia,
    KwRead,
    KwStart,
    KwApplication,
    KwSecret,
    KwEnv,
    KwConnect,
    KwDatabase,
    KwMailer,
    KwAt,
    KwPassword,
    KwServer,
    KwOn,
    KwPort,
    KwMount,
    KwDetach,
    KwSelf,
    KwTrue,
    KwFalse,
    KwNull,
    KwPublic,
    KwPermission,
    KwEach,
    KwOf,
    KwBreak,
    KwContinue,

    // HTTP Methods
    KwGet,
    KwPost,
    KwPut,
    KwPatch,
    KwDelete,

    // -------------------------------------------------------------------------
    // Literals & Identifiers
    // -------------------------------------------------------------------------
    Ident,
    StringLit,
    IntLit,
    FloatLit,

    // -------------------------------------------------------------------------
    // Punctuation & Operators
    // -------------------------------------------------------------------------
    Colon,    // :
    Comma,    // ,
    Dot,      // .
    LParen,   // (
    RParen,   // )
    LBracket, // [
    RBracket, // ]
    LBrace,   // {
    RBrace,   // }
    Arrow,    // ->
    EqEq,     // ==
    BangEq,   // !=
    Lt,       // <
    LtEq,     // <=
    Gt,       // >
    GtEq,     // >=
    Plus,     // +
    Minus,    // -
    Star,     // *
    Slash,    // /
    Amp,      // &

    // -------------------------------------------------------------------------
    // Composite CST Nodes
    // -------------------------------------------------------------------------
    SourceFile,
    ChoicesDecl,
    SchemaDecl,
    RecordDecl,
    FieldDecl,
    AliasClause,
    UpcastBlock,
    DowncastBlock,
    ErrorDecl,
    ErrorVariant,
    NativeLibDecl,
    NativeProperty,
    ServiceDecl,
    CapabilityList,
    CapabilitySpec,
    CapabilityArg,
    RouteDecl,
    ParamList,
    Param,
    FunctionDecl,
    StartDecl,
    MountClause,
    PermissionClause,
    RequiresClause,
    ReturnClause,
    Block,

    // Statements
    LetStmt,
    IfStmt,
    ForInStmt,
    ForRangeStmt,
    BreakStmt,
    ContinueStmt,
    FindStmt,
    SaveStmt,
    SendStmt,
    ConcurrentStmt,
    FailStmt,
    ReturnStmt,
    AssignStmt,
    ReadSecretStmt,
    ReadEnvStmt,
    ConnectDbStmt,
    ConnectMailerStmt,
    StartServerStmt,
    MountStmt,
    ExprStmt,
    IntentStmt,

    // Expressions
    BinaryExpr,
    UnaryExpr,
    CallExpr,
    MemberExpr,
    IndexExpr,
    ListLitExpr,
    MapLitExpr,
    RecordQueryExpr,
    DetachExpr,
    SelfExpr,
    LiteralExpr,
    ParenExpr,
    PathExpr,
    IdentExpr,

    // Types
    NamedType,
    GenericType,
    UnionType,

    __LAST,
}

impl From<SyntaxKind> for rowan::SyntaxKind {
    fn from(kind: SyntaxKind) -> Self {
        Self(kind as u16)
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum SajimoraLanguage {}

impl rowan::Language for SajimoraLanguage {
    type Kind = SyntaxKind;
    fn kind_from_raw(raw: rowan::SyntaxKind) -> Self::Kind {
        assert!(
            raw.0 <= SyntaxKind::__LAST as u16,
            "unknown SyntaxKind: {}",
            raw.0
        );
        unsafe { std::mem::transmute::<u16, SyntaxKind>(raw.0) }
    }
    fn kind_to_raw(kind: Self::Kind) -> rowan::SyntaxKind {
        kind.into()
    }
}

pub type SyntaxNode = rowan::SyntaxNode<SajimoraLanguage>;
pub type SyntaxToken = rowan::SyntaxToken<SajimoraLanguage>;
pub type SyntaxElement = rowan::SyntaxElement<SajimoraLanguage>;
pub type SyntaxNodeChildren = rowan::SyntaxNodeChildren<SajimoraLanguage>;
