# Environment Audit — FogGuard

**Audit Timestamp:** 2026-12-19T05:16:06+05:30 (IST)  
**Workspace Path:** `C:\Users\mrush\OneDrive\Desktop\iqooo\FogGuard`  
**Operating System:** Windows 11 (host)

## Tooling & Runtime Availability

| Tool / Runtime | Status | Verified Version / Details | Notes |
|---|---|---|---|
| Node.js | Available | `v24.12.0` | Compatible with Vite + React + TypeScript |
| npm | Available | `11.7.0` | Used for frontend package management & build |
| Python | Available | `3.12.10` | Includes `fastapi 0.162.0`, `uvicorn 0.54.0`, `pydantic 2.14.2`, `httpx 0.28.1`, `pytest 8.4.2` |
| Git | Available | `2.52.0.windows.1` | Version control ready |
| GitHub CLI (`gh`) | Blocked in sandbox | `Access is denied` reading `AppData\Roaming\GitHub CLI\config.yml` | Requires host-level auth or manual repo creation / push |
| Docker | Available (daemon config restricted in sandbox) | `29.9.3` | CLI present; `.docker/config.json` inaccessible in sandbox |
| FFmpeg | Available | `9.0.2-full_build-www.gyan.dev` | Available for demo video verification |
| AWS CLI (`aws`) | Not Installed | Command not found | AWS deployment requires installing AWS CLI + configuring credentials |
| AWS SAM CLI (`sam`) | Not Installed | Command not found | SAM template authored and validated structurally; cloud deploy requires `sam` CLI |
| WSL | Blocked in sandbox | `Wsl/E_ACCESSDENIED` | Windows native Python/Node used |

## AWS Credential & Region Status

- **AWS CLI / SAM CLI:** Not installed in the current PATH.
- **AWS Credentials:** Not configured / not accessible in the sandbox environment.
- **Impact on Development:** Core backend (FastAPI + AWS Lambda Mangum-compatible handlers), DynamoDB repository abstraction (with in-memory/JSON local fallback + boto3 DynamoDB adapter), EventBridge/SNS notification workflow, and `infrastructure/template.yaml` (AWS SAM) are all implemented and tested locally. Cloud provisioning (`sam deploy`) is documented as a pending user-authorized action.
