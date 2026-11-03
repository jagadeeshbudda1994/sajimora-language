use crate::error::ParseError;
use rowan::GreenNodeBuilder;
use sajimora_syntax::{SyntaxKind, Token};

pub struct Parser<'a> {
    tokens: &'a [Token<'a>],
    pos: usize,
    builder: GreenNodeBuilder<'static>,
    errors: Vec<ParseError>,
}

pub fn is_ident_like(kind: SyntaxKind) -> bool {
    matches!(
        kind,
        SyntaxKind::Ident
            | SyntaxKind::KwStatus
            | SyntaxKind::KwPort
            | SyntaxKind::KwRead
            | SyntaxKind::KwSource
            | SyntaxKind::KwIsolation
            | SyntaxKind::KwVersion
            | SyntaxKind::KwDefault
            | SyntaxKind::KwFrom
            | SyntaxKind::KwTo
            | SyntaxKind::KwAs
            | SyntaxKind::KwIn
            | SyntaxKind::KwAt
            | SyntaxKind::KwOn
            | SyntaxKind::KwWith
            | SyntaxKind::KwWhere
            | SyntaxKind::KwInto
            | SyntaxKind::KwHas
            | SyntaxKind::KwRecord
            | SyntaxKind::KwSave
            | SyntaxKind::KwFind
            | SyntaxKind::KwSend
            | SyntaxKind::KwVia
            | SyntaxKind::KwDatabase
            | SyntaxKind::KwMailer
            | SyntaxKind::KwSecret
            | SyntaxKind::KwEnv
            | SyntaxKind::KwServer
            | SyntaxKind::KwApplication
            | SyntaxKind::KwPublic
            | SyntaxKind::KwPermission
            | SyntaxKind::KwEach
            | SyntaxKind::KwOf
            | SyntaxKind::KwBreak
            | SyntaxKind::KwContinue
    )
}

