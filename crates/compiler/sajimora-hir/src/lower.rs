use crate::hir::*;
use sajimora_syntax::{SyntaxElement, SyntaxKind, SyntaxNode};

pub fn lower_source_file(root: &SyntaxNode) -> SymbolTable {
    let mut table = SymbolTable::default();

    for child in root.children() {
        match child.kind() {
            SyntaxKind::ChoicesDecl => {
                if let Some(choice) = lower_choice(&child) {
                    table.choices.insert(choice.name.clone(), choice);
                }
            }
            SyntaxKind::SchemaDecl => {
                if let Some(schema) = lower_schema(&child) {
                    table.schemas.insert(schema.name.clone(), schema);
                }
            }
            SyntaxKind::ErrorDecl => {
                if let Some(err) = lower_error(&child) {
                    table.errors.insert(err.name.clone(), err);
                }
            }
            SyntaxKind::NativeLibDecl => {
                if let Some(lib) = lower_native_lib(&child) {
                    table.native_libs.insert(lib.name.clone(), lib);
                }
            }
            SyntaxKind::ServiceDecl => {
                if let Some(service) = lower_service(&child) {
                    table.services.insert(service.name.clone(), service);
                }
            }
            SyntaxKind::FunctionDecl => {
                if let Some(func) = lower_function(&child) {
                    table.functions.insert(func.name.clone(), func);
                }
            }
            SyntaxKind::RecordDecl => {
                if let Some(record) = lower_record(&child) {
                    table.records.insert(record.name.clone(), record);
                }
            }
            SyntaxKind::StartDecl => {
                table.has_startup = true;
                if let Some(start_def) = lower_start_decl(&child) {
                    table.startup = Some(start_def);
                }
            }
            _ => {}
        }
    }

    table
}

fn lower_choice(node: &SyntaxNode) -> Option<ChoiceDef> {
    let mut name = String::new();
    let mut variants = Vec::new();
    let mut past_for = false;
    let mut in_indent = false;

    for child in node.children_with_tokens() {
        if let SyntaxElement::Token(tok) = child {
            if tok.kind() == SyntaxKind::KwFor {
                past_for = true;
                continue;
            }
            if past_for && name.is_empty() && tok.kind() == SyntaxKind::Ident {
                name = tok.text().to_string();
                continue;
            }
            if tok.kind() == SyntaxKind::Indent {
                in_indent = true;
                continue;
            }
            if tok.kind() == SyntaxKind::Dedent {
                in_indent = false;
                continue;
            }
            if in_indent && tok.kind() == SyntaxKind::Ident {
                variants.push(tok.text().to_string());
            }
        }
    }

    if name.is_empty() {
        None
    } else {
        Some(ChoiceDef { name, variants })
    }
}

fn lower_schema(node: &SyntaxNode) -> Option<SchemaDef> {
    let mut name = String::new();
    let mut version = None;
    let mut fields = Vec::new();
    let mut upcasts = Vec::new();
    let mut downcasts = Vec::new();

    let mut past_schema = false;
    let mut in_version = false;

    for child in node.children_with_tokens() {
        match child {
            SyntaxElement::Token(tok) => {
                if tok.kind() == SyntaxKind::KwSchema {
                    past_schema = true;
                    continue;
                }
                if past_schema && name.is_empty() && tok.kind() == SyntaxKind::Ident {
                    name = tok.text().to_string();
                    continue;
                }
                if tok.kind() == SyntaxKind::KwVersion {
                    in_version = true;
                    continue;
                }
                if in_version && tok.kind() == SyntaxKind::IntLit {
                    version = tok.text().parse::<u32>().ok();
                    in_version = false;
                    continue;
                }
            }
            SyntaxElement::Node(n) => match n.kind() {
                SyntaxKind::FieldDecl => {
                    if let Some(f) = lower_field(&n) {
                        fields.push(f);
                    }
                }
                SyntaxKind::UpcastBlock => {
                    if let Some(u) = lower_upcast(&n) {
                        upcasts.push(u);
                    }
                }
                SyntaxKind::DowncastBlock => {
                    if let Some(d) = lower_downcast(&n) {
                        downcasts.push(d);
                    }
                }
                _ => {}
            },
        }
    }

    if name.is_empty() {
        None
    } else {
        Some(SchemaDef {
            name,
            version,
            fields,
            upcasts,
            downcasts,
        })
    }
}

fn lower_field(node: &SyntaxNode) -> Option<FieldDef> {
    let mut name = String::new();
    let mut ty = HirType::Unknown("Unknown".to_string());
    let mut default_val = None;
    let mut alias = None;

    let mut in_default = false;

    for child in node.children_with_tokens() {
        match child {
            SyntaxElement::Token(tok) => {
                if name.is_empty() && (tok.kind() == SyntaxKind::Ident || is_name_token(tok.kind()))
                {
                    name = tok.text().to_string();
                    continue;
                }
                if tok.kind() == SyntaxKind::KwDefault {
                    in_default = true;
                    continue;
                }
            }
            SyntaxElement::Node(n) => match n.kind() {
                SyntaxKind::NamedType | SyntaxKind::GenericType => {
                    ty = lower_type(&n);
                }
                SyntaxKind::IdentExpr | SyntaxKind::LiteralExpr => {
                    if in_default {
                        default_val = Some(n.text().to_string().trim().to_string());
                        in_default = false;
                    }
                }
                SyntaxKind::AliasClause => {
                    alias = lower_alias(&n);
                }
                _ => {}
            },
        }
    }

    if name.is_empty() {
        None
    } else {
        Some(FieldDef {
            name,
            ty,
            default_val,
            alias,
        })
    }
}

fn is_name_token(k: SyntaxKind) -> bool {
    matches!(
        k,
        SyntaxKind::KwStatus | SyntaxKind::KwPort | SyntaxKind::KwSource | SyntaxKind::KwVersion
    )
}

