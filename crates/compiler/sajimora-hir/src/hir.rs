use serde::{Deserialize, Serialize};
use std::collections::HashMap;

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub enum PrimitiveType {
    Text,
    Int,
    Float,
    Boolean,
    UUID,
    Timestamp,
    Email,
    Void,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub enum HirType {
    Primitive(PrimitiveType),
    Custom(String),
    Optional(Box<HirType>),
    List(Box<HirType>),
    Map(Box<HirType>, Box<HirType>),
    Union(Box<HirType>, Box<HirType>),
    Reference(Box<HirType>, bool), // (inner_type, is_mutable)
    Unknown(String),
}

impl HirType {
    pub fn from_name(name: &str) -> Self {
        let trimmed = name.trim();
        // List<T> or List of T
        if let Some(inner) = trimmed
            .strip_prefix("List<")
            .and_then(|s| s.strip_suffix('>'))
        {
            return HirType::List(Box::new(HirType::from_name(inner.trim())));
        }
        if let Some(inner) = trimmed.strip_prefix("List of ") {
            return HirType::List(Box::new(HirType::from_name(inner.trim())));
        }
        // Map<K, V> or Map of K to V
        if let Some(inner) = trimmed
            .strip_prefix("Map<")
            .and_then(|s| s.strip_suffix('>'))
        {
            if let Some((k, v)) = inner.split_once(',') {
                return HirType::Map(
                    Box::new(HirType::from_name(k.trim())),
                    Box::new(HirType::from_name(v.trim())),
                );
            }
        }
        if let Some(inner) = trimmed.strip_prefix("Map of ") {
            if let Some((k, v)) = inner.split_once(" to ") {
                return HirType::Map(
                    Box::new(HirType::from_name(k.trim())),
                    Box::new(HirType::from_name(v.trim())),
                );
            }
        }
        // Optional<T> or Optional of T
        if let Some(inner) = trimmed
            .strip_prefix("Optional<")
            .and_then(|s| s.strip_suffix('>'))
        {
            return HirType::Optional(Box::new(HirType::from_name(inner.trim())));
        }
        if let Some(inner) = trimmed.strip_prefix("Optional of ") {
            return HirType::Optional(Box::new(HirType::from_name(inner.trim())));
        }

        match trimmed {
            "Text" => HirType::Primitive(PrimitiveType::Text),
            "Int" => HirType::Primitive(PrimitiveType::Int),
            "Float" => HirType::Primitive(PrimitiveType::Float),
            "Boolean" => HirType::Primitive(PrimitiveType::Boolean),
            "UUID" => HirType::Primitive(PrimitiveType::UUID),
            "Timestamp" => HirType::Primitive(PrimitiveType::Timestamp),
            "Email" => HirType::Primitive(PrimitiveType::Email),
            "Void" => HirType::Primitive(PrimitiveType::Void),
            other => HirType::Custom(other.to_string()),
        }
    }

    /// Determines whether values of this type obey Value Semantics (Tier 1 Copy)
    /// versus Dynamic Heap Collections (Tier 2 Single-Owner Move Semantics).
    pub fn is_copy(&self, records: &HashMap<String, RecordDef>) -> bool {
        match self {
            HirType::Primitive(p) => match p {
                PrimitiveType::Int
                | PrimitiveType::Float
                | PrimitiveType::Boolean
                | PrimitiveType::UUID
                | PrimitiveType::Timestamp
                | PrimitiveType::Void => true,
                PrimitiveType::Text | PrimitiveType::Email => false,
            },
            HirType::Custom(name) => {
                // If it is an internal record whose fields are all copy types, it has value copy semantics.
                if let Some(record) = records.get(name) {
                    record.fields.iter().all(|f| f.ty.is_copy(records))
                } else {
                    false
                }
            }
            HirType::Reference(_, _) => true,
            _ => false,
        }
    }
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct AliasDef {
    pub previous_name: String,
    pub in_version: u32,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct FieldDef {
    pub name: String,
    pub ty: HirType,
    pub default_val: Option<String>,
    pub alias: Option<AliasDef>,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct UpcastDef {
    pub from_version: u32,
    pub as_ident: Option<String>,
    pub assignments: Vec<(String, String)>,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct DowncastDef {
    pub to_version: u32,
    pub assignments: Vec<(String, String)>,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct SchemaDef {
    pub name: String,
    pub version: Option<u32>,
    pub fields: Vec<FieldDef>,
    pub upcasts: Vec<UpcastDef>,
    pub downcasts: Vec<DowncastDef>,
}

/// Internal Domain Record (Gate 1 safety, skipped in Gate 2 wire contracts)
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct RecordDef {
    pub name: String,
    pub fields: Vec<FieldDef>,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct ChoiceDef {
    pub name: String,
    pub variants: Vec<String>,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct ErrorVariantDef {
    pub name: String,
    pub param: Option<(String, HirType)>,
    pub status_code: u16,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct ErrorDef {
    pub name: String,
    pub variants: Vec<ErrorVariantDef>,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub enum IsolationKind {
    InProcess,
    SubprocessWorker,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct CapabilitySpecDef {
    pub resource: String,
    pub sub_resource: Option<String>,
    pub alias: Option<String>,
    pub actions: Vec<String>,
    pub args: Vec<(String, String)>,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct NativeLibDef {
    pub name: String,
    pub source: String,
    pub isolation: IsolationKind,
    pub capabilities: Vec<CapabilitySpecDef>,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct RouteDef {
    pub name: String,
    pub method: String,
    pub path: String,
    pub body_param: Option<(String, HirType)>,
    pub return_type: HirType,
    pub inferred_capabilities: Vec<String>,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct ServiceDef {
    pub name: String,
    pub using_capabilities: Vec<CapabilitySpecDef>,
    pub routes: Vec<RouteDef>,
}

// -----------------------------------------------------------------------------
// Milestone M2: Top-Level Functions, Blocks, Statements & Expressions
// -----------------------------------------------------------------------------

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct FunctionDef {
    pub name: String,
    pub is_public: bool,
    pub params: Vec<(String, HirType)>,
    pub return_type: HirType,
    pub required_capabilities: Vec<String>,
    pub body: Option<BlockDef>,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct BlockDef {
    pub stmts: Vec<StmtDef>,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub enum StmtDef {
    Let {
        name: String,
        is_mutable: bool,
        ty: Option<HirType>,
        init: ExprDef,
    },
    Assign {
        target: String,
        expr: ExprDef,
    },
    Return {
        expr: Option<ExprDef>,
    },
    If {
        condition: ExprDef,
        then_block: BlockDef,
        otherwise_block: Option<BlockDef>,
    },
    ForIn {
        item: String,
        collection: ExprDef,
        body: BlockDef,
    },
    ForRange {
        index: String,
        start: ExprDef,
        end: ExprDef,
        body: BlockDef,
    },
    Break,
    Continue,
    Expr(ExprDef),
    Block(BlockDef),
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub enum BinaryOp {
    Add,
    Sub,
    Mul,
    Div,
    Eq,
    NotEq,
    Lt,
    LtEq,
    Gt,
    GtEq,
    And,
    Or,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub enum ExprDef {
    LiteralInt(i64),
    LiteralFloat(String),
    LiteralText(String),
    LiteralBool(bool),
    LiteralNull,
    Var(String),
    Binary {
        op: BinaryOp,
        left: Box<ExprDef>,
        right: Box<ExprDef>,
    },
    Call {
        func: String,
        args: Vec<ExprDef>,
    },
    Borrow {
        target: String,
        is_mutable: bool,
    },
    FieldAccess {
        target: Box<ExprDef>,
        field: String,
    },
    RecordInit {
        record_name: String,
        fields: Vec<(String, ExprDef)>,
    },
    ListLit {
        element_type: Option<HirType>,
        elements: Vec<ExprDef>,
    },
    MapLit {
        key_type: Option<HirType>,
        value_type: Option<HirType>,
        entries: Vec<(ExprDef, ExprDef)>,
    },
    Index {
        target: Box<ExprDef>,
        index: Box<ExprDef>,
    },
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct StartDeclDef {
    pub is_service: bool,
    pub permissions: Vec<String>,
    pub return_type: HirType,
    pub body: Option<BlockDef>,
}

#[derive(Debug, Clone, Default, PartialEq, Eq, Serialize, Deserialize)]
pub struct SymbolTable {
    pub choices: HashMap<String, ChoiceDef>,
    pub schemas: HashMap<String, SchemaDef>,
    pub records: HashMap<String, RecordDef>,
    pub functions: HashMap<String, FunctionDef>,
    pub errors: HashMap<String, ErrorDef>,
    pub native_libs: HashMap<String, NativeLibDef>,
    pub services: HashMap<String, ServiceDef>,
    pub has_startup: bool,
    pub startup: Option<StartDeclDef>,
}