impl<'a> Parser<'a> {
    pub fn new(tokens: &'a [Token<'a>]) -> Self {
        Self {
            tokens,
            pos: 0,
            builder: GreenNodeBuilder::new(),
            errors: Vec::new(),
        }
    }

    pub fn parse(mut self) -> (rowan::GreenNode, Vec<ParseError>) {
        self.builder.start_node(SyntaxKind::SourceFile.into());
        self.eat_trivia();

        while !self.at_eof() {
            self.parse_top_level_item();
            self.eat_trivia();
        }

        self.builder.finish_node();
        (self.builder.finish(), self.errors)
    }

    // -------------------------------------------------------------------------
    // Helper Methods
    // -------------------------------------------------------------------------

    fn at_eof(&self) -> bool {
        self.pos >= self.tokens.len()
    }

    fn current_kind(&self) -> Option<SyntaxKind> {
        self.tokens.get(self.pos).map(|t| t.kind)
    }

    fn eat_trivia(&mut self) {
        while !self.at_eof() {
            let k = self.tokens[self.pos].kind;
            if matches!(
                k,
                SyntaxKind::Whitespace | SyntaxKind::Comment | SyntaxKind::Newline
            ) {
                self.builder.token(k.into(), self.tokens[self.pos].text);
                self.pos += 1;
            } else {
                break;
            }
        }
    }

    fn eat_ws_and_comments(&mut self) {
        while !self.at_eof() {
            let k = self.tokens[self.pos].kind;
            if matches!(k, SyntaxKind::Whitespace | SyntaxKind::Comment) {
                self.builder.token(k.into(), self.tokens[self.pos].text);
                self.pos += 1;
            } else {
                break;
            }
        }
    }

    fn bump(&mut self) {
        if !self.at_eof() {
            let tok = &self.tokens[self.pos];
            self.builder.token(tok.kind.into(), tok.text);
            self.pos += 1;
            self.eat_trivia();
        }
    }

    fn bump_no_trivia(&mut self) {
        if !self.at_eof() {
            let tok = &self.tokens[self.pos];
            self.builder.token(tok.kind.into(), tok.text);
            self.pos += 1;
        }
    }

    fn expect(&mut self, expected: SyntaxKind) -> bool {
        self.eat_trivia();
        if self.current_kind() == Some(expected) {
            self.bump();
            true
        } else {
            let (found, span) = if let Some(tok) = self.tokens.get(self.pos) {
                (
                    format!("{:?}", tok.kind),
                    (tok.range.start, tok.range.len()).into(),
                )
            } else {
                ("EOF".to_string(), (0, 0).into())
            };
            self.errors.push(ParseError::UnexpectedToken {
                expected: format!("{:?}", expected),
                found,
                span,
            });
            false
        }
    }

    fn expect_ident_or_keyword(&mut self) -> bool {
        self.eat_trivia();
        if let Some(k) = self.current_kind() {
            if is_ident_like(k) {
                self.bump();
                return true;
            }
        }
        self.expect(SyntaxKind::Ident)
    }

    fn match_kind(&mut self, kind: SyntaxKind) -> bool {
        self.eat_trivia();
        if self.current_kind() == Some(kind) {
            self.bump();
            true
        } else {
            false
        }
    }

    fn find_next_code_token(&self, mut idx: usize) -> Option<usize> {
        while idx < self.tokens.len() {
            let k = self.tokens[idx].kind;
            if !matches!(
                k,
                SyntaxKind::Whitespace
                    | SyntaxKind::Comment
                    | SyntaxKind::Newline
                    | SyntaxKind::Indent
                    | SyntaxKind::Dedent
            ) {
                return Some(idx);
            }
            idx += 1;
        }
        None
    }

    // -------------------------------------------------------------------------
    // Top-Level Declarations
    // -------------------------------------------------------------------------

    fn parse_top_level_item(&mut self) {
        self.eat_trivia();
        match self.current_kind() {
            Some(SyntaxKind::KwDefine) => self.parse_define_item(),
            Some(SyntaxKind::KwTo) => self.parse_to_item(),
            Some(SyntaxKind::IntentPrompt) => self.parse_intent_prompt(),
            Some(SyntaxKind::Dedent) => {
                // Skip dangling dedent at root if any
                self.bump();
            }
            Some(_) => {
                let tok = &self.tokens[self.pos];
                self.errors.push(ParseError::UnexpectedToken {
                    expected: "top-level declaration (define, to, ?>)".into(),
                    found: format!("{:?}", tok.kind),
                    span: (tok.range.start, tok.range.len()).into(),
                });
                self.bump();
            }
            None => {}
        }
    }

    fn parse_intent_prompt(&mut self) {
        self.builder.start_node(SyntaxKind::IntentStmt.into());
        self.bump_no_trivia(); // ?>
        while !self.at_eof() && self.current_kind() != Some(SyntaxKind::Newline) {
            self.bump_no_trivia();
        }
        self.builder.finish_node();
    }

    fn parse_define_item(&mut self) {
        self.eat_trivia();
        assert_eq!(self.current_kind(), Some(SyntaxKind::KwDefine));

        let next_idx = self.find_next_code_token(self.pos + 1);
        match next_idx.and_then(|i| self.tokens.get(i).map(|t| t.kind)) {
            Some(SyntaxKind::KwChoices) => self.parse_choices_decl(),
            Some(SyntaxKind::KwSchema) => self.parse_schema_decl(),
            Some(SyntaxKind::KwRecord) => self.parse_record_decl(),
            Some(SyntaxKind::KwError) => self.parse_error_decl(),
            Some(SyntaxKind::KwNative) => self.parse_native_decl(),
            Some(SyntaxKind::KwService) => self.parse_service_decl(),
            _ => {
                let tok = &self.tokens[self.pos];
                self.errors.push(ParseError::General {
                    message: "Unknown define statement, expected choices, schema, record, error, native, or service".into(),
                    span: (tok.range.start, tok.range.len()).into(),
                });
                self.bump();
            }
        }
    }

    // 1. Choices: define choices for Role: \n INDENT Admin, Member \n DEDENT
    fn parse_choices_decl(&mut self) {
        self.builder.start_node(SyntaxKind::ChoicesDecl.into());
        self.bump(); // define
        self.bump(); // choices
        self.expect(SyntaxKind::KwFor);
        self.expect(SyntaxKind::Ident);
        self.expect(SyntaxKind::Colon);

        self.expect(SyntaxKind::Indent);
        while !self.at_eof() && self.current_kind() != Some(SyntaxKind::Dedent) {
            self.eat_trivia();
            if self.current_kind() == Some(SyntaxKind::Ident) {
                self.bump();
                if self.current_kind() == Some(SyntaxKind::Comma) {
                    self.bump();
                }
            } else {
                break;
            }
        }
        self.expect(SyntaxKind::Dedent);
        self.builder.finish_node();
    }

    // 2. Schema: define schema User version 2:
    fn parse_schema_decl(&mut self) {
        self.builder.start_node(SyntaxKind::SchemaDecl.into());
        self.bump(); // define
        self.bump(); // schema
        self.expect(SyntaxKind::Ident);

        if self.match_kind(SyntaxKind::KwVersion) {
            self.expect(SyntaxKind::IntLit);
        }
        self.expect(SyntaxKind::Colon);

        self.expect(SyntaxKind::Indent);
        while !self.at_eof() && self.current_kind() != Some(SyntaxKind::Dedent) {
            self.eat_trivia();
            match self.current_kind() {
                Some(SyntaxKind::KwUpcast) => self.parse_upcast_block(),
                Some(SyntaxKind::KwDowncast) => self.parse_downcast_block(),
                Some(k) if is_ident_like(k) => self.parse_field_decl(),
                Some(SyntaxKind::Dedent) => break,
                _ => {
                    self.bump();
                }
            }
        }
        self.expect(SyntaxKind::Dedent);
        self.builder.finish_node();
    }

    // 2b. Record: define record Point: \n INDENT x as Int \n y as Int \n DEDENT
    fn parse_record_decl(&mut self) {
        self.builder.start_node(SyntaxKind::RecordDecl.into());
        self.bump(); // define
        self.bump(); // record
        self.expect(SyntaxKind::Ident);
        self.expect(SyntaxKind::Colon);

        self.expect(SyntaxKind::Indent);
        while !self.at_eof() && self.current_kind() != Some(SyntaxKind::Dedent) {
            self.eat_trivia();
            match self.current_kind() {
                Some(k) if is_ident_like(k) => self.parse_field_decl(),
                Some(SyntaxKind::Dedent) => break,
                _ => {
                    self.bump();
                }
            }
        }
        self.expect(SyntaxKind::Dedent);
        self.builder.finish_node();
    }

    fn parse_field_decl(&mut self) {
        self.builder.start_node(SyntaxKind::FieldDecl.into());
        self.expect_ident_or_keyword(); // field name (e.g. status, id, role)
        if !self.match_kind(SyntaxKind::KwIs) && !self.match_kind(SyntaxKind::KwAs) {
            self.expect(SyntaxKind::KwIs);
        }
        self.parse_type();

        if self.match_kind(SyntaxKind::Comma) {
            if self.match_kind(SyntaxKind::KwDefault) {
                self.parse_expr();
            }
        }

        // Optional: (previously "name" in version 1)
        if self.current_kind() == Some(SyntaxKind::LParen) {
            self.parse_alias_clause();
        }

        self.builder.finish_node();
    }

    fn parse_alias_clause(&mut self) {
        self.builder.start_node(SyntaxKind::AliasClause.into());
        self.bump(); // (
        self.expect(SyntaxKind::KwPreviously);
        self.expect(SyntaxKind::StringLit);
        self.expect(SyntaxKind::KwIn);
        self.expect(SyntaxKind::KwVersion);
        self.expect(SyntaxKind::IntLit);
        self.expect(SyntaxKind::RParen);
        self.builder.finish_node();
    }

    fn parse_upcast_block(&mut self) {
        self.builder.start_node(SyntaxKind::UpcastBlock.into());
        self.bump(); // upcast
        self.expect(SyntaxKind::KwFrom);
        self.expect(SyntaxKind::KwVersion);
        self.expect(SyntaxKind::IntLit);
        if self.match_kind(SyntaxKind::KwAs) {
            self.expect(SyntaxKind::Ident);
        }
        self.expect(SyntaxKind::Colon);

        self.expect(SyntaxKind::Indent);
        while !self.at_eof() && self.current_kind() != Some(SyntaxKind::Dedent) {
            self.eat_trivia();
            if self.current_kind() == Some(SyntaxKind::KwSet) {
                self.parse_assign_stmt();
            } else if self.current_kind() == Some(SyntaxKind::Dedent) {
                break;
            } else {
                self.bump();
            }
        }
        self.expect(SyntaxKind::Dedent);
        self.builder.finish_node();
    }

    fn parse_downcast_block(&mut self) {
        self.builder.start_node(SyntaxKind::DowncastBlock.into());
        self.bump(); // downcast
        self.expect(SyntaxKind::KwTo);
        self.expect(SyntaxKind::KwVersion);
        self.expect(SyntaxKind::IntLit);
        self.expect(SyntaxKind::Colon);

        self.expect(SyntaxKind::Indent);
        while !self.at_eof() && self.current_kind() != Some(SyntaxKind::Dedent) {
            self.eat_trivia();
            if self.current_kind() == Some(SyntaxKind::KwSet) {
                self.parse_assign_stmt();
            } else if self.current_kind() == Some(SyntaxKind::Dedent) {
                break;
            } else {
                self.bump();
            }
        }
        self.expect(SyntaxKind::Dedent);
        self.builder.finish_node();
    }

    // 3. Error: define error ApiError:
    fn parse_error_decl(&mut self) {
        self.builder.start_node(SyntaxKind::ErrorDecl.into());
        self.bump(); // define
        self.bump(); // error
        self.expect(SyntaxKind::Ident);
        self.expect(SyntaxKind::Colon);

        self.expect(SyntaxKind::Indent);
        while !self.at_eof() && self.current_kind() != Some(SyntaxKind::Dedent) {
            self.eat_trivia();
            if self.current_kind() == Some(SyntaxKind::Ident) {
                self.parse_error_variant();
            } else if self.current_kind() == Some(SyntaxKind::Dedent) {
                break;
            } else {
                self.bump();
            }
        }
        self.expect(SyntaxKind::Dedent);
        self.builder.finish_node();
    }

    fn parse_error_variant(&mut self) {
        self.builder.start_node(SyntaxKind::ErrorVariant.into());
        self.bump(); // Variant Ident (e.g. Conflict)

        if self.match_kind(SyntaxKind::LParen) {
            self.parse_param_list();
            self.expect(SyntaxKind::RParen);
        }

        self.expect(SyntaxKind::KwWith);
        self.expect(SyntaxKind::KwStatus);
        self.expect(SyntaxKind::IntLit);
        self.builder.finish_node();
    }

    // 4. Native library: define native library libcrypto:
    fn parse_native_decl(&mut self) {
        self.builder.start_node(SyntaxKind::NativeLibDecl.into());
        self.bump(); // define
        self.bump(); // native
        self.expect(SyntaxKind::KwLibrary);
        self.expect(SyntaxKind::Ident);
        self.expect(SyntaxKind::Colon);

        self.expect(SyntaxKind::Indent);
        while !self.at_eof() && self.current_kind() != Some(SyntaxKind::Dedent) {
            self.eat_trivia();
            match self.current_kind() {
                Some(SyntaxKind::KwSource) => {
                    self.builder.start_node(SyntaxKind::NativeProperty.into());
                    self.bump(); // source
                    self.expect(SyntaxKind::KwIs);
                    self.expect(SyntaxKind::StringLit);
                    self.builder.finish_node();
                }
                Some(SyntaxKind::KwIsolation) => {
                    self.builder.start_node(SyntaxKind::NativeProperty.into());
                    self.bump(); // isolation
                    self.expect(SyntaxKind::KwIs);
                    if !self.match_kind(SyntaxKind::KwInProcess) {
                        self.expect(SyntaxKind::KwSubprocessWorker);
                    }
                    self.builder.finish_node();
                }
                Some(SyntaxKind::KwRequires) => {
                    self.builder.start_node(SyntaxKind::NativeProperty.into());
                    self.bump(); // requires
                    self.expect(SyntaxKind::KwCapabilities);
                    self.expect(SyntaxKind::Colon);
                    self.expect(SyntaxKind::LBracket);
                    if self.current_kind() != Some(SyntaxKind::RBracket) {
                        self.parse_capability_list();
                    }
                    self.expect(SyntaxKind::RBracket);
                    self.builder.finish_node();
                }
                Some(SyntaxKind::Dedent) => break,
                _ => {
                    self.bump();
                }
            }
        }
        self.expect(SyntaxKind::Dedent);
        self.builder.finish_node();
    }

    // 5. Service: define service UserService using database as db (read, write), mailer as mail (send):
    fn parse_service_decl(&mut self) {
        self.builder.start_node(SyntaxKind::ServiceDecl.into());
        self.bump(); // define
        self.bump(); // service
        self.expect(SyntaxKind::Ident);

        if self.match_kind(SyntaxKind::KwUsing) {
            self.parse_capability_list();
        }
        self.expect(SyntaxKind::Colon);

        self.expect(SyntaxKind::Indent);
        while !self.at_eof() && self.current_kind() != Some(SyntaxKind::Dedent) {
            self.eat_trivia();
            if self.current_kind() == Some(SyntaxKind::KwTo) {
                self.parse_route_decl();
            } else if self.current_kind() == Some(SyntaxKind::IntentPrompt) {
                self.parse_intent_prompt();
            } else if self.current_kind() == Some(SyntaxKind::Dedent) {
                break;
            } else {
                self.bump();
            }
        }
        self.expect(SyntaxKind::Dedent);
        self.builder.finish_node();
    }

    fn parse_capability_list(&mut self) {
        self.builder.start_node(SyntaxKind::CapabilityList.into());
        loop {
            self.parse_capability_spec();
            if !self.match_kind(SyntaxKind::Comma) {
                break;
            }
        }
        self.builder.finish_node();
    }

    fn parse_capability_spec(&mut self) {
        self.builder.start_node(SyntaxKind::CapabilitySpec.into());
        self.eat_trivia();
        self.expect_ident_or_keyword(); // database, mailer, Network
        while self.match_kind(SyntaxKind::Dot) {
            self.expect_ident_or_keyword(); // Socket, fs, read
        }
        if self.match_kind(SyntaxKind::KwAs) {
            self.expect_ident_or_keyword(); // db, mail
        }
        if self.match_kind(SyntaxKind::LParen) {
            while !self.at_eof() && self.current_kind() != Some(SyntaxKind::RParen) {
                self.eat_trivia();
                if let Some(k) = self.current_kind() {
                    if is_ident_like(k) {
                        let next = self.find_next_code_token(self.pos + 1);
                        if next.and_then(|i| self.tokens.get(i).map(|t| t.kind))
                            == Some(SyntaxKind::Colon)
                        {
                            // Named arg e.g. port: 5432
                            self.builder.start_node(SyntaxKind::CapabilityArg.into());
                            self.bump(); // port
                            self.bump(); // :
                            self.parse_expr();
                            self.builder.finish_node();
                        } else {
                            self.bump(); // read, write, send
                        }
                    }
                }
                if !self.match_kind(SyntaxKind::Comma) {
                    break;
                }
            }
            self.expect(SyntaxKind::RParen);
        }
        self.builder.finish_node();
    }

    // 6. Route: to create user from POST "/api/users" with body as User -> returns User or ApiError:
    fn parse_route_decl(&mut self) {
        self.builder.start_node(SyntaxKind::RouteDecl.into());
        self.bump(); // to

        // Route phrase (e.g. "create user", "get user")
        while !self.at_eof() {
            self.eat_trivia();
            if self.current_kind() == Some(SyntaxKind::KwFrom) {
                break;
            }
            self.bump();
        }

        self.expect(SyntaxKind::KwFrom);

        // HTTP method
        if !self.match_kind(SyntaxKind::KwGet)
            && !self.match_kind(SyntaxKind::KwPost)
            && !self.match_kind(SyntaxKind::KwPut)
            && !self.match_kind(SyntaxKind::KwPatch)
            && !self.match_kind(SyntaxKind::KwDelete)
        {
            self.expect_ident_or_keyword();
        }

        self.expect(SyntaxKind::StringLit); // Path template

        // with body as User, or with params
        if self.match_kind(SyntaxKind::KwWith) {
            self.parse_param_list();
        }

        self.expect(SyntaxKind::Arrow);
        self.expect(SyntaxKind::KwReturns);
        self.parse_return_type();
        self.expect(SyntaxKind::Colon);

        self.parse_block();
        self.builder.finish_node();
    }

    fn parse_return_type(&mut self) {
        self.parse_type();
        if self.match_kind(SyntaxKind::KwOr) {
            self.builder.start_node(SyntaxKind::UnionType.into());
            self.parse_type();
            self.builder.finish_node();
        }
    }

    // 7. Standalone to items: to start application -> ... OR to function ...
    fn parse_to_item(&mut self) {
        let next1 = self.find_next_code_token(self.pos + 1);
        let next2 = next1.and_then(|i| self.find_next_code_token(i + 1));

        let is_start_app = next1.and_then(|i| self.tokens.get(i).map(|t| t.kind))
            == Some(SyntaxKind::KwStart)
            && next2.and_then(|i| self.tokens.get(i).map(|t| t.kind))
                == Some(SyntaxKind::KwApplication);

        if is_start_app {
            self.parse_start_decl();
        } else {
            self.parse_function_decl();
        }
    }

    fn parse_start_decl(&mut self) {
        self.builder.start_node(SyntaxKind::StartDecl.into());
        self.bump(); // to
        self.expect(SyntaxKind::KwStart);
        self.expect(SyntaxKind::KwApplication);

        let mut has_returns = false;
        let mut has_mount = false;
        let mut has_permission = false;
        let mut return_type_is_non_void = false;

        while !self.at_eof() {
            self.eat_trivia();
            match self.current_kind() {
                Some(SyntaxKind::Colon) | Some(SyntaxKind::Newline) | Some(SyntaxKind::Dedent) => {
                    break
                }
                Some(SyntaxKind::Arrow) => {
                    if has_returns {
                        let span = self
                            .tokens
                            .get(self.pos)
                            .map(|t| (t.range.start, t.range.len()).into())
                            .unwrap_or_else(|| (0, 0).into());
                        self.errors.push(ParseError::General {
                            message:
                                "Duplicate return type specification in application entry point"
                                    .into(),
                            span,
                        });
                    }
                    has_returns = true;
                    self.builder.start_node(SyntaxKind::ReturnClause.into());
                    self.bump(); // ->
                    self.expect(SyntaxKind::KwReturns);
                    let ret_start_pos = self.pos;
                    self.parse_return_type();
                    if let Some(tok) = self.tokens.get(ret_start_pos) {
                        if tok.kind == SyntaxKind::Ident && tok.text != "Void" {
                            return_type_is_non_void = true;
                        }
                    }
                    self.builder.finish_node();
                }
                Some(SyntaxKind::KwWith) => {
                    let next = self.find_next_code_token(self.pos + 1);
                    match next.and_then(|i| self.tokens.get(i).map(|t| t.kind)) {
                        Some(SyntaxKind::KwMount) => {
                            if has_mount {
                                let span = self
                                    .tokens
                                    .get(self.pos)
                                    .map(|t| (t.range.start, t.range.len()).into())
                                    .unwrap_or_else(|| (0, 0).into());
                                self.errors.push(ParseError::General {
                                    message: "Duplicate mount clause: an entry point can only mount services once".into(),
                                    span,
                                });
                            }
                            has_mount = true;
                            self.parse_mount_clause();
                        }
                        Some(SyntaxKind::KwPermission) => {
                            if has_permission {
                                let span = self
                                    .tokens
                                    .get(self.pos)
                                    .map(|t| (t.range.start, t.range.len()).into())
                                    .unwrap_or_else(|| (0, 0).into());
                                self.errors.push(ParseError::General {
                                    message:
                                        "Duplicate permission clause in application entry point"
                                            .into(),
                                    span,
                                });
                            }
                            has_permission = true;
                            self.parse_permission_clause();
                        }
                        _ => {
                            let span = self
                                .tokens
                                .get(self.pos)
                                .map(|t| (t.range.start, t.range.len()).into())
                                .unwrap_or_else(|| (0, 0).into());
                            self.errors.push(ParseError::General {
                                message: "Application entry point 'to start application' cannot take parameters; found 'with ...'".into(),
                                span,
                            });
                            self.bump();
                        }
                    }
                }
                _ => {
                    let (found, span) = if let Some(tok) = self.tokens.get(self.pos) {
                        (
                            format!("{:?}", tok.kind),
                            (tok.range.start, tok.range.len()).into(),
                        )
                    } else {
                        ("EOF".to_string(), (0, 0).into())
                    };
                    self.errors.push(ParseError::UnexpectedToken {
                        expected: "':' or entry point clause ('-> returns', 'with mount', 'with permission')".into(),
                        found,
                        span,
                    });
                    self.bump();
                }
            }
        }

        if has_mount && return_type_is_non_void {
            let span = self
                .tokens
                .get(self.pos)
                .map(|t| (t.range.start, t.range.len()).into())
                .unwrap_or_else(|| (0, 0).into());
            self.errors.push(ParseError::General {
                message: "Invalid service entry point return type: service entry points must return Void or an error union, found non-Void return type".into(),
                span,
            });
        }

        self.expect(SyntaxKind::Colon);
        self.parse_block();
        self.builder.finish_node();
    }

    fn parse_mount_clause(&mut self) {
        self.builder.start_node(SyntaxKind::MountClause.into());
        self.bump(); // with
        self.expect(SyntaxKind::KwMount);
        self.expect_ident_or_keyword(); // ServiceName
        if self.match_kind(SyntaxKind::LParen) {
            while !self.at_eof() && self.current_kind() != Some(SyntaxKind::RParen) {
                self.eat_trivia();
                self.parse_expr();
                if !self.match_kind(SyntaxKind::Comma) {
                    break;
                }
            }
            self.expect(SyntaxKind::RParen);
        }
        self.builder.finish_node();
    }

    fn parse_permission_clause(&mut self) {
        self.builder.start_node(SyntaxKind::PermissionClause.into());
        self.bump(); // with
        self.expect(SyntaxKind::KwPermission);
        self.expect(SyntaxKind::KwTo);
        while !self.at_eof() {
            self.eat_trivia();
            match self.current_kind() {
                Some(SyntaxKind::Colon)
                | Some(SyntaxKind::Arrow)
                | Some(SyntaxKind::KwWith)
                | Some(SyntaxKind::Newline)
                | Some(SyntaxKind::Dedent) => break,
                Some(_) => self.bump(),
                None => break,
            }
        }
        self.builder.finish_node();
    }

    fn parse_requires_clause(&mut self) {
        self.builder.start_node(SyntaxKind::RequiresClause.into());
        self.expect(SyntaxKind::KwRequires);
        self.parse_capability_list();
        self.builder.finish_node();
    }

    fn parse_function_decl(&mut self) {
        self.builder.start_node(SyntaxKind::FunctionDecl.into());
        self.bump(); // to

        if self.current_kind() == Some(SyntaxKind::KwPublic) {
            self.bump(); // public
        }

        let mut name_tokens = 0;
        while !self.at_eof() {
            self.eat_trivia();
            match self.current_kind() {
                Some(SyntaxKind::KwWith)
                | Some(SyntaxKind::KwRequires)
                | Some(SyntaxKind::Arrow)
                | Some(SyntaxKind::Colon)
                | Some(SyntaxKind::Newline)
                | Some(SyntaxKind::Dedent) => break,
                Some(_) => {
                    self.bump();
                    name_tokens += 1;
                }
                None => break,
            }
        }

        if name_tokens == 0 {
            let (found, span) = if let Some(tok) = self.tokens.get(self.pos) {
                (
                    format!("{:?}", tok.kind),
                    (tok.range.start, tok.range.len()).into(),
                )
            } else {
                ("EOF".to_string(), (0, 0).into())
            };
            self.errors.push(ParseError::UnexpectedToken {
                expected: "function name phrase".into(),
                found,
                span,
            });
        }

        // Optional: with <param_list>
        if self.match_kind(SyntaxKind::KwWith) {
            self.parse_param_list();
        }

        // Optional: requires <cap_list> before return type
        if self.current_kind() == Some(SyntaxKind::KwRequires) {
            self.parse_requires_clause();
        }

        // Optional: -> returns <return_type>
        if self.match_kind(SyntaxKind::Arrow) {
            self.builder.start_node(SyntaxKind::ReturnClause.into());
            self.expect(SyntaxKind::KwReturns);
            self.parse_return_type();
            self.builder.finish_node();
        }

        // Optional: requires <cap_list> after return type
        if self.current_kind() == Some(SyntaxKind::KwRequires) {
            self.parse_requires_clause();
        }

        self.expect(SyntaxKind::Colon);
        self.parse_block();
        self.builder.finish_node();
    }

    // 8. Block: Indent Stmt+ Dedent
    fn parse_block(&mut self) {
        self.builder.start_node(SyntaxKind::Block.into());
        self.expect(SyntaxKind::Indent);
        while !self.at_eof() && self.current_kind() != Some(SyntaxKind::Dedent) {
            self.eat_trivia();
            if self.current_kind() == Some(SyntaxKind::Dedent) {
                break;
            }
            self.parse_stmt();
        }
        self.expect(SyntaxKind::Dedent);
        self.builder.finish_node();
    }

    // 9. Statements
    fn parse_stmt(&mut self) {
        self.eat_trivia();
        if self.current_kind() == Some(SyntaxKind::Ident)
            && self.tokens.get(self.pos).map(|t| t.text) == Some("let")
        {
            self.parse_let_stmt();
            return;
        }

        match self.current_kind() {
            Some(SyntaxKind::KwIf) => self.parse_if_stmt(),
            Some(SyntaxKind::KwFor) => self.parse_for_stmt(),
            Some(SyntaxKind::KwBreak) => self.parse_break_stmt(),
            Some(SyntaxKind::KwContinue) => self.parse_continue_stmt(),
            Some(SyntaxKind::KwFind) => self.parse_find_stmt(),
            Some(SyntaxKind::KwSave) => self.parse_save_stmt(),
            Some(SyntaxKind::KwSend) => self.parse_send_stmt(),
            Some(SyntaxKind::KwRun) => self.parse_run_stmt(),
            Some(SyntaxKind::KwFail) => self.parse_fail_stmt(),
            Some(SyntaxKind::KwReturn) => self.parse_return_stmt(),
            Some(SyntaxKind::KwSet) => self.parse_assign_stmt(),
            Some(SyntaxKind::KwRead) => self.parse_read_stmt(),
            Some(SyntaxKind::KwConnect) => self.parse_connect_stmt(),
            Some(SyntaxKind::KwStart) => self.parse_start_server_stmt(),
            Some(SyntaxKind::KwMount) => self.parse_mount_stmt(),
            Some(SyntaxKind::IntentPrompt) => self.parse_intent_prompt(),
            Some(_) => {
                self.builder.start_node(SyntaxKind::ExprStmt.into());
                self.parse_expr();
                self.builder.finish_node();
            }
            None => {}
        }
    }

    fn parse_let_stmt(&mut self) {
        self.builder.start_node(SyntaxKind::LetStmt.into());
        self.bump(); // let

        if self.current_kind() == Some(SyntaxKind::Ident)
            && self.tokens.get(self.pos).map(|t| t.text) == Some("mutable")
        {
            self.bump();
        }

        self.expect_ident_or_keyword();

        if self.match_kind(SyntaxKind::KwAs) {
            self.parse_type();
        }

        if self.current_kind() == Some(SyntaxKind::Ident)
            && self.tokens.get(self.pos).map(|t| t.text) == Some("be")
        {
            self.bump();
        } else {
            self.expect_ident_or_keyword();
        }

        self.parse_expr();
        self.builder.finish_node();
    }

    fn parse_if_stmt(&mut self) {
        self.builder.start_node(SyntaxKind::IfStmt.into());
        self.bump(); // if
        self.parse_expr();
        self.expect(SyntaxKind::Colon);
        self.parse_block();

        if self.match_kind(SyntaxKind::KwOtherwise) {
            self.expect(SyntaxKind::Colon);
            self.parse_block();
        }
        self.builder.finish_node();
    }

    fn parse_for_stmt(&mut self) {
        let next_tok = self.find_next_code_token(self.pos + 1);
        if next_tok.and_then(|i| self.tokens.get(i).map(|t| t.kind)) == Some(SyntaxKind::KwEach) {
            self.parse_for_in_stmt();
        } else {
            self.parse_for_range_stmt();
        }
    }

    fn parse_for_in_stmt(&mut self) {
        self.builder.start_node(SyntaxKind::ForInStmt.into());
        self.bump(); // for
        self.expect(SyntaxKind::KwEach);
        self.expect_ident_or_keyword(); // item
        self.expect(SyntaxKind::KwIn);
        self.parse_expr(); // collection
        self.expect(SyntaxKind::Colon);
        self.parse_block();
        self.builder.finish_node();
    }

    fn parse_for_range_stmt(&mut self) {
        self.builder.start_node(SyntaxKind::ForRangeStmt.into());
        self.bump(); // for
        self.expect_ident_or_keyword(); // index
        self.expect(SyntaxKind::KwFrom);
        self.parse_expr(); // start
        self.expect(SyntaxKind::KwTo);
        self.parse_expr(); // end
        self.expect(SyntaxKind::Colon);
        self.parse_block();
        self.builder.finish_node();
    }

    fn parse_break_stmt(&mut self) {
        self.builder.start_node(SyntaxKind::BreakStmt.into());
        self.bump_no_trivia(); // break
        self.eat_ws_and_comments();
        self.builder.finish_node();
    }

    fn parse_continue_stmt(&mut self) {
        self.builder.start_node(SyntaxKind::ContinueStmt.into());
        self.bump_no_trivia(); // continue
        self.eat_ws_and_comments();
        self.builder.finish_node();
    }

    fn parse_find_stmt(&mut self) {
        self.builder.start_node(SyntaxKind::FindStmt.into());
        self.bump(); // find
        self.expect(SyntaxKind::KwRecord);
        self.expect(SyntaxKind::KwIn);
        self.parse_expr(); // db.users
        self.expect(SyntaxKind::KwWhere);
        self.parse_expr(); // condition
        self.expect(SyntaxKind::KwInto);
        self.expect(SyntaxKind::Ident); // target

        // Optional indented continuation: otherwise fail with ApiError.NotFound(...)
        self.eat_trivia();
        let has_indent = self.match_kind(SyntaxKind::Indent);
        if self.match_kind(SyntaxKind::KwOtherwise) {
            self.expect(SyntaxKind::KwFail);
            self.expect(SyntaxKind::KwWith);
            self.parse_expr();
            if has_indent {
                self.expect(SyntaxKind::Dedent);
            }
        }
        self.builder.finish_node();
    }

    fn parse_save_stmt(&mut self) {
        self.builder.start_node(SyntaxKind::SaveStmt.into());
        self.bump(); // save
        self.parse_expr(); // body
        self.expect(SyntaxKind::KwInto);
        self.parse_expr(); // db.users
        self.expect(SyntaxKind::KwAs);
        self.expect(SyntaxKind::Ident); // saved_user
        self.builder.finish_node();
    }

    fn parse_send_stmt(&mut self) {
        self.builder.start_node(SyntaxKind::SendStmt.into());
        self.bump(); // send
        self.expect(SyntaxKind::Ident); // welcome_email
        self.expect(SyntaxKind::KwVia);
        self.expect(SyntaxKind::Ident); // mail
        self.expect(SyntaxKind::KwTo);
        self.parse_expr(); // recipient
        self.builder.finish_node();
    }

    fn parse_run_stmt(&mut self) {
        self.builder.start_node(SyntaxKind::ConcurrentStmt.into());
        self.bump(); // run
        self.expect(SyntaxKind::KwConcurrently);
        self.expect(SyntaxKind::Colon);
        self.parse_block();
        self.builder.finish_node();
    }

    fn parse_fail_stmt(&mut self) {
        self.builder.start_node(SyntaxKind::FailStmt.into());
        self.bump(); // fail
        self.expect(SyntaxKind::KwWith);
        self.parse_expr();
        self.builder.finish_node();
    }

    fn parse_return_stmt(&mut self) {
        self.builder.start_node(SyntaxKind::ReturnStmt.into());
        self.bump_no_trivia(); // return
        self.eat_ws_and_comments();
        if !self.at_eof()
            && !matches!(
                self.current_kind(),
                Some(SyntaxKind::Newline) | Some(SyntaxKind::Dedent)
            )
        {
            self.parse_expr();
        }
        self.builder.finish_node();
    }

    fn parse_assign_stmt(&mut self) {
        self.builder.start_node(SyntaxKind::AssignStmt.into());
        self.bump(); // set
        self.expect_ident_or_keyword();
        while self.match_kind(SyntaxKind::Dot) {
            self.expect_ident_or_keyword();
        }
        self.expect(SyntaxKind::KwTo);
        self.parse_expr();
        self.builder.finish_node();
    }

    fn parse_read_stmt(&mut self) {
        self.bump(); // read
        self.eat_trivia();
        if self.match_kind(SyntaxKind::KwSecret) {
            self.builder.start_node(SyntaxKind::ReadSecretStmt.into());
            self.parse_expr();
            self.expect(SyntaxKind::KwInto);
            self.expect(SyntaxKind::Ident);
            self.builder.finish_node();
        } else if self.match_kind(SyntaxKind::KwEnv) {
            self.builder.start_node(SyntaxKind::ReadEnvStmt.into());
            self.parse_expr();
            self.expect(SyntaxKind::KwInto);
            self.expect(SyntaxKind::Ident);
            self.builder.finish_node();
        } else {
            self.parse_expr();
        }
    }

    fn parse_connect_stmt(&mut self) {
        self.bump(); // connect
        self.eat_trivia();
        if self.match_kind(SyntaxKind::KwDatabase) {
            self.builder.start_node(SyntaxKind::ConnectDbStmt.into());
            self.expect(SyntaxKind::KwAt);
            self.parse_expr();
            self.expect(SyntaxKind::KwWith);
            self.expect(SyntaxKind::KwPassword);
            self.parse_expr();
            self.expect(SyntaxKind::KwInto);
            self.expect(SyntaxKind::Ident);
            self.builder.finish_node();
        } else if self.match_kind(SyntaxKind::KwMailer) {
            self.builder
                .start_node(SyntaxKind::ConnectMailerStmt.into());
            self.expect(SyntaxKind::KwAt);
            self.parse_expr();
            self.expect(SyntaxKind::KwInto);
            self.expect(SyntaxKind::Ident);
            self.builder.finish_node();
        } else {
            self.parse_expr();
        }
    }

    fn parse_start_server_stmt(&mut self) {
        self.builder.start_node(SyntaxKind::StartServerStmt.into());
        self.bump(); // start
        self.expect(SyntaxKind::KwServer);
        self.expect(SyntaxKind::KwOn);
        self.expect(SyntaxKind::KwPort);
        self.expect(SyntaxKind::IntLit);
        self.expect(SyntaxKind::KwWith);
        self.expect(SyntaxKind::Colon);
        self.parse_block();
        self.builder.finish_node();
    }

    fn parse_mount_stmt(&mut self) {
        self.builder.start_node(SyntaxKind::MountStmt.into());
        self.bump(); // mount
        self.expect(SyntaxKind::Ident);
        self.expect(SyntaxKind::LParen);
        while !self.at_eof() && self.current_kind() != Some(SyntaxKind::RParen) {
            self.parse_expr();
            if !self.match_kind(SyntaxKind::Comma) {
                break;
            }
        }
        self.expect(SyntaxKind::RParen);
        self.builder.finish_node();
    }

    // 10. Parameters & Types
    fn parse_param_list(&mut self) {
        self.builder.start_node(SyntaxKind::ParamList.into());
        loop {
            self.parse_param();
            if !self.match_kind(SyntaxKind::Comma) {
                break;
            }
        }
        self.builder.finish_node();
    }

    fn parse_param(&mut self) {
        self.builder.start_node(SyntaxKind::Param.into());
        self.eat_trivia();
        if self.match_kind(SyntaxKind::KwBody) {
            self.expect(SyntaxKind::KwAs);
            self.parse_type();
        } else {
            self.expect_ident_or_keyword(); // Ident
            if self.match_kind(SyntaxKind::KwIs) || self.match_kind(SyntaxKind::KwAs) {
                self.parse_type();
            }
        }
        self.builder.finish_node();
    }

    fn parse_type(&mut self) {
        self.eat_trivia();
        if let Some(k) = self.current_kind() {
            if is_ident_like(k) {
                let next = self.find_next_code_token(self.pos + 1);
                if next.and_then(|i| self.tokens.get(i).map(|t| t.kind)) == Some(SyntaxKind::Lt) {
                    self.builder.start_node(SyntaxKind::GenericType.into());
                    self.bump(); // List, Optional, Map
                    self.bump(); // <
                    loop {
                        self.parse_type();
                        if !self.match_kind(SyntaxKind::Comma) {
                            break;
                        }
                    }
                    self.expect(SyntaxKind::Gt);
                    self.builder.finish_node();
                } else if next.and_then(|i| self.tokens.get(i).map(|t| t.kind))
                    == Some(SyntaxKind::KwOf)
                {
                    self.builder.start_node(SyntaxKind::GenericType.into());
                    self.bump(); // List, Map
                    self.bump(); // of
                    self.parse_type();
                    if self.match_kind(SyntaxKind::KwTo) {
                        self.parse_type();
                    }
                    self.builder.finish_node();
                } else {
                    self.builder.start_node(SyntaxKind::NamedType.into());
                    self.bump();
                    self.builder.finish_node();
                }
                return;
            }
        }
        self.bump();
    }

    // 11. Expressions
    fn parse_expr(&mut self) {
        self.parse_logical_or();
    }

    fn parse_logical_or(&mut self) {
        self.parse_logical_and();
        while self.match_kind(SyntaxKind::KwOr) {
            self.builder.start_node(SyntaxKind::BinaryExpr.into());
            self.parse_logical_and();
            self.builder.finish_node();
        }
    }

    fn parse_logical_and(&mut self) {
        self.parse_query_expr();
        while self.match_kind(SyntaxKind::KwAnd) {
            self.builder.start_node(SyntaxKind::BinaryExpr.into());
            self.parse_query_expr();
            self.builder.finish_node();
        }
    }

    // Record query: db has record in users where email is body.email
    fn parse_query_expr(&mut self) {
        self.parse_comparison();
        self.eat_trivia();
        if self.match_kind(SyntaxKind::KwHas) {
            self.builder.start_node(SyntaxKind::RecordQueryExpr.into());
            self.expect(SyntaxKind::KwRecord);
            self.expect(SyntaxKind::KwIn);
            self.expect(SyntaxKind::Ident);
            self.expect(SyntaxKind::KwWhere);
            self.parse_comparison();
            self.builder.finish_node();
        }
    }

    fn parse_comparison(&mut self) {
        self.parse_additive();
        self.eat_trivia();
        if matches!(
            self.current_kind(),
            Some(SyntaxKind::EqEq)
                | Some(SyntaxKind::BangEq)
                | Some(SyntaxKind::KwIs)
                | Some(SyntaxKind::Lt)
                | Some(SyntaxKind::LtEq)
                | Some(SyntaxKind::Gt)
                | Some(SyntaxKind::GtEq)
        ) {
            self.builder.start_node(SyntaxKind::BinaryExpr.into());
            self.bump();
            self.parse_additive();
            self.builder.finish_node();
        }
    }

    fn parse_additive(&mut self) {
        self.parse_multiplicative();
        while matches!(
            self.current_kind(),
            Some(SyntaxKind::Plus) | Some(SyntaxKind::Minus)
        ) {
            self.builder.start_node(SyntaxKind::BinaryExpr.into());
            self.bump();
            self.parse_multiplicative();
            self.builder.finish_node();
        }
    }

    fn parse_multiplicative(&mut self) {
        self.parse_unary();
        while matches!(
            self.current_kind(),
            Some(SyntaxKind::Star) | Some(SyntaxKind::Slash)
        ) {
            self.builder.start_node(SyntaxKind::BinaryExpr.into());
            self.bump();
            self.parse_unary();
            self.builder.finish_node();
        }
    }

    fn parse_unary(&mut self) {
        if matches!(
            self.current_kind(),
            Some(SyntaxKind::KwNot) | Some(SyntaxKind::Minus) | Some(SyntaxKind::Amp)
        ) {
            self.builder.start_node(SyntaxKind::UnaryExpr.into());
            self.bump();
            if self.current_kind() == Some(SyntaxKind::Ident)
                && self.tokens.get(self.pos).map(|t| t.text) == Some("mutable")
            {
                self.bump();
            }
            self.parse_postfix();
            self.builder.finish_node();
        } else {
            self.parse_postfix();
        }
    }

    fn parse_postfix(&mut self) {
        self.parse_primary();
        loop {
            self.eat_ws_and_comments();
            if self.match_kind(SyntaxKind::Dot) {
                self.builder.start_node(SyntaxKind::MemberExpr.into());
                self.expect_ident_or_keyword();
                self.builder.finish_node();
            } else if self.match_kind(SyntaxKind::LParen) {
                self.builder.start_node(SyntaxKind::CallExpr.into());
                while !self.at_eof() && self.current_kind() != Some(SyntaxKind::RParen) {
                    self.parse_expr();
                    if !self.match_kind(SyntaxKind::Comma) {
                        break;
                    }
                }
                self.expect(SyntaxKind::RParen);
                self.builder.finish_node();
            } else if self.match_kind(SyntaxKind::LBracket) {
                self.builder.start_node(SyntaxKind::IndexExpr.into());
                self.parse_expr();
                self.expect(SyntaxKind::RBracket);
                self.builder.finish_node();
            } else if self.match_kind(SyntaxKind::LBrace) {
                self.builder.start_node(SyntaxKind::MapLitExpr.into());
                while !self.at_eof() && self.current_kind() != Some(SyntaxKind::RBrace) {
                    self.parse_expr();
                    self.expect(SyntaxKind::Colon);
                    self.parse_expr();
                    if !self.match_kind(SyntaxKind::Comma) {
                        break;
                    }
                }
                self.expect(SyntaxKind::RBrace);
                self.builder.finish_node();
            } else {
                break;
            }
        }
    }

    fn parse_primary(&mut self) {
        self.eat_trivia();
        match self.current_kind() {
            Some(SyntaxKind::StringLit)
            | Some(SyntaxKind::IntLit)
            | Some(SyntaxKind::FloatLit)
            | Some(SyntaxKind::KwTrue)
            | Some(SyntaxKind::KwFalse)
            | Some(SyntaxKind::KwNull) => {
                self.builder.start_node(SyntaxKind::LiteralExpr.into());
                self.bump();
                self.builder.finish_node();
            }
            Some(SyntaxKind::KwDetach) => {
                self.builder.start_node(SyntaxKind::DetachExpr.into());
                self.bump(); // detach
                self.expect(SyntaxKind::LParen);
                self.parse_expr();
                self.expect(SyntaxKind::RParen);
                self.builder.finish_node();
            }
            Some(SyntaxKind::KwSelf) => {
                self.builder.start_node(SyntaxKind::SelfExpr.into());
                self.bump(); // self
                self.builder.finish_node();
            }
            Some(SyntaxKind::LParen) => {
                self.builder.start_node(SyntaxKind::ParenExpr.into());
                self.bump();
                self.parse_expr();
                self.expect(SyntaxKind::RParen);
                self.builder.finish_node();
            }
            Some(SyntaxKind::LBracket) => {
                self.builder.start_node(SyntaxKind::ListLitExpr.into());
                self.bump(); // [
                while !self.at_eof() && self.current_kind() != Some(SyntaxKind::RBracket) {
                    self.parse_expr();
                    if !self.match_kind(SyntaxKind::Comma) {
                        break;
                    }
                }
                self.expect(SyntaxKind::RBracket);
                self.builder.finish_node();
            }
            Some(SyntaxKind::LBrace) => {
                self.builder.start_node(SyntaxKind::MapLitExpr.into());
                self.bump(); // {
                while !self.at_eof() && self.current_kind() != Some(SyntaxKind::RBrace) {
                    self.parse_expr();
                    self.expect(SyntaxKind::Colon);
                    self.parse_expr();
                    if !self.match_kind(SyntaxKind::Comma) {
                        break;
                    }
                }
                self.expect(SyntaxKind::RBrace);
                self.builder.finish_node();
            }
            Some(k)
                if is_ident_like(k)
                    && self.tokens.get(self.pos).map(|t| t.text) == Some("List") =>
            {
                let next = self.find_next_code_token(self.pos + 1);
                if next.and_then(|i| self.tokens.get(i).map(|t| t.kind)) == Some(SyntaxKind::KwOf) {
                    self.builder.start_node(SyntaxKind::ListLitExpr.into());
                    self.bump(); // List
                    self.bump(); // of
                    self.parse_type();
                    self.expect(SyntaxKind::LBracket);
                    while !self.at_eof() && self.current_kind() != Some(SyntaxKind::RBracket) {
                        self.parse_expr();
                        if !self.match_kind(SyntaxKind::Comma) {
                            break;
                        }
                    }
                    self.expect(SyntaxKind::RBracket);
                    self.builder.finish_node();
                    return;
                }
                self.builder.start_node(SyntaxKind::IdentExpr.into());
                self.bump();
                self.builder.finish_node();
            }
            Some(k)
                if is_ident_like(k) && self.tokens.get(self.pos).map(|t| t.text) == Some("Map") =>
            {
                let next = self.find_next_code_token(self.pos + 1);
                if next.and_then(|i| self.tokens.get(i).map(|t| t.kind)) == Some(SyntaxKind::KwOf) {
                    self.builder.start_node(SyntaxKind::MapLitExpr.into());
                    self.bump(); // Map
                    self.bump(); // of
                    self.parse_type();
                    self.expect(SyntaxKind::KwTo);
                    self.parse_type();
                    self.expect(SyntaxKind::LBrace);
                    while !self.at_eof() && self.current_kind() != Some(SyntaxKind::RBrace) {
                        self.parse_expr();
                        self.expect(SyntaxKind::Colon);
                        self.parse_expr();
                        if !self.match_kind(SyntaxKind::Comma) {
                            break;
                        }
                    }
                    self.expect(SyntaxKind::RBrace);
                    self.builder.finish_node();
                    return;
                }
                self.builder.start_node(SyntaxKind::IdentExpr.into());
                self.bump();
                self.builder.finish_node();
            }
            Some(k) if is_ident_like(k) => {
                self.builder.start_node(SyntaxKind::IdentExpr.into());
                self.bump();
                self.builder.finish_node();
            }
            _ => {
                if !self.at_eof() {
                    self.bump();
                }
            }
        }
    }
}
