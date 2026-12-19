# Cost Estimation & Budget Controls — FogGuard (AWS `ap-south-1` Mumbai)

> **Important Notice:** AWS services are not guaranteed free, and AWS Budgets alerts are notifications—**not** hard spending caps. Explicit user approval is required before provisioning any cloud stack.

## 1. Small Demo Traffic Scenario (~5,000 API requests/month, 100 monitored journeys)
- **AWS Lambda (`FogGuardApiFunction`, `FogGuardMonitoringFunction`, 256 MB):**
  - ~5,000 API invocations + ~2,880 EventBridge 15-min sweep invocations = ~7,880 invocations/month (~1.5s avg = ~3,000 GB-seconds).
  - **Within AWS Always-Free Tier** (1,000,000 requests & 400,000 GB-s/month). Estimated charge: **\$0.00** (Free Tier) / ~\$0.05 if Free Tier exhausted.
- **Amazon API Gateway (HTTP API):**
  - 5,000 requests at \$1.00/million = **< \$0.01/month**.
- **Amazon DynamoDB (On-Demand `PAY_PER_REQUEST`, 4 tables + GSI):**
  - ~20,000 RCUs / ~10,000 WCUs, < 100 MB storage with 3-day TTL. **Within Always-Free Tier** (25 GB storage) / ~\$0.05/month.
- **Amazon EventBridge (15-min scheduled rule):**
  - Built-in rule invocation to Lambda; negligible cost (**\$0.00**).
- **Amazon SNS (Email notifications):**
  - First 1,000 email notifications/month are within Free Tier (**\$0.00**). SMS is intentionally disabled.
- **Amazon CloudWatch Logs (14-day retention):**
  - < 50 MB/month ingestion (**\$0.00** within 5 GB Free Tier).
- **AWS Amplify Hosting:**
  - Free Tier covers 1,000 build minutes/month and 15 GB served/month (**\$0.00** within Free Tier; \$0.15/GB served thereafter).
- **Estimated Total (Demo Traffic):** **\$0.00 – \$0.50 / month** (assuming standard Free Tier or AWS credits).

## 2. Higher-Traffic Scenario (~500,000 API requests/month, 10,000 active journeys)
- **API Gateway HTTP API:** 0.5M × \$1.00 = **~\$0.50**
- **AWS Lambda:** ~500k invocations @ 256MB, 0.3s avg = ~37,500 GB-s (**Within Free Tier**, or ~\$0.65 beyond Free Tier)
- **DynamoDB On-Demand:** ~1M writes + ~2M reads + 1 GB storage ≈ **~\$1.80 – \$2.50**
- **CloudWatch Logs & Data Transfer:** **~\$1.00 – \$2.00**
- **Estimated Total (Higher Traffic):** **~\$4.00 – \$6.00 / month**

## 3. Recommended Cost Controls
1. Set an **AWS Budget** at \$5.00/month with 50% and 80% email alerts before deploying.
2. Never provision NAT Gateways, always-on EC2/RDS, or SMS notifications.
3. Run `sam delete --stack-name fogguard-dev` immediately after hackathon judging concludes.
