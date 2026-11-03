pub mod error;
pub mod parser;

pub use error::ParseError;
pub use parser::Parser;
use sajimora_syntax::{tokenize, SyntaxNode};

pub fn parse(source: &str) -> (SyntaxNode, Vec<ParseError>) {
    let tokens = tokenize(source);
    let parser = Parser::new(&tokens);
    let (green_node, errors) = parser.parse();
    let syntax_node = SyntaxNode::new_root(green_node);
    (syntax_node, errors)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_parse_choices() {
        let code = "define choices for Role:\n    Admin, Member, Guest\n";
        let (tree, errors) = parse(code);
        assert!(errors.is_empty(), "Parse errors: {:?}", errors);
        assert!(tree.to_string().contains("Role"));
    }

    #[test]
    fn test_parse_user_service() {
        let path = std::path::Path::new(env!("CARGO_MANIFEST_DIR"))
            .parent()
            .unwrap()
            .parent()
            .unwrap()
            .join("examples")
            .join("user_service.sjm");
        let content = std::fs::read_to_string(&path).expect("Failed to read user_service.sjm");
        let (tree, errors) = parse(&content);
        if !errors.is_empty() {
            for err in &errors {
                eprintln!("Error: {:?}", err);
                if let ParseError::UnexpectedToken { span, .. } = err {
                    let start = span.offset().saturating_sub(20);
                    let end = (span.offset() + span.len() + 20).min(content.len());
                    eprintln!("Context around span: {:?}", &content[start..end]);
                }
            }
        }
        assert!(
            errors.is_empty(),
            "Expected zero parse errors, got: {:?}",
            errors
        );
        assert_eq!(
            tree.to_string(),
            content,
            "Lossless CST must exactly match original source text!"
        );
    }

    #[test]
    fn test_parse_standalone_demo_file() {
        let path = std::path::Path::new(env!("CARGO_MANIFEST_DIR"))
            .parent()
            .unwrap()
            .parent()
            .unwrap()
            .join("examples")
            .join("standalone_demo.sjm");
        let content = std::fs::read_to_string(&path).expect("Failed to read standalone_demo.sjm");
        let (tree, errors) = parse(&content);
        assert!(
            errors.is_empty(),
            "Parse errors in standalone_demo.sjm: {:?}",
            errors
        );
        assert_eq!(tree.to_string(), content);
    }

    #[test]
    fn test_parse_standalone_entry_point_bare() {
        let code = "to start application:\n    read secret \"API_KEY\" into key\n";
        let (tree, errors) = parse(code);
        assert!(errors.is_empty(), "Parse errors: {:?}", errors);
        assert_eq!(tree.to_string(), code);
        assert!(tree.to_string().contains("start application"));
    }

    #[test]
    fn test_parse_standalone_entry_point_with_permission() {
        let code = "to start application with permission to read files:\n    read secret \"PATH\" into p\n";
        let (tree, errors) = parse(code);
        assert!(errors.is_empty(), "Parse errors: {:?}", errors);
        assert_eq!(tree.to_string(), code);
    }

    #[test]
    fn test_parse_service_entry_point_with_mount() {
        let code = "to start application -> returns Void with mount UserService:\n    start server on port 8080 with:\n        mount UserService()\n";
        let (tree, errors) = parse(code);
        assert!(errors.is_empty(), "Parse errors: {:?}", errors);
        assert_eq!(tree.to_string(), code);
    }

    #[test]
    fn test_parse_top_level_functions() {
        let code = "to calculate tax with amount as Int, rate as Int -> returns Int:\n    return amount\n\nto greet:\n    return\n\nto public write_log with msg as Text requires io.fs.write:\n    return\n\nto load config requires io.fs.read -> returns Text:\n    return \"config\"\n";
        let (tree, errors) = parse(code);
        assert!(errors.is_empty(), "Parse errors: {:?}", errors);
        assert_eq!(tree.to_string(), code);
    }

    #[test]
    fn test_parse_invalid_entry_point_diagnostics() {
        // 1. Duplicate mount clause
        let code1 =
            "to start application with mount UserService with mount OrderService:\n    return\n";
        let (_tree1, errors1) = parse(code1);
        assert!(
            errors1.iter().any(|e| match e {
                ParseError::General { message, .. } => message.contains("Duplicate mount clause"),
                _ => false,
            }),
            "Expected duplicate mount diagnostic, got: {:?}",
            errors1
        );

        // 2. Duplicate return clause
        let code2 = "to start application -> returns Void -> returns Void:\n    return\n";
        let (_tree2, errors2) = parse(code2);
        assert!(
            errors2.iter().any(|e| match e {
                ParseError::General { message, .. } =>
                    message.contains("Duplicate return type specification"),
                _ => false,
            }),
            "Expected duplicate return diagnostic, got: {:?}",
            errors2
        );

        // 3. Service mount with non-Void return type
        let code3 = "to start application -> returns Int with mount UserService:\n    return\n";
        let (_tree3, errors3) = parse(code3);
        assert!(
            errors3.iter().any(|e| match e {
                ParseError::General { message, .. } =>
                    message.contains("Invalid service entry point return type"),
                _ => false,
            }),
            "Expected non-Void return diagnostic for mount, got: {:?}",
            errors3
        );

        // 4. Start application with parameters
        let code4 = "to start application with count as Int:\n    return\n";
        let (_tree4, errors4) = parse(code4);
        assert!(
            errors4.iter().any(|e| match e {
                ParseError::General { message, .. } => message.contains("cannot take parameters"),
                _ => false,
            }),
            "Expected cannot take parameters diagnostic, got: {:?}",
            errors4
        );
    }

    #[test]
    fn test_parse_define_record() {
        let code = "define record Point:\n    x as Int\n    y as Int\n";
        let (tree, errors) = parse(code);
        assert!(
            errors.is_empty(),
            "Parse errors on define record: {:?}",
            errors
        );
        assert!(tree.to_string().contains("Point"));
        assert_eq!(tree.to_string(), code, "Lossless CST must match source!");

        let record_node = tree
            .children()
            .find(|c| c.kind() == sajimora_syntax::SyntaxKind::RecordDecl);
        assert!(
            record_node.is_some(),
            "Expected RecordDecl CST node in tree"
        );
    }

    #[test]
    fn test_m3_parse_collections_and_loops() {
        let code = r#"to process data:
    let nums be [1, 2, 3]
    let typed_list be List of Int [10, 20]
    let map be {"alpha": 1, "beta": 2}
    let first be nums[0]
    for each n in nums:
        if n == 2:
            break
        otherwise:
            continue
    for i from 0 to 10:
        set first to nums[i]
    return
"#;
        let (tree, errors) = parse(code);
        assert!(
            errors.is_empty(),
            "Expected clean parse for collections and loops, got: {:?}",
            errors
        );
        assert_eq!(
            tree.to_string(),
            code,
            "Lossless round-trip CST must match source!"
        );

        let kinds: Vec<_> = tree.descendants().map(|d| d.kind()).collect();
        assert!(
            kinds.contains(&sajimora_syntax::SyntaxKind::ForInStmt),
            "Expected ForInStmt in CST"
        );
        assert!(
            kinds.contains(&sajimora_syntax::SyntaxKind::ForRangeStmt),
            "Expected ForRangeStmt in CST"
        );
        assert!(
            kinds.contains(&sajimora_syntax::SyntaxKind::BreakStmt),
            "Expected BreakStmt in CST"
        );
        assert!(
            kinds.contains(&sajimora_syntax::SyntaxKind::ContinueStmt),
            "Expected ContinueStmt in CST"
        );
        assert!(
            kinds.contains(&sajimora_syntax::SyntaxKind::ListLitExpr),
            "Expected ListLitExpr in CST"
        );
        assert!(
            kinds.contains(&sajimora_syntax::SyntaxKind::MapLitExpr),
            "Expected MapLitExpr in CST"
        );
        assert!(
            kinds.contains(&sajimora_syntax::SyntaxKind::IndexExpr),
            "Expected IndexExpr in CST"
        );
    }
}
