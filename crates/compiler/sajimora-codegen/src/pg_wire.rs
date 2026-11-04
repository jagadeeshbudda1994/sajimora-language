// =========================================================================
// Sajimora Compiler Core - PostgreSQL Wire Protocol Driver Pilot
// Section 7.7: PostgreSQL Frontend/Backend Protocol 3.0 Pilot
// =========================================================================

pub const PG_PROTOCOL_VERSION_3: i32 = 196608; // (3 << 16)

#[derive(Debug, PartialEq, Eq)]
pub enum PgServerMessage<'a> {
    AuthenticationOk,
    AuthenticationCleartextPassword,
    AuthenticationMd5Password(&'a [u8]),
    ReadyForQuery(u8), // 'I' = Idle, 'T' = In transaction, 'E' = Failed
    CommandComplete(&'a str),
    RowDescription(u16), // Number of fields
    DataRow(u16),        // Number of column values
    ErrorResponse(&'a str),
    Unknown(u8),
}

/// Builds a standard PostgreSQL 3.0 StartupMessage.
pub fn build_pg_startup_message(user: &str, database: &str) -> Vec<u8> {
    let mut payload = Vec::new();
    // Protocol version 3.0
    payload.extend_from_slice(&PG_PROTOCOL_VERSION_3.to_be_bytes());

    // "user" parameter
    payload.extend_from_slice(b"user\0");
    payload.extend_from_slice(user.as_bytes());
    payload.push(0);

    // "database" parameter
    payload.extend_from_slice(b"database\0");
    payload.extend_from_slice(database.as_bytes());
    payload.push(0);

    // Terminator null byte
    payload.push(0);

    // Prefix with total length (including the 4-byte length integer itself)
    let total_len = (payload.len() + 4) as i32;
    let mut msg = Vec::with_capacity(total_len as usize);
    msg.extend_from_slice(&total_len.to_be_bytes());
    msg.extend_from_slice(&payload);
    msg
}

/// Builds a PostgreSQL Simple Query message ('Q').
pub fn build_pg_query(sql: &str) -> Vec<u8> {
    let sql_bytes = sql.as_bytes();
    let total_len = (sql_bytes.len() + 5) as i32; // 4 bytes len + 1 null terminator

    let mut msg = Vec::with_capacity(total_len as usize + 1);
    msg.push(b'Q');
    msg.extend_from_slice(&total_len.to_be_bytes());
    msg.extend_from_slice(sql_bytes);
    msg.push(0); // Null terminator
    msg
}

/// Builds a PostgreSQL Terminate message ('X').
pub fn build_pg_terminate() -> Vec<u8> {
    vec![b'X', 0, 0, 0, 4]
}

/// Parses a PostgreSQL backend message from raw bytes.
pub fn parse_pg_message(data: &[u8]) -> Option<(PgServerMessage<'_>, usize)> {
    if data.len() < 5 {
        return None;
    }

    let msg_type = data[0];
    let len_bytes: [u8; 4] = [data[1], data[2], data[3], data[4]];
    let length = i32::from_be_bytes(len_bytes) as usize;

    if data.len() < length + 1 {
        return None; // Incomplete packet
    }

    let payload = &data[5..1 + length];
    let parsed = match msg_type {
        b'R' => {
            if payload.len() >= 4 {
                let code = i32::from_be_bytes([payload[0], payload[1], payload[2], payload[3]]);
                match code {
                    0 => PgServerMessage::AuthenticationOk,
                    3 => PgServerMessage::AuthenticationCleartextPassword,
                    5 => PgServerMessage::AuthenticationMd5Password(&payload[4..8]),
                    _ => PgServerMessage::Unknown(msg_type),
                }
            } else {
                PgServerMessage::Unknown(msg_type)
            }
        }
        b'Z' => {
            let status = if !payload.is_empty() { payload[0] } else { b'I' };
            PgServerMessage::ReadyForQuery(status)
        }
        b'C' => {
            let tag = std::str::from_utf8(payload)
                .unwrap_or("")
                .trim_end_matches('\0');
            PgServerMessage::CommandComplete(tag)
        }
        b'T' => {
            if payload.len() >= 2 {
                let count = u16::from_be_bytes([payload[0], payload[1]]);
                PgServerMessage::RowDescription(count)
            } else {
                PgServerMessage::Unknown(msg_type)
            }
        }
        b'D' => {
            if payload.len() >= 2 {
                let count = u16::from_be_bytes([payload[0], payload[1]]);
                PgServerMessage::DataRow(count)
            } else {
                PgServerMessage::Unknown(msg_type)
            }
        }
        b'E' => {
            let msg = std::str::from_utf8(payload)
                .unwrap_or("Error")
                .trim_end_matches('\0');
            PgServerMessage::ErrorResponse(msg)
        }
        _ => PgServerMessage::Unknown(msg_type),
    };

    Some((parsed, 1 + length))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_pg_startup_message_encoding() {
        let startup = build_pg_startup_message("sjm_user", "sjm_db");
        assert!(startup.len() >= 8);

        let len = i32::from_be_bytes([startup[0], startup[1], startup[2], startup[3]]) as usize;
        assert_eq!(len, startup.len());

        let proto = i32::from_be_bytes([startup[4], startup[5], startup[6], startup[7]]);
        assert_eq!(proto, PG_PROTOCOL_VERSION_3);
    }

    #[test]
    fn test_pg_query_encoding() {
        let sql = "SELECT version();";
        let query = build_pg_query(sql);

        assert_eq!(query[0], b'Q');
        let len = i32::from_be_bytes([query[1], query[2], query[3], query[4]]) as usize;
        assert_eq!(len, sql.len() + 5);
        assert_eq!(query[query.len() - 1], 0);
    }

    #[test]
    fn test_pg_terminate_encoding() {
        let term = build_pg_terminate();
        assert_eq!(term, vec![b'X', 0, 0, 0, 4]);
    }

    #[test]
    fn test_pg_server_message_parsing() {
        // AuthenticationOk: 'R', len = 8, code = 0
        let auth_ok_bytes = [b'R', 0, 0, 0, 8, 0, 0, 0, 0];
        let (msg, consumed) = parse_pg_message(&auth_ok_bytes).expect("Parse AuthOk");
        assert_eq!(msg, PgServerMessage::AuthenticationOk);
        assert_eq!(consumed, 9);

        // ReadyForQuery: 'Z', len = 5, status = 'I'
        let ready_bytes = [b'Z', 0, 0, 0, 5, b'I'];
        let (msg, consumed) = parse_pg_message(&ready_bytes).expect("Parse Ready");
        assert_eq!(msg, PgServerMessage::ReadyForQuery(b'I'));
        assert_eq!(consumed, 6);

        // CommandComplete: 'C', len = 13, tag = "SELECT 1\0"
        let mut cc_bytes = vec![b'C', 0, 0, 0, 13];
        cc_bytes.extend_from_slice(b"SELECT 1\0");
        let (msg, _) = parse_pg_message(&cc_bytes).expect("Parse CommandComplete");
        assert_eq!(msg, PgServerMessage::CommandComplete("SELECT 1"));
    }
}
