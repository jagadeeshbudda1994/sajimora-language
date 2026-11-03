use crate::canonical::compute_canonical_digest;
use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::collections::BTreeMap;

pub const ARTIFACT_ENVELOPE_VERSION_V2: &str = "SAJIMORA_CONTRACT_ARTIFACT_V2";
pub const FRAMEWORK_SAJIMORA_NATIVE: &str = "SAJIMORA_NATIVE";

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct FieldSnapshot {
    pub name: String,
    pub ty: String,
    pub optional: bool,
    pub has_default: bool,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub alias: Option<String>,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct SchemaSnapshot {
    pub name: String,
    pub version: u32,
    pub fields: BTreeMap<String, FieldSnapshot>,
    pub sha256_hash: String,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct EndpointSnapshot {
    pub name: String,
    pub method: String,
    pub path: String,
    pub return_type: String,
    pub capabilities: Vec<String>,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct ServiceSnapshot {
    pub name: String,
    pub capabilities: Vec<String>,
    pub endpoints: Vec<EndpointSnapshot>,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct ManifestContent {
    pub schemas: BTreeMap<String, SchemaSnapshot>,
    pub services: BTreeMap<String, ServiceSnapshot>,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct ArtifactIntegrity {
    pub sha256: String,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct ContractArtifactEnvelope {
    pub schema_version: String,
    pub artifact_kind: String,
    pub framework_profile: String,
    pub tool_version: String,
    pub repository_id: String,
    pub service_id: String,
    pub deployment_seq: u64,
    pub manifest: ManifestContent,
    pub integrity: Option<ArtifactIntegrity>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub signature: Option<String>,
}

impl ContractArtifactEnvelope {
    pub fn new(
        repository_id: impl Into<String>,
        service_id: impl Into<String>,
        deployment_seq: u64,
        manifest: ManifestContent,
    ) -> Self {
        Self {
            schema_version: ARTIFACT_ENVELOPE_VERSION_V2.to_string(),
            artifact_kind: "BACKEND_CONTRACT".to_string(),
            framework_profile: FRAMEWORK_SAJIMORA_NATIVE.to_string(),
            tool_version: "0.5.0".to_string(),
            repository_id: repository_id.into(),
            service_id: service_id.into(),
            deployment_seq,
            manifest,
            integrity: None,
            signature: None,
        }
    }

    /// Seals the envelope by computing its canonical SHA-256 digest with integrity=null and signature omitted.
    pub fn seal(&mut self) -> Result<(), serde_json::Error> {
        let mut val = serde_json::to_value(&self)?;
        if let Some(obj) = val.as_object_mut() {
            obj.insert("integrity".to_string(), Value::Null);
            obj.remove("signature");
        }
        let digest = compute_canonical_digest(&val);
        self.integrity = Some(ArtifactIntegrity { sha256: digest });
        Ok(())
    }

    /// Verifies the envelope's cryptographic integrity against its payload.
    pub fn verify_integrity(&self) -> bool {
        let stored_sha = match &self.integrity {
            Some(i) => &i.sha256,
            None => return false,
        };

        let mut val = match serde_json::to_value(self) {
            Ok(v) => v,
            Err(_) => return false,
        };

        if let Some(obj) = val.as_object_mut() {
            obj.insert("integrity".to_string(), Value::Null);
            obj.remove("signature");
        }

        let computed_sha = compute_canonical_digest(&val);
        &computed_sha == stored_sha
    }

    pub fn to_canonical_json(&self) -> String {
        let val = serde_json::to_value(self).unwrap_or(Value::Null);
        crate::canonical::canonical_json(&val)
    }
}
