# AWS Deployment Guide — FogGuard

## Prerequisites
1. Install **AWS CLI v2** and **AWS SAM CLI**.
2. Configure credentials (`aws configure`) for your target account and region (recommended: `ap-south-1`, Mumbai).
3. Copy `infrastructure/samconfig.example.toml` to `infrastructure/samconfig.toml` and set `CorsAllowedOrigin` to your Amplify Hosting URL.

## Backend Deployment (SAM)
```powershell
cd FogGuard\infrastructure
sam build
sam deploy --guided
```
Record the `ApiEndpoint` and `AlertsTopicArn` outputs.

## Frontend Deployment (AWS Amplify Hosting)
1. Connect the `FogGuard` GitHub repository to AWS Amplify Hosting.
2. Set build root to `FogGuard/frontend`.
3. Set environment variable `VITE_API_BASE_URL` to `<ApiEndpoint>/api/v1`.
4. Deploy `main` branch.

## Cleanup (Avoid Ongoing Charges)
```powershell
sam delete --stack-name fogguard-dev
```
Delete the Amplify app from the AWS Amplify Console if no longer needed.
