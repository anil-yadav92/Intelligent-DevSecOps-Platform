# Test Plan

| Test ID | Area | Input / Action | Expected Result |
|---|---|---|---|
| APP-001 | Home page | GET `/` | HTTP 200 and dashboard text |
| APP-002 | About page | GET `/about` | HTTP 200 |
| API-001 | Health | GET `/health` | HTTP 200, status `healthy` |
| API-002 | Readiness | GET `/ready` | HTTP 200 and database `ready` |
| API-003 | Status | GET `/api/status` | HTTP 200 with application/deployment/recovery data |
| API-004 | Deployment | POST valid deployment | HTTP 201 and deployment appears in status |
| API-005 | Validation | POST deployment without version | HTTP 400 |
| API-006 | Recovery | POST valid recovery event | HTTP 201 |
| API-007 | Metrics | GET `/metrics` | HTTP 200 and `app_http_requests_total` |
| API-008 | Missing route | GET unknown route | HTTP 404 JSON |
| DOC-001 | Docker | Build and run image | Container becomes healthy |
| DOC-002 | Docker Compose | `docker compose up` | Web service starts on port 5000 |
| K8S-001 | Deployment | Apply Kubernetes YAML | 2 pods become Ready |
| K8S-002 | Recovery | Delete one pod | Deployment restarts it |
| K8S-003 | Rolling update | Set bad image | Rollout fails |
| K8S-004 | Rollback | `rollback.ps1` | Previous stable revision returns to Ready |
| SEC-001 | Gitleaks | Run secret scan | No real secrets detected |
| SEC-002 | Trivy | Scan image | CRITICAL/HIGH findings identified and threshold enforced |

Record an actual result using:

```text
Test ID:
Date:
Command:
Observed output:
Pass/Fail:
Evidence screenshot/log:
```
