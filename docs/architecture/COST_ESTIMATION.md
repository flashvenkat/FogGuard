# Cost Estimation — FogGuard (AWS Serverless)

FogGuard is designed to minimize cloud costs during hackathon evaluation and low-traffic usage:
- **AWS Lambda (`FogGuardApiFunction`, `FogGuardMonitoringFunction`):** 256 MB memory, 15–30s timeout. Free Tier covers 1M requests and 400,000 GB-seconds/month; beyond Free Tier, typical demo usage (<10,000 invocations/month) is under \$0.20/month.
- **Amazon API Gateway (HTTP API):** \$1.00 per million requests after Free Tier; demo traffic is typically < \$0.05/month.
- **Amazon DynamoDB (On-Demand `PAY_PER_REQUEST`):** No idle capacity charges; TTL automatically expires temporary journey and weather cache records.
- **Amazon EventBridge:** 15-minute scheduled rule (~2,880 invocations/month) — negligible cost.
- **Amazon SNS (Email):** First 1,000 email notifications/month are within AWS Free Tier; SMS is intentionally omitted to avoid per-message charges.
- **Amazon CloudWatch Logs:** 14-day retention policy prevents unbounded log storage growth.
- **Avoided Expensive Resources:** No NAT Gateways, no always-on EC2/RDS instances, and no managed LLM endpoints.

*Note: AWS services are not guaranteed free; always monitor AWS Billing & Cost Explorer and run `sam delete` after evaluation.*
