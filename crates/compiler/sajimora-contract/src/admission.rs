//! admission.rs — Cryptographic signing and Ed25519 exception verification.
//! Extracted directly from sajimora-v32 admission engine.

use crate::envelope::ContractArtifactEnvelope;
use ed25519_dalek::{Signature, Signer, SigningKey, Verifier, VerifyingKey};

pub const ENVELOPE_SIGN_DOMAIN_HEADER: &str = "sajimora-envelope-v2:";

/// Sign a sealed contract envelope with an authorized Ed25519 signing key.
pub fn sign_envelope(
    signing_key: &SigningKey,
    envelope: &mut ContractArtifactEnvelope,
) -> Result<String, String> {
    if envelope.integrity.is_none() {
        envelope.seal().map_err(|e| format!("Seal error: {}", e))?;
    }

    let digest = &envelope.integrity.as_ref().unwrap().sha256;
    let payload = format!("{}{}", ENVELOPE_SIGN_DOMAIN_HEADER, digest);
    let signature: Signature = signing_key.sign(payload.as_bytes());
    let sig_hex = hex::encode(signature.to_bytes());
    envelope.signature = Some(sig_hex.clone());
    Ok(sig_hex)
}

/// Verify the Ed25519 signature on a contract artifact envelope.
/// Enforces fail-closed security: requires valid canonical SHA-256 integrity before checking the signature.
pub fn verify_envelope_signature(
    verifying_key: &VerifyingKey,
    envelope: &ContractArtifactEnvelope,
) -> bool {
    if !envelope.verify_integrity() {
        return false;
    }

    let sig_hex = match &envelope.signature {
        Some(s) => s,
        None => return false,
    };

    let digest = match &envelope.integrity {
        Some(i) => &i.sha256,
        None => return false,
    };

    let sig_bytes = match hex::decode(sig_hex) {
        Ok(b) if b.len() == 64 => b,
        _ => return false,
    };

    let signature = match Signature::from_slice(&sig_bytes) {
        Ok(s) => s,
        Err(_) => return false,
    };

    let payload = format!("{}{}", ENVELOPE_SIGN_DOMAIN_HEADER, digest);
    verifying_key.verify(payload.as_bytes(), &signature).is_ok()
}