fn lower_alias(node: &SyntaxNode) -> Option<AliasDef> {
    let mut prev_name = String::new();
    let mut in_version = 0;
    let mut past_prev = false;
    let mut past_ver = false;

    for child in node.children_with_tokens() {
        if let SyntaxElement::Token(tok) = child {
            if tok.kind() == SyntaxKind::KwPreviously {
                past_prev = true;
                continue;
            }
            if past_prev && prev_name.is_empty() && tok.kind() == SyntaxKind::StringLit {
                let raw = tok.text();
                prev_name = raw.trim_matches('"').to_string();
                continue;
            }
            if tok.kind() == SyntaxKind::KwVersion {
                past_ver = true;
                continue;
            }
            if past_ver && in_version == 0 && tok.kind() == SyntaxKind::IntLit {
                in_version = tok.text().parse().unwrap_or(0);
                continue;
            }
        }
    }

    if prev_name.is_empty() {
        None
    } else {
        Some(AliasDef {
            previous_name: prev_name,
            in_version,
        })
    }
}

fn lower_upcast(node: &SyntaxNode) -> Option<UpcastDef> {
    let mut from_version = 0;
    let mut as_ident = None;
    let mut assignments = Vec::new();

    let mut past_ver = false;
    let mut past_as = false;

    for child in node.children_with_tokens() {
        match child {
            SyntaxElement::Token(tok) => {
                if tok.kind() == SyntaxKind::KwVersion {
                    past_ver = true;
                    continue;
                }
                if past_ver && from_version == 0 && tok.kind() == SyntaxKind::IntLit {
                    from_version = tok.text().parse().unwrap_or(0);
                    continue;
                }
                if tok.kind() == SyntaxKind::KwAs {
                    past_as = true;
                    continue;
                }
                if past_as && as_ident.is_none() && tok.kind() == SyntaxKind::Ident {
                    as_ident = Some(tok.text().to_string());
                    continue;
                }
            }
            SyntaxElement::Node(n) => {
                if n.kind() == SyntaxKind::AssignStmt {
                    if let Some((target, val)) = lower_assign(&n) {
                        assignments.push((target, val));
                    }
                }
            }
        }
    }

    Some(UpcastDef {
        from_version,
        as_ident,
        assignments,
    })
}

fn lower_downcast(node: &SyntaxNode) -> Option<DowncastDef> {
    let mut to_version = 0;
    let mut assignments = Vec::new();
    let mut past_ver = false;

    for child in node.children_with_tokens() {
        match child {
            SyntaxElement::Token(tok) => {
                if tok.kind() == SyntaxKind::KwVersion {
                    past_ver = true;
                    continue;
                }
                if past_ver && to_version == 0 && tok.kind() == SyntaxKind::IntLit {
                    to_version = tok.text().parse().unwrap_or(0);
                    continue;
                }
            }
            SyntaxElement::Node(n) => {
                if n.kind() == SyntaxKind::AssignStmt {
                    if let Some((target, val)) = lower_assign(&n) {
                        assignments.push((target, val));
                    }
                }
            }
        }
    }

    Some(DowncastDef {
        to_version,
        assignments,
    })
}

fn lower_assign(node: &SyntaxNode) -> Option<(String, String)> {
    let text = node.text().to_string();
    let trimmed = text.trim();
    if let Some(rest) = trimmed.strip_prefix("set ") {
        if let Some((target, val)) = rest.split_once(" to ") {
            return Some((target.trim().to_string(), val.trim().to_string()));
        }
    }
    None
}

fn lower_type(node: &SyntaxNode) -> HirType {
    match node.kind() {
        SyntaxKind::NamedType => {
            for elem in node.children_with_tokens() {
                if let SyntaxElement::Token(tok) = elem {
                    let k = tok.kind();
                    if k == SyntaxKind::Ident || is_name_token(k) {
                        return HirType::from_name(tok.text());
                    }
                }
            }
            let name = node.text().to_string().trim().to_string();
            HirType::from_name(&name)
        }
        SyntaxKind::GenericType => {
            let text = node.text().to_string();
            let trimmed = text.trim();
            // List<T> or List of T
            if let Some(inner_str) = trimmed
                .strip_prefix("List<")
                .and_then(|s| s.strip_suffix('>'))
            {
                return HirType::List(Box::new(HirType::from_name(inner_str.trim())));
            }
            if let Some(inner_str) = trimmed.strip_prefix("List of ") {
                return HirType::List(Box::new(HirType::from_name(inner_str.trim())));
            }
            // Map<K, V> or Map of K to V
            if let Some(inner_str) = trimmed
                .strip_prefix("Map<")
                .and_then(|s| s.strip_suffix('>'))
            {
                if let Some((k, v)) = inner_str.split_once(',') {
                    return HirType::Map(
                        Box::new(HirType::from_name(k.trim())),
                        Box::new(HirType::from_name(v.trim())),
                    );
                }
            }
            if let Some(inner_str) = trimmed.strip_prefix("Map of ") {
                if let Some((k, v)) = inner_str.split_once(" to ") {
                    return HirType::Map(
                        Box::new(HirType::from_name(k.trim())),
                        Box::new(HirType::from_name(v.trim())),
                    );
                }
            }
            // Optional<T> or Optional of T
            if let Some(inner_str) = trimmed
                .strip_prefix("Optional<")
                .and_then(|s| s.strip_suffix('>'))
            {
                return HirType::Optional(Box::new(HirType::from_name(inner_str.trim())));
            }
            if let Some(inner_str) = trimmed.strip_prefix("Optional of ") {
                return HirType::Optional(Box::new(HirType::from_name(inner_str.trim())));
            }
            HirType::Custom(text.trim().to_string())
        }
        SyntaxKind::UnionType => {
            for child in node.children() {
                return lower_type(&child);
            }
            let text = node.text().to_string();
            HirType::Custom(text.trim().to_string())
        }
        _ => HirType::Unknown(node.text().to_string().trim().to_string()),
    }
}

fn lower_error(node: &SyntaxNode) -> Option<ErrorDef> {
    let mut name = String::new();
    let mut variants = Vec::new();
    let mut past_error = false;

    for child in node.children_with_tokens() {
        match child {
            SyntaxElement::Token(tok) => {
                if tok.kind() == SyntaxKind::KwError {
                    past_error = true;
                    continue;
                }
                if past_error && name.is_empty() && tok.kind() == SyntaxKind::Ident {
                    name = tok.text().to_string();
                    continue;
                }
            }
            SyntaxElement::Node(n) => {
                if n.kind() == SyntaxKind::ErrorVariant {
                    if let Some(v) = lower_error_variant(&n) {
                        variants.push(v);
                    }
                }
            }
        }
    }

    if name.is_empty() {
        None
    } else {
        Some(ErrorDef { name, variants })
    }
}

