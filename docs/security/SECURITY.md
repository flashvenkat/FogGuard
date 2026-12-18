# Security Policy — FogGuard

- **No Secrets in Git:** All `.env` files, `.pem`/`.key` files, and `samconfig.toml` are excluded via `.gitignore`.
- **Least-Privilege IAM:** AWS SAM templates grant only table-scoped DynamoDB CRUD and topic-scoped SNS Publish permissions.
- **No Unauthorized Scraping:** FogGuard never scrapes protected railway portals or bypasses access controls.
- **Dependency Hygiene:** Keep `backend/requirements.txt` and `frontend/package.json` minimal and audited (`npm audit` / `pip check`).
