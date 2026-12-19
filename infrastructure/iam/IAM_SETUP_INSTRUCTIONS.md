# FogGuard — Least-Privilege IAM & Console Setup Instructions

**Target Account:** `443618463182`  
**Target Region:** `ap-south-1` (Mumbai)  
**Target Stack:** `fogguard-dev`  
**AWS CLI Profile:** `fogguard` (`arn:aws:iam::443618463182:user/fogguard-deployer`)  
**Verified Baseline Commit:** `dbc9394`

> **Do NOT grant `AdministratorAccess`, do NOT use root access keys, and do NOT modify any NightShield resources.**

---

## 1. Key Fixes Applied Compared to Generic Policies
- **Case-sensitive DynamoDB ARNs:** Matches exact names in `infrastructure/template.yaml`:
  - `FogGuard-Journeys-dev` + `FogGuard-Journeys-dev/index/monitoring-index`
  - `FogGuard-Assessments-dev`
  - `FogGuard-Alerts-dev`
- **EventBridge & SNS Included:** Scoped strictly to `rule/fogguard-monitoring-sweep-dev` and `fogguard-alerts-dev`.
- **No Unrestricted Role Creation:** Uses **pre-created** Lambda execution roles (`fogguard-api-dev-role`, `fogguard-monitoring-dev-role`). `fogguard-deployer` has **no** `iam:CreateRole`, `iam:PutRolePolicy`, or `iam:AttachRolePolicy`.
- **Separated `iam:PassRole`:** Dedicated statement scoped only to the two pre-created role ARNs with `Condition: { "StringEquals": { "iam:PassedToService": "lambda.amazonaws.com" } }`.
- **Dedicated Private S3 Artifact Bucket:** `fogguard-sam-artifacts-443618463182-ap-south-1` (no wildcard `s3:*` on `*`).

---

## 2. Step-by-Step AWS Console Setup

### Step 1: Create Private S3 SAM Artifact Bucket
1. Open **S3 Console** in region **Asia Pacific (Mumbai) `ap-south-1`**.
2. Click **Create bucket**.
3. Bucket name: `fogguard-sam-artifacts-443618463182-ap-south-1`.
4. Keep **Block all public access** enabled.
5. Default encryption: **SSE-S3**.
6. Click **Create bucket**.

### Step 2: Create Pre-Created Lambda Execution Role — API Function
1. Open **IAM Console → Roles → Create role**.
2. Choose **Custom trust policy** and paste [lambda-trust-policy.json](lambda-trust-policy.json).
3. Click **Next** (skip managed policies — do NOT attach `AdministratorAccess`).
4. Role name: `fogguard-api-dev-role`.
5. Click **Create role**.
6. Open `fogguard-api-dev-role` → **Add permissions → Create inline policy → JSON**.
7. Paste [fogguard-api-role-policy.json](fogguard-api-role-policy.json).
8. Name it `FogGuardApiLeastPrivilege` and click **Create policy**.

### Step 3: Create Pre-Created Lambda Execution Role — Monitoring Function
1. Open **IAM Console → Roles → Create role**.
2. Choose **Custom trust policy** and paste [lambda-trust-policy.json](lambda-trust-policy.json).
3. Role name: `fogguard-monitoring-dev-role`.
4. Click **Create role**.
5. Open `fogguard-monitoring-dev-role` → **Add permissions → Create inline policy → JSON**.
6. Paste [fogguard-monitoring-role-policy.json](fogguard-monitoring-role-policy.json).
7. Name it `FogGuardMonitoringLeastPrivilege` and click **Create policy**.

### Step 4: Attach Deployer Policy to `fogguard-deployer` (or CloudFormation Execution Role)
- **Option A (Direct deployer user):**
  1. Open **IAM Console → Users → `fogguard-deployer` → Add permissions → Create inline policy → JSON**.
  2. Paste [fogguard-deployer-policy.json](fogguard-deployer-policy.json).
  3. Name it `FogGuardSamDeployerLeastPrivilege` and click **Create policy**.
- **Option B (Optional CloudFormation Execution Role):**
  1. Create role `fogguard-cfn-exec-role` with trust policy [cfn-exec-trust-policy.json](cfn-exec-trust-policy.json).
  2. Attach inline policy [fogguard-deployer-policy.json](fogguard-deployer-policy.json).
  3. Pass `--role-arn arn:aws:iam::443618463182:role/fogguard-cfn-exec-role` when running `sam deploy`.

---

## 3. Required `template.yaml` Binding Before `sam deploy`
Because CloudFormation does not allow inline `Policies:` on an `AWS::Serverless::Function` when `Role:` is supplied, update `infrastructure/template.yaml` (once approved for deployment) to:
1. Add parameters `ApiExecutionRoleArn` and `MonitoringExecutionRoleArn`.
2. Replace `Policies:` on `FogGuardApiFunction` with `Role: !Ref ApiExecutionRoleArn`.
3. Replace `Policies:` on `FogGuardMonitoringFunction` with `Role: !Ref MonitoringExecutionRoleArn`.

*(Per your instruction, `infrastructure/template.yaml` has NOT been modified yet.)*

---

## 4. AWS Amplify Hosting Permissions (Separate from SAM)
Amplify Hosting connects to `https://github.com/flashvenkat/FogGuard` (`main`, monorepo app root `frontend`) via the **AWS Amplify GitHub App** in the Amplify Console:
- `fogguard-deployer` does **not** need `amplify:*` permissions if you connect the repo in the AWS Amplify Console.
- Amplify only builds and hosts the static Vite SPA (`frontend/dist`) and injects `VITE_API_BASE_URL` pointing to the deployed HTTP API URL. No backend secrets or AWS credentials belong in Amplify environment variables.

---

## 5. Policy Validation Summary
- **Local JSON & structural validation:** All 5 JSON files passed `json.load()` cleanly.
- **AWS IAM Access Analyzer (`validate-policy`):** Returned `AccessDeniedException` because `fogguard-deployer` correctly lacks `access-analyzer:ValidatePolicy`. To run Access Analyzer validation, execute in the IAM Console Policy Editor (which runs Access Analyzer automatically) or with an IAM admin/analyzer role.