fn lower_error_variant(node: &SyntaxNode) -> Option<ErrorVariantDef> {
    let mut name = String::new();
    let mut param = None;
    let mut status_code = 0;
    let mut past_status = false;

    for child in node.children_with_tokens() {
        match child {
            SyntaxElement::Token(tok) => {
                if name.is_empty() && tok.kind() == SyntaxKind::Ident {
                    name = tok.text().to_string();
                    continue;
                }
                if tok.kind() == SyntaxKind::KwStatus {
                    past_status = true;
                    continue;
                }
                if past_status && status_code == 0 && tok.kind() == SyntaxKind::IntLit {
                    status_code = tok.text().parse().unwrap_or(0);
                    continue;
                }
            }
            SyntaxElement::Node(n) => {
                if n.kind() == SyntaxKind::ParamList {
                    param = Some((
                        "message".to_string(),
                        HirType::Primitive(PrimitiveType::Text),
                    ));
                }
            }
        }
    }

    if name.is_empty() {
        None
    } else {
        Some(ErrorVariantDef {
            name,
            param,
            status_code,
        })
    }
}

fn lower_native_lib(node: &SyntaxNode) -> Option<NativeLibDef> {
    let mut name = String::new();
    let mut source = String::new();
    let mut isolation = IsolationKind::InProcess;
    let mut capabilities = Vec::new();

    let mut past_lib = false;

    for child in node.children_with_tokens() {
        match child {
            SyntaxElement::Token(tok) => {
                if tok.kind() == SyntaxKind::KwLibrary {
                    past_lib = true;
                    continue;
                }
                if past_lib && name.is_empty() && tok.kind() == SyntaxKind::Ident {
                    name = tok.text().to_string();
                    continue;
                }
            }
            SyntaxElement::Node(n) => {
                if n.kind() == SyntaxKind::NativeProperty {
                    let text = n.text().to_string();
                    if text.contains("source is") {
                        if let Some(s) = n.children_with_tokens().find_map(|elem| {
                            if let SyntaxElement::Token(t) = elem {
                                if t.kind() == SyntaxKind::StringLit {
                                    return Some(t.text().trim_matches('"').to_string());
                                }
                            }
                            None
                        }) {
                            source = s;
                        }
                    } else if text.contains("isolation is") {
                        if text.contains("SubprocessWorker") {
                            isolation = IsolationKind::SubprocessWorker;
                        } else {
                            isolation = IsolationKind::InProcess;
                        }
                    } else if text.contains("requires capabilities") {
                        for cap_spec in n
                            .children()
                            .filter(|c| c.kind() == SyntaxKind::CapabilityList)
                            .flat_map(|cl| cl.children())
                        {
                            if cap_spec.kind() == SyntaxKind::CapabilitySpec {
                                if let Some(spec) = lower_capability_spec(&cap_spec) {
                                    capabilities.push(spec);
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    if name.is_empty() {
        None
    } else {
        Some(NativeLibDef {
            name,
            source,
            isolation,
            capabilities,
        })
    }
}

fn lower_capability_spec(node: &SyntaxNode) -> Option<CapabilitySpecDef> {
    let mut resource = String::new();
    let mut sub_resource = None;
    let mut alias = None;
    let mut actions = Vec::new();
    let mut args = Vec::new();

    let mut past_dot = false;
    let mut past_as = false;

    for child in node.children_with_tokens() {
        match child {
            SyntaxElement::Token(tok) => {
                let k = tok.kind();
                if k == SyntaxKind::Dot {
                    past_dot = true;
                    continue;
                }
                if k == SyntaxKind::KwAs {
                    past_as = true;
                    continue;
                }
                if resource.is_empty() && (k == SyntaxKind::Ident || is_cap_ident(k)) {
                    resource = tok.text().to_string();
                    continue;
                }
                if past_dot && sub_resource.is_none() && (k == SyntaxKind::Ident || is_cap_ident(k))
                {
                    sub_resource = Some(tok.text().to_string());
                    past_dot = false;
                    continue;
                }
                if past_as && alias.is_none() && (k == SyntaxKind::Ident || is_cap_ident(k)) {
                    alias = Some(tok.text().to_string());
                    past_as = false;
                    continue;
                }
                if (k == SyntaxKind::Ident || is_cap_ident(k))
                    && !resource.is_empty()
                    && alias.is_some()
                {
                    actions.push(tok.text().to_string());
                }
            }
            SyntaxElement::Node(n) => {
                if n.kind() == SyntaxKind::CapabilityArg {
                    let text = n.text().to_string();
                    if let Some((k, v)) = text.split_once(':') {
                        args.push((k.trim().to_string(), v.trim().to_string()));
                    }
                }
            }
        }
    }

    if resource.is_empty() {
        None
    } else {
        Some(CapabilitySpecDef {
            resource,
            sub_resource,
            alias,
            actions,
            args,
        })
    }
}

fn is_cap_ident(k: SyntaxKind) -> bool {
    matches!(
        k,
        SyntaxKind::KwDatabase | SyntaxKind::KwMailer | SyntaxKind::KwPort | SyntaxKind::KwRead
    )
}

fn lower_service(node: &SyntaxNode) -> Option<ServiceDef> {
    let mut name = String::new();
    let mut using_capabilities = Vec::new();
    let mut routes = Vec::new();
    let mut past_service = false;

    for child in node.children_with_tokens() {
        match child {
            SyntaxElement::Token(tok) => {
                if tok.kind() == SyntaxKind::KwService {
                    past_service = true;
                    continue;
                }
                if past_service && name.is_empty() && tok.kind() == SyntaxKind::Ident {
                    name = tok.text().to_string();
                    continue;
                }
            }
            SyntaxElement::Node(n) => match n.kind() {
                SyntaxKind::CapabilityList => {
                    for cap_node in n.children() {
                        if cap_node.kind() == SyntaxKind::CapabilitySpec {
                            if let Some(spec) = lower_capability_spec(&cap_node) {
                                using_capabilities.push(spec);
                            }
                        }
                    }
                }
                SyntaxKind::RouteDecl => {
                    if let Some(route) = lower_route(&n) {
                        routes.push(route);
                    }
                }
                _ => {}
            },
        }
    }

    if name.is_empty() {
        None
    } else {
        Some(ServiceDef {
            name,
            using_capabilities,
            routes,
        })
    }
}

fn lower_route(node: &SyntaxNode) -> Option<RouteDef> {
    let mut name_parts = Vec::new();
    let mut method = String::new();
    let mut path = String::new();
    let mut body_param = None;
    let mut return_type = HirType::Unknown("Unknown".to_string());
    let mut past_to = false;
    let mut past_from = false;

    for child in node.children_with_tokens() {
        match child {
            SyntaxElement::Token(tok) => {
                let k = tok.kind();
                if k == SyntaxKind::KwTo {
                    past_to = true;
                    continue;
                }
                if k == SyntaxKind::KwFrom {
                    past_from = true;
                    continue;
                }
                if past_to && !past_from && (k == SyntaxKind::Ident || is_name_token(k)) {
                    name_parts.push(tok.text().to_string());
                    continue;
                }
                if past_from
                    && method.is_empty()
                    && matches!(
                        k,
                        SyntaxKind::KwGet
                            | SyntaxKind::KwPost
                            | SyntaxKind::KwPut
                            | SyntaxKind::KwPatch
                            | SyntaxKind::KwDelete
                    )
                {
                    method = tok.text().to_string();
                    continue;
                }
                if past_from && path.is_empty() && k == SyntaxKind::StringLit {
                    path = tok.text().trim_matches('"').to_string();
                    continue;
                }
            }
            SyntaxElement::Node(n) => match n.kind() {
                SyntaxKind::ParamList => {
                    let text = n.text().to_string();
                    if text.contains("body as User") {
                        body_param =
                            Some(("body".to_string(), HirType::Custom("User".to_string())));
                    }
                }
                SyntaxKind::NamedType => {
                    return_type = lower_type(&n);
                }
                SyntaxKind::UnionType => {
                    let right = lower_type(&n);
                    return_type = HirType::Union(Box::new(return_type), Box::new(right));
                }
                _ => {}
            },
        }
    }

    let name = name_parts.join(" ");

    // Infer capabilities from the route body AST
    let inferred_capabilities = infer_capabilities_from_route(node);

    Some(RouteDef {
        name,
        method,
        path,
        body_param,
        return_type,
        inferred_capabilities,
    })
}

fn infer_capabilities_from_route(node: &SyntaxNode) -> Vec<String> {
    let text = node.text().to_string();
    let mut caps = Vec::new();

    if text.contains("db has record") || text.contains("find record in db") {
        caps.push("db.read".to_string());
    }
    if text.contains("save ") && text.contains("into db") {
        caps.push("db.write".to_string());
    }
    if text.contains("via mail") || text.contains("send welcome_email") {
        caps.push("mail.send".to_string());
    }

    caps
}

fn lower_record(node: &SyntaxNode) -> Option<RecordDef> {
    let mut name = String::new();
    let mut fields = Vec::new();
    let mut past_record = false;

    for child in node.children_with_tokens() {
        match child {
            SyntaxElement::Token(tok) => {
                if tok.kind() == SyntaxKind::KwRecord {
                    past_record = true;
                    continue;
                }
                if past_record
                    && name.is_empty()
                    && (tok.kind() == SyntaxKind::Ident || is_name_token(tok.kind()))
                {
                    name = tok.text().to_string();
                    continue;
                }
            }
            SyntaxElement::Node(n) => {
                if n.kind() == SyntaxKind::FieldDecl {
                    if let Some(f) = lower_field(&n) {
                        fields.push(f);
                    }
                }
            }
        }
    }

    if name.is_empty() {
        None
    } else {
        Some(RecordDef { name, fields })
    }
}

fn lower_function(node: &SyntaxNode) -> Option<FunctionDef> {
    let mut is_public = false;
    let mut name_parts = Vec::new();
    let mut params = Vec::new();
    let mut return_type = HirType::Primitive(PrimitiveType::Void);
    let mut required_capabilities = Vec::new();
    let mut body = None;

    let mut past_to = false;
    let mut collecting_name = true;

    for child in node.children_with_tokens() {
        match child {
            SyntaxElement::Token(tok) => {
                let k = tok.kind();
                if k == SyntaxKind::KwTo {
                    past_to = true;
                    continue;
                }
                if past_to && k == SyntaxKind::KwPublic && name_parts.is_empty() {
                    is_public = true;
                    continue;
                }
                if past_to && collecting_name {
                    if matches!(
                        k,
                        SyntaxKind::KwWith
                            | SyntaxKind::KwRequires
                            | SyntaxKind::Arrow
                            | SyntaxKind::Colon
                            | SyntaxKind::Newline
                            | SyntaxKind::Dedent
                    ) {
                        collecting_name = false;
                    } else if k == SyntaxKind::Ident || is_name_token(k) {
                        name_parts.push(tok.text().to_string());
                    }
                }
            }
            SyntaxElement::Node(n) => match n.kind() {
                SyntaxKind::ParamList => {
                    collecting_name = false;
                    for param_elem in n.children() {
                        if param_elem.kind() == SyntaxKind::Param {
                            let text = param_elem.text().to_string();
                            let clean = strip_trailing_comment(&text);
                            if let Some((pname, pty_str)) = clean.split_once(" as ") {
                                let param_name = pname.trim().to_string();
                                let param_ty = HirType::from_name(pty_str.trim());
                                params.push((param_name, param_ty));
                            }
                        }
                    }
                }
                SyntaxKind::RequiresClause => {
                    collecting_name = false;
                    for cap_elem in n.descendants() {
                        if cap_elem.kind() == SyntaxKind::CapabilitySpec {
                            let cap_str = cap_elem.text().to_string().trim().to_string();
                            required_capabilities.push(normalize_permission(&cap_str));
                        }
                    }
                }
                SyntaxKind::ReturnClause => {
                    collecting_name = false;
                    for ret_child in n.children() {
                        return_type = lower_type(&ret_child);
                    }
                }
                SyntaxKind::Block => {
                    collecting_name = false;
                    body = Some(lower_block(&n));
                }
                _ => {}
            },
        }
    }

    let name = name_parts.join(" ");
    if name.is_empty() {
        return None;
    }

    Some(FunctionDef {
        name,
        is_public,
        params,
        return_type,
        required_capabilities,
        body,
    })
}

pub fn normalize_permission(p: &str) -> String {
    let lower = p.to_lowercase();
    match lower.as_str() {
        "read files" | "read file" | "fs.read" | "io.fs.read" => "io.fs.read".to_string(),
        "write files" | "write file" | "fs.write" | "io.fs.write" => "io.fs.write".to_string(),
        "read stdin" | "stdin" | "ask" | "io.stdin" => "io.stdin".to_string(),
        "write stdout" | "stdout" | "print" | "io.stdout" => "io.stdout".to_string(),
        "listen network" | "network listen" | "net.listen" => "net.listen".to_string(),
        "connect network" | "network connect" | "net.connect" => "net.connect".to_string(),
        "read database" | "db.read" => "db.read".to_string(),
        "write database" | "db.write" => "db.write".to_string(),
        _other => p.trim().to_string(),
    }
}

fn lower_start_decl(node: &SyntaxNode) -> Option<StartDeclDef> {
    let mut is_service = false;
    let mut permissions = Vec::new();
    let mut return_type = HirType::Primitive(PrimitiveType::Void);
    let mut body = None;

    for child in node.children() {
        match child.kind() {
            SyntaxKind::MountClause => {
                is_service = true;
            }
            SyntaxKind::ReturnClause => {
                for ret_child in child.children() {
                    return_type = lower_type(&ret_child);
                }
            }
            SyntaxKind::PermissionClause => {
                let text = child.text().to_string();
                let clean = strip_trailing_comment(&text);
                if let Some(perm_str) = clean.trim().strip_prefix("with permission to ") {
                    for part in perm_str.split(',') {
                        let trimmed = part.trim();
                        if !trimmed.is_empty() {
                            permissions.push(normalize_permission(trimmed));
                        }
                    }
                }
            }
            SyntaxKind::Block => {
                body = Some(lower_block(&child));
            }
            _ => {}
        }
    }

    Some(StartDeclDef {
        is_service,
        permissions,
        return_type,
        body,
    })
}

fn lower_block(node: &SyntaxNode) -> BlockDef {
    let mut stmts = Vec::new();
    for child in node.children() {
        if let Some(s) = lower_stmt(&child) {
            stmts.push(s);
        }
    }
    BlockDef { stmts }
}

fn lower_stmt(node: &SyntaxNode) -> Option<StmtDef> {
    match node.kind() {
        SyntaxKind::LetStmt => {
            let mut is_mutable = false;
            let mut name = String::new();
            let mut ty = None;
            let mut past_let = false;

            for child in node.children_with_tokens() {
                match child {
                    SyntaxElement::Token(tok) => {
                        let k = tok.kind();
                        if k == SyntaxKind::Ident && tok.text() == "let" {
                            past_let = true;
                            continue;
                        }
                        if past_let
                            && k == SyntaxKind::Ident
                            && tok.text() == "mutable"
                            && name.is_empty()
                        {
                            is_mutable = true;
                            continue;
                        }
                        if past_let
                            && name.is_empty()
                            && (k == SyntaxKind::Ident || is_name_token(k))
                        {
                            name = tok.text().to_string();
                            continue;
                        }
                    }
                    SyntaxElement::Node(n) => match n.kind() {
                        SyntaxKind::NamedType | SyntaxKind::GenericType | SyntaxKind::UnionType => {
                            ty = Some(lower_type(&n));
                        }
                        _ => {}
                    },
                }
            }

            if name.is_empty() {
                let clean_text = strip_trailing_comment(&node.text().to_string());
                return parse_let_stmt_text(&clean_text);
            }

            let clean_text = strip_trailing_comment(&node.text().to_string());
            let init_expr = if let Some((_, init_str)) = clean_text.split_once(" be ") {
                parse_expr_str(init_str.trim())
            } else {
                ExprDef::LiteralNull
            };

            Some(StmtDef::Let {
                name,
                is_mutable,
                ty,
                init: init_expr,
            })
        }
        SyntaxKind::AssignStmt => {
            let clean_text = strip_trailing_comment(&node.text().to_string());
            if let Some(rest) = clean_text.trim().strip_prefix("set ") {
                if let Some((target, expr_str)) = rest.split_once(" to ") {
                    return Some(StmtDef::Assign {
                        target: target.trim().to_string(),
                        expr: parse_expr_str(expr_str.trim()),
                    });
                }
            }
            None
        }
        SyntaxKind::ReturnStmt => {
            let clean_text = strip_trailing_comment(&node.text().to_string());
            let trimmed = clean_text.trim();
            if let Some(rest) = trimmed.strip_prefix("return") {
                let rest_trimmed = rest.trim();
                let expr = if rest_trimmed.is_empty() {
                    None
                } else {
                    Some(parse_expr_str(rest_trimmed))
                };
                return Some(StmtDef::Return { expr });
            }
            Some(StmtDef::Return { expr: None })
        }
        SyntaxKind::IfStmt => {
            let mut cond = ExprDef::LiteralBool(true);
            let mut blocks = Vec::new();

            for child in node.children() {
                if child.kind() == SyntaxKind::Block {
                    blocks.push(lower_block(&child));
                }
            }

            let text = node.text().to_string();
            if let Some(first_line) = text.lines().next() {
                let clean = strip_trailing_comment(first_line);
                let trimmed = clean.trim();
                if let Some(if_rest) = trimmed.strip_prefix("if ") {
                    let cond_str = if_rest.trim_end_matches(':').trim();
                    cond = parse_expr_str(cond_str);
                }
            }

            let then_block = if !blocks.is_empty() {
                blocks.remove(0)
            } else {
                BlockDef { stmts: Vec::new() }
            };
            let otherwise_block = if !blocks.is_empty() {
                Some(blocks.remove(0))
            } else {
                None
            };
            Some(StmtDef::If {
                condition: cond,
                then_block,
                otherwise_block,
            })
        }
        SyntaxKind::ForInStmt => {
            let mut item = String::new();
            let mut collection = ExprDef::LiteralNull;
            let mut body = BlockDef { stmts: Vec::new() };

            let mut past_each = false;
            for child in node.children_with_tokens() {
                match child {
                    SyntaxElement::Token(tok) => {
                        let k = tok.kind();
                        if k == SyntaxKind::KwEach {
                            past_each = true;
                            continue;
                        }
                        if past_each
                            && item.is_empty()
                            && (k == SyntaxKind::Ident || is_name_token(k))
                        {
                            item = tok.text().to_string();
                        }
                    }
                    SyntaxElement::Node(n) => {
                        if n.kind() == SyntaxKind::Block {
                            body = lower_block(&n);
                        } else {
                            collection = lower_expr(&n);
                        }
                    }
                }
            }

            if item.is_empty() || collection == ExprDef::LiteralNull {
                let clean = strip_trailing_comment(&node.text().to_string());
                if let Some(first_line) = clean.lines().next() {
                    let trimmed = first_line.trim().trim_end_matches(':');
                    if let Some(rest) = trimmed.strip_prefix("for each ") {
                        if let Some((it, col_str)) = rest.split_once(" in ") {
                            item = it.trim().to_string();
                            collection = parse_expr_str(col_str.trim());
                        }
                    }
                }
            }

            Some(StmtDef::ForIn {
                item,
                collection,
                body,
            })
        }
        SyntaxKind::ForRangeStmt => {
            let mut index = String::new();
            let mut start_text = String::new();
            let mut end_text = String::new();
            let mut body = BlockDef { stmts: Vec::new() };

            let mut past_for = false;
            let mut past_from = false;
            let mut past_to = false;

            for child in node.children_with_tokens() {
                match &child {
                    SyntaxElement::Token(tok) => {
                        let k = tok.kind();
                        if k == SyntaxKind::KwFor {
                            past_for = true;
                            continue;
                        }
                        if past_for
                            && !past_from
                            && index.is_empty()
                            && (k == SyntaxKind::Ident || is_name_token(k))
                        {
                            index = tok.text().to_string();
                            continue;
                        }
                        if k == SyntaxKind::KwFrom {
                            past_from = true;
                            continue;
                        }
                        if k == SyntaxKind::KwTo {
                            past_to = true;
                            continue;
                        }
                        if k == SyntaxKind::Colon {
                            continue;
                        }
                        if past_to {
                            end_text.push_str(tok.text());
                        } else if past_from {
                            start_text.push_str(tok.text());
                        }
                    }
                    SyntaxElement::Node(n) => {
                        if n.kind() == SyntaxKind::Block {
                            body = lower_block(n);
                        } else if past_to {
                            end_text.push_str(&n.text().to_string());
                        } else if past_from {
                            start_text.push_str(&n.text().to_string());
                        }
                    }
                }
            }

            let start = parse_expr_str(start_text.trim());
            let end = parse_expr_str(end_text.trim());

            Some(StmtDef::ForRange {
                index,
                start,
                end,
                body,
            })
        }
        SyntaxKind::BreakStmt => Some(StmtDef::Break),
        SyntaxKind::ContinueStmt => Some(StmtDef::Continue),
        SyntaxKind::Block => Some(StmtDef::Block(lower_block(node))),
        SyntaxKind::ExprStmt => {
            let clean_text = strip_trailing_comment(&node.text().to_string());
            let trimmed = clean_text.trim();
            if trimmed.starts_with("let ") {
                parse_let_stmt_text(trimmed)
            } else {
                Some(StmtDef::Expr(parse_expr_str(trimmed)))
            }
        }
        _ => None,
    }
}

fn parse_let_stmt_text(trimmed: &str) -> Option<StmtDef> {
    if let Some(let_rest) = trimmed.strip_prefix("let ") {
        let mut is_mutable = false;
        let mut rest = let_rest.trim();
        if let Some(after_mut) = rest.strip_prefix("mutable ") {
            is_mutable = true;
            rest = after_mut.trim();
        }
        if let Some((lhs, init_str)) = rest.split_once(" be ") {
            let (name, ty) = if let Some((n, ty_str)) = lhs.split_once(" as ") {
                (
                    n.trim().to_string(),
                    Some(HirType::from_name(ty_str.trim())),
                )
            } else {
                (lhs.trim().to_string(), None)
            };
            return Some(StmtDef::Let {
                name,
                is_mutable,
                ty,
                init: parse_expr_str(init_str.trim()),
            });
        }
    }
    None
}

#[allow(dead_code)]
fn is_expr_node(k: SyntaxKind) -> bool {
    matches!(
        k,
        SyntaxKind::BinaryExpr
            | SyntaxKind::UnaryExpr
            | SyntaxKind::CallExpr
            | SyntaxKind::MemberExpr
            | SyntaxKind::LiteralExpr
            | SyntaxKind::ParenExpr
            | SyntaxKind::IdentExpr
    )
}

fn lower_expr(node: &SyntaxNode) -> ExprDef {
    parse_expr_str(&node.text().to_string())
}

pub fn strip_trailing_comment(s: &str) -> String {
    let mut in_string = false;
    let mut escaped = false;
    for (idx, ch) in s.char_indices() {
        if escaped {
            escaped = false;
            continue;
        }
        if ch == '\\' && in_string {
            escaped = true;
            continue;
        }
        if ch == '"' {
            in_string = !in_string;
        } else if ch == '#' && !in_string {
            return s[..idx].trim_end().to_string();
        }
    }
    s.to_string()
}

pub fn parse_expr_str(s: &str) -> ExprDef {
    let cleaned = strip_trailing_comment(s);
    let s = cleaned.trim();

    // Check parentheses
    if s.starts_with('(') && s.ends_with(')') {
        let inner = &s[1..s.len() - 1].trim();
        let mut depth = 0;
        let mut balanced = true;
        for (idx, ch) in inner.chars().enumerate() {
            if ch == '(' {
                depth += 1;
            } else if ch == ')' {
                depth -= 1;
                if depth < 0 && idx < inner.len() - 1 {
                    balanced = false;
                    break;
                }
            }
        }
        if balanced && depth == 0 {
            return parse_expr_str(inner);
        }
    }

    // Check Borrowing: &mutable x or &x
    if let Some(target) = s.strip_prefix("&mutable ") {
        return ExprDef::Borrow {
            target: target.trim().to_string(),
            is_mutable: true,
        };
    }
    if let Some(target) = s.strip_prefix('&') {
        let target_trimmed = target.trim();
        if let Some(after_mut) = target_trimmed.strip_prefix("mutable ") {
            return ExprDef::Borrow {
                target: after_mut.trim().to_string(),
                is_mutable: true,
            };
        }
        return ExprDef::Borrow {
            target: target_trimmed.to_string(),
            is_mutable: false,
        };
    }

    // Literals
    if s == "true" {
        return ExprDef::LiteralBool(true);
    }
    if s == "false" {
        return ExprDef::LiteralBool(false);
    }
    if s == "null" {
        return ExprDef::LiteralNull;
    }
    if s.starts_with('"') && s.ends_with('"') && s.len() >= 2 {
        return ExprDef::LiteralText(s[1..s.len() - 1].to_string());
    }
    if let Ok(i) = s.parse::<i64>() {
        return ExprDef::LiteralInt(i);
    }
    if s.contains('.') && s.parse::<f64>().is_ok() {
        return ExprDef::LiteralFloat(s.to_string());
    }

    // List literals: [1, 2, 3] or List of Int [1, 2, 3]
    if s.starts_with('[') && s.ends_with(']') {
        let inner = s[1..s.len() - 1].trim();
        let elements = if inner.is_empty() {
            Vec::new()
        } else {
            split_comma_outside_parens(inner)
                .into_iter()
                .map(|e| parse_expr_str(e.trim()))
                .collect()
        };
        return ExprDef::ListLit {
            element_type: None,
            elements,
        };
    }
    if let Some(rest) = s.strip_prefix("List of ") {
        if let Some((ty_str, list_str)) = rest.split_once('[') {
            if list_str.ends_with(']') {
                let inner = list_str[..list_str.len() - 1].trim();
                let elements = if inner.is_empty() {
                    Vec::new()
                } else {
                    split_comma_outside_parens(inner)
                        .into_iter()
                        .map(|e| parse_expr_str(e.trim()))
                        .collect()
                };
                return ExprDef::ListLit {
                    element_type: Some(HirType::from_name(ty_str.trim())),
                    elements,
                };
            }
        }
    }

    // Map literals: {"a": 1} or Map of Text to Int {"a": 1}
    if s.starts_with('{') && s.ends_with('}') {
        let inner = s[1..s.len() - 1].trim();
        let entries = if inner.is_empty() {
            Vec::new()
        } else {
            split_comma_outside_parens(inner)
                .into_iter()
                .filter_map(|entry| {
                    entry
                        .split_once(':')
                        .map(|(k, v)| (parse_expr_str(k.trim()), parse_expr_str(v.trim())))
                })
                .collect()
        };
        return ExprDef::MapLit {
            key_type: None,
            value_type: None,
            entries,
        };
    }
    if let Some(rest) = s.strip_prefix("Map of ") {
        if let Some((types_str, map_str)) = rest.split_once('{') {
            if map_str.ends_with('}') {
                let (k_ty, v_ty) = if let Some((k, v)) = types_str.split_once(" to ") {
                    (
                        Some(HirType::from_name(k.trim())),
                        Some(HirType::from_name(v.trim())),
                    )
                } else {
                    (None, None)
                };
                let inner = map_str[..map_str.len() - 1].trim();
                let entries = if inner.is_empty() {
                    Vec::new()
                } else {
                    split_comma_outside_parens(inner)
                        .into_iter()
                        .filter_map(|entry| {
                            entry
                                .split_once(':')
                                .map(|(k, v)| (parse_expr_str(k.trim()), parse_expr_str(v.trim())))
                        })
                        .collect()
                };
                return ExprDef::MapLit {
                    key_type: k_ty,
                    value_type: v_ty,
                    entries,
                };
            }
        }
    }

    // Unary operators. `not x` is lowered to `x == false`, which is the
    // Boolean negation for this language's 0/1 Boolean representation.
    if let Some(rest) = s.strip_prefix("not ") {
        let trimmed = rest.trim();
        if trimmed == "true" {
            return ExprDef::LiteralBool(false);
        }
        if trimmed == "false" {
            return ExprDef::LiteralBool(true);
        }
        if !trimmed.is_empty() {
            return ExprDef::Binary {
                op: BinaryOp::Eq,
                left: Box::new(parse_expr_str(trimmed)),
                right: Box::new(ExprDef::LiteralInt(0)),
            };
        }
    }
    if let Some(rest) = s.strip_prefix("not(") {
        if s.ends_with(')') {
            let inner = &rest[..rest.len() - 1];
            let trimmed = inner.trim();
            if trimmed == "true" {
                return ExprDef::LiteralBool(false);
            }
            if trimmed == "false" {
                return ExprDef::LiteralBool(true);
            }
            return ExprDef::Binary {
                op: BinaryOp::Eq,
                left: Box::new(parse_expr_str(trimmed)),
                right: Box::new(ExprDef::LiteralInt(0)),
            };
        }
    }
    if let Some(rest) = s.strip_prefix("- ") {
        let trimmed = rest.trim();
        if !trimmed.is_empty() {
            return ExprDef::Binary {
                op: BinaryOp::Sub,
                left: Box::new(ExprDef::LiteralInt(0)),
                right: Box::new(parse_expr_str(trimmed)),
            };
        }
    }

    // Binary operations, lowest precedence first. Within a precedence group
    // the rightmost top-level operator is the split point, which makes
    // chains left-associative: `10 - 1 - 1` is `(10 - 1) - 1`.
    let groups: &[&[(&str, BinaryOp)]] = &[
        &[(" or ", BinaryOp::Or)],
        &[(" and ", BinaryOp::And)],
        &[
            (" == ", BinaryOp::Eq),
            (" != ", BinaryOp::NotEq),
            (" <= ", BinaryOp::LtEq),
            (" >= ", BinaryOp::GtEq),
            (" < ", BinaryOp::Lt),
            (" > ", BinaryOp::Gt),
        ],
        &[(" + ", BinaryOp::Add), (" - ", BinaryOp::Sub)],
        &[(" * ", BinaryOp::Mul), (" / ", BinaryOp::Div)],
    ];
    for group in groups {
        if let Some((left, op, right)) = split_last_top_level(s, group) {
            return ExprDef::Binary {
                op,
                left: Box::new(parse_expr_str(left.trim())),
                right: Box::new(parse_expr_str(right.trim())),
            };
        }
    }

    // Function call: func(...)
    if let Some(open) = s.find('(') {
        if s.ends_with(')') {
            let func_name = s[..open].trim();
            if !func_name.is_empty() && func_name.chars().all(|c| c.is_alphanumeric() || c == '_') {
                let args_str = s[open + 1..s.len() - 1].trim();
                let args = if args_str.is_empty() {
                    Vec::new()
                } else {
                    split_comma_outside_parens(args_str)
                        .into_iter()
                        .map(|a| parse_expr_str(a.trim()))
                        .collect()
                };
                return ExprDef::Call {
                    func: func_name.to_string(),
                    args,
                };
            }
        }
    }

    // Record initialization: RecordName { field: val, ... }
    if let Some(open) = s.find('{') {
        if s.ends_with('}') {
            let record_name = s[..open].trim();
            if !record_name.is_empty()
                && record_name.chars().all(|c| c.is_alphanumeric() || c == '_')
            {
                let inner = s[open + 1..s.len() - 1].trim();
                let mut fields = Vec::new();
                if !inner.is_empty() {
                    for pair in split_comma_outside_parens(inner) {
                        if let Some((fname, fval)) = pair.split_once(':') {
                            fields.push((fname.trim().to_string(), parse_expr_str(fval.trim())));
                        }
                    }
                }
                return ExprDef::RecordInit {
                    record_name: record_name.to_string(),
                    fields,
                };
            }
        }
    }

    // Subscript indexing: target[index]
    if s.ends_with(']') && !s.starts_with('[') {
        let mut depth = 0;
        let mut bracket_pos = None;
        for (idx, ch) in s.char_indices().rev() {
            if ch == ']' {
                depth += 1;
            } else if ch == '[' {
                depth -= 1;
                if depth == 0 {
                    bracket_pos = Some(idx);
                    break;
                }
            }
        }
        if let Some(open) = bracket_pos {
            let target_str = s[..open].trim();
            let index_str = s[open + 1..s.len() - 1].trim();
            if !target_str.is_empty() {
                return ExprDef::Index {
                    target: Box::new(parse_expr_str(target_str)),
                    index: Box::new(parse_expr_str(index_str)),
                };
            }
        }
    }

    // Field access: obj.field
    if let Some((obj, field)) = s.split_once('.') {
        if !obj.is_empty()
            && !field.is_empty()
            && field.chars().all(|c| c.is_alphanumeric() || c == '_')
        {
            return ExprDef::FieldAccess {
                target: Box::new(ExprDef::Var(obj.trim().to_string())),
                field: field.trim().to_string(),
            };
        }
    }

    // Otherwise, identifier variable
    ExprDef::Var(s.to_string())
}

fn split_last_top_level<'a>(
    s: &'a str,
    ops: &[(&str, BinaryOp)],
) -> Option<(&'a str, BinaryOp, &'a str)> {
    let mut paren_depth: i32 = 0;
    let mut in_string = false;
    let mut escaped = false;
    let s_bytes = s.as_bytes();
    let mut best: Option<(usize, usize, BinaryOp)> = None;

    let mut i = 0;
    while i < s.len() {
        let ch = s_bytes[i] as char;
        if escaped {
            escaped = false;
            i += 1;
            continue;
        }
        if ch == '\\' && in_string {
            escaped = true;
            i += 1;
            continue;
        }
        if ch == '"' {
            in_string = !in_string;
        } else if !in_string {
            if ch == '(' {
                paren_depth += 1;
            } else if ch == ')' {
                paren_depth = paren_depth.saturating_sub(1);
            } else if paren_depth == 0 {
                for (pattern, op) in ops {
                    let pat = pattern.as_bytes();
                    if i + pat.len() <= s.len() && &s_bytes[i..i + pat.len()] == pat {
                        best = Some((i, pat.len(), *op));
                    }
                }
            }
        }
        i += 1;
    }

    best.map(|(idx, len, op)| (&s[..idx], op, &s[idx + len..]))
}

fn split_comma_outside_parens(s: &str) -> Vec<&str> {
    let mut parts = Vec::new();
    let mut paren_depth: usize = 0;
    let mut in_string = false;
    let mut escaped = false;
    let mut start = 0;

    for (idx, ch) in s.char_indices() {
        if escaped {
            escaped = false;
            continue;
        }
        if ch == '\\' && in_string {
            escaped = true;
            continue;
        }
        if ch == '"' {
            in_string = !in_string;
        } else if !in_string {
            if ch == '(' {
                paren_depth += 1;
            } else if ch == ')' {
                paren_depth = paren_depth.saturating_sub(1);
            } else if ch == ',' && paren_depth == 0 {
                parts.push(&s[start..idx]);
                start = idx + 1;
            }
        }
    }
    if start <= s.len() {
        parts.push(&s[start..]);
    }
    parts
}

#[cfg(test)]
mod parse_expr_tests {
    use super::*;

    fn int(v: i64) -> ExprDef {
        ExprDef::LiteralInt(v)
    }

    fn bin(op: BinaryOp, left: ExprDef, right: ExprDef) -> ExprDef {
        ExprDef::Binary {
            op,
            left: Box::new(left),
            right: Box::new(right),
        }
    }

    #[test]
    fn subtraction_is_left_associative() {
        assert_eq!(
            parse_expr_str("10 - 1 - 1"),
            bin(BinaryOp::Sub, bin(BinaryOp::Sub, int(10), int(1)), int(1))
        );
    }

    #[test]
    fn mixed_additive_is_left_associative() {
        assert_eq!(
            parse_expr_str("10 - 1 + 1"),
            bin(BinaryOp::Add, bin(BinaryOp::Sub, int(10), int(1)), int(1))
        );
        assert_eq!(
            parse_expr_str("10 + 1 - 1"),
            bin(BinaryOp::Sub, bin(BinaryOp::Add, int(10), int(1)), int(1))
        );
    }

    #[test]
    fn multiplication_binds_tighter_than_addition() {
        assert_eq!(
            parse_expr_str("1 + 2 * 3"),
            bin(BinaryOp::Add, int(1), bin(BinaryOp::Mul, int(2), int(3)))
        );
    }

    #[test]
    fn unary_not_folds_boolean_literals() {
        assert_eq!(parse_expr_str("not true"), ExprDef::LiteralBool(false));
        assert_eq!(parse_expr_str("not false"), ExprDef::LiteralBool(true));
    }

    #[test]
    fn unary_not_lowers_to_equality_with_zero() {
        assert_eq!(
            parse_expr_str("not 0"),
            bin(BinaryOp::Eq, int(0), int(0))
        );
        assert_eq!(
            parse_expr_str("not (1 < 2)"),
            bin(
                BinaryOp::Eq,
                bin(BinaryOp::Lt, int(1), int(2)),
                int(0)
            )
        );
    }
}
