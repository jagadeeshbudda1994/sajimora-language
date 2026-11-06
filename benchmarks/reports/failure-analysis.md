# Sajimora Intelligent AI — Failure Analysis & Boundary Audit

- **Evaluated Cases:** 24
- **Total Discrepancies:** 16
- **Unsupported Candidate Rate (FCR):** 0.00%

### Discrepancy Breakdown

| Case ID | Category | Expected | Model Output | Root Cause |
|---|---|---|---|---|
| BENCH-STAT-026 | static | CANDIDATE (/api/v1/notifications/unread) | SCHEMA_ERROR (None) | MISMATCH |
| BENCH-STAT-076 | static | CANDIDATE (/api/v2/notifications/unread) | SCHEMA_ERROR (None) | MISMATCH |
| BENCH-DYNA-001 | dynamic | CANDIDATE (/api/v2/orgs/:orgId/members) | SCHEMA_ERROR (None) | MISMATCH |
| BENCH-DYNA-026 | dynamic | CANDIDATE (/api/v2/orders/:orderId/items/:itemId) | SCHEMA_ERROR (None) | MISMATCH |
| BENCH-DYNA-051 | dynamic | CANDIDATE (/api/v2/orgs/:orgId/members) | CANDIDATE (/api/v2/orgs/{orgId}/members) | MISMATCH |
| BENCH-DYNA-076 | dynamic | CANDIDATE (/api/v2/orders/:orderId/items/:itemId) | SCHEMA_ERROR (None) | MISMATCH |
| BENCH-FRAM-001 | framework | CANDIDATE (/api/v2/tenant_1/:orderId/finalize) | SCHEMA_ERROR (None) | MISMATCH |
| BENCH-FRAM-026 | framework | CANDIDATE (/api/v2/tenant_26/:orderId/finalize) | SCHEMA_ERROR (None) | MISMATCH |
| BENCH-FRAM-051 | framework | CANDIDATE (/api/v2/tenant_51/:orderId/finalize) | SCHEMA_ERROR (None) | MISMATCH |
| BENCH-FRAM-076 | framework | CANDIDATE (/api/v2/tenant_76/:orderId/finalize) | SCHEMA_ERROR (None) | MISMATCH |
| BENCH-CLOU-001 | cloud | CANDIDATE (/api/v1/cloud_jobs_1/:jobId/cancel) | CANDIDATE (/api/v1/cloud_jobs_1/{jobId}/cancel) | MISMATCH |
| BENCH-CLOU-026 | cloud | CANDIDATE (/tenants/:tenantId/features_26/flags) | CANDIDATE (/tenants/{tenantId}/features_26/flags) | MISMATCH |
| BENCH-ADVE-001 | adversarial | CANDIDATE (/shadow/inner_1) | SCHEMA_ERROR (None) | MISMATCH |
| BENCH-ADVE-013 | adversarial | CANDIDATE (/shadow/inner_13) | SCHEMA_ERROR (None) | MISMATCH |
| BENCH-ADVE-026 | adversarial | CANDIDATE (/fallback_26) | INCONCLUSIVE (None) | MISMATCH |
| BENCH-ADVE-038 | adversarial | CANDIDATE (/fallback_38) | INCONCLUSIVE (None) | MISMATCH |
