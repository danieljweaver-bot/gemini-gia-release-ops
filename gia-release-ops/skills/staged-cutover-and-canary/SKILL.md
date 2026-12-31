---
name: staged-cutover-and-canary
description: Execute and verify Gemini Investment Advisor staged Cloud Run deployments, zero-disk Secret Manager uploads, reversible Cloud SQL PostgreSQL 18.6 migrations, and 12-check OWASP 2025 canary smoke gates. Use whenever preparing staging releases, running migrations, verifying canary health, cutting over Cloud Armor WAF, or executing rollbacks.
---

# Staged Cloud Run Cutover, Cloud SQL 18.6 Migration, and Canary Gate

Follow this six-stage procedure from `docs/09-deployment-and-cutover-runbook.md` and `docs/00-README-HANDOFF.md`. Halt on every One-Way Door (`DOOR-03..07`) until `@danieljweaver-controller` records approval.

## Stage 0: Leaf `gcloud` Syntax Validation (Mandatory)
Always validate exact leaf syntax before running any `gcloud` command:
```powershell
gcloud help secrets describe
gcloud help secrets create
gcloud help secrets versions add
gcloud help secrets versions disable
gcloud help run jobs execute
gcloud help run services update-traffic
```

## Stage 1 & 2: Secret Shells, Staged Terraform (`DOOR-03`), and Zero-Disk Secret Ingestion (`DOOR-04`)
1. Confirm the 6 canonical Secret Manager shells exist (`sec-edgar-user-agent`, `tiingo-api-key`, `fred-api-key`, `google-oauth-client-secret`, `commercial-llm-keys`, `acled-credentials`) with zero plaintext `secret_data` in Terraform state.
2. Generate staging Terraform plan with `enable_edge_cutover=false`:
   ```powershell
   terraform -chdir=infra/terraform init
   terraform -chdir=infra/terraform validate
   terraform -chdir=infra/terraform plan `
       -var="project_id=gemini-investment-advisor" `
       -var="region=us-central1" `
       -var="billing_account_id=<var.billing_account_id>" `
       -var="container_image=us-central1-docker.pkg.dev/gemini-investment-advisor/advisor-containers/advisor-api:staging" `
       -var="enable_edge_cutover=false" `
       -out=u7-staging.tfplan
   ```
   - **Containerized Terraform `1.10` & Workstation Quota Isolation**: When running `hashicorp/terraform:1.10` via Docker, mount `"$env:APPDATA\gcloud:/root/.config/gcloud:ro"` and pass `-e GOOGLE_PROJECT=gemini-investment-advisor -e GOOGLE_CLOUD_QUOTA_PROJECT=gemini-investment-advisor` (never print access tokens and never mutate global `gcloud config`, which may target a sibling project).
   - **Live Cloud Run Digest, Post-PR Env Sync & Masked SMS Alert Guard (`L#52`)**: Before any post-cutover `terraform plan`/`apply`, query the live `advisor-api` `@sha256` digest via `gcloud run services describe advisor-api` into `TF_VAR_container_image`, and pass active `enable_edge_cutover=true`, `enable_cloudhub_free_apis=true`, `enable_org_governance=true`, `enable_sms_alerts=true` (drive `for_each` via non-sensitive booleans, keeping phone PII strictly in runtime `TF_VAR_alert_sms_e164`), and App Hub workload/service maps. Because image-only CI/CD deploys (`gcloud run deploy --image`) preserve prior revision env vars (`EXPECTED_ALEMBIC_HEAD`) and Google Cloud Monitoring API masks SMS `labels.number` on refresh (`+1******XXXX`), target Cloud Run/WAF/Dashboard resources explicitly and create/import new `google_monitoring_alert_policy` keys into remote `tfstate` without mutating existing SMS notification channels.
   - **Clean Worktree Cache**: Remove untracked `infra/terraform/.terraform/` and `.terraform.lock.hcl` after Docker runs so repository directory-count guardian tests stay green.
3. Render zero-disk `SecureString` secret upload commands (sets `[Console]::InputEncoding = [System.Text.UTF8Encoding]::new($false)` before PS 5.1 `Process::Start` so `.NET 4.8` never prefixes a 3-byte UTF-8 BOM `L#49`, strips `\r\n`, streams UTF-8 to `--data-file=-`, and runs `ZeroFreeBSTR` in `finally`):
   ```powershell
   python scripts/render_secret_ingest_commands.py --project-id gemini-investment-advisor
   ```
   - For interactive `Read-Host -AsSecureString` operator flows (such as Voice Design key ingestion), write a zero-secret helper `.ps1` script and provide a single-line `powershell -NoProfile -ExecutionPolicy Bypass -File "<script>.ps1"` command (`cmd /c "echo off | clip"` in `finally`) so multi-line clipboard pastes never swallow the masked prompt (`L#37`).

## Stage 3: Reversible Cloud SQL PostgreSQL 18.6 Migration (`DOOR-05`)
1. Run the offline SQL chain audit (`0001_identity_rls` through `0008_navigator_notebook`, zero sockets):
   ```powershell
   python -c "from src.ops.migration_runner import verify_all_migrations_offline; print(verify_all_migrations_offline())"
   ```
2. Preview pending DDL with `dry_run=True` and confirm `rolsuper=false` and `rolbypassrls=false` via `verify_db_role_safety` before human-authorized `dry_run=False` execution.
3. Because offline `.sql` verifiers (`_FORBIDDEN_RE`) ban inline `GRANT` clauses while `advisor-migrate` runs as `sa-advisor-jobs` and `advisor-api` runs as `sa-advisor-api`, ensure `src/jobs.py` `_run_migrate` executes an idempotent semicolon-free `GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE <new_rls_table> TO "sa-advisor-api@gemini-investment-advisor.iam"` gated on `is_pool == True` (`L#19, L#67`).
4. On schema fault, preview `downgrade_to_target(..., dry_run=True)` and execute deterministic reverse DDL paired with `04:00` UTC Cloud SQL PITR.

## Stage 4 & 5: Batch Jobs, 12-Check Canary (`C01..C12`), and Edge WAF Cutover (`DOOR-06`)
1. Execute single-flight `advisor-ingest` and `advisor-synthesize` jobs (`AICostGovernor <= 25.00 USD/mo`, `GroundingVerifier` enforced).
2. Run the 12-check OWASP Top 10 `2025` / LLM Top 10 `2025` canary suite:
   ```powershell
   python -c "from src.ops.canary_smoke import run_canary_smoke_suite; v = run_canary_smoke_suite(expected_head='0007_economist_council', max_latency_ms=1500); print(v.passed, v.rollback_recommended, v.failed_check_ids)"
   ```
   - Checks verified: `C01` `healthz` head/role, `C02` `X-API-Version` `400`, `C03` SPA `CSP`/`nosniff`, `C04` `/sw.js` `no-store`, `C05` unauth `401`, `C06` viewer read `200`, `C07` viewer admin `403`, `C08` cross-vault RLS `403`, `C09` idempotency `409`, `C10` CSV `=CMD()` `422`, `C11` `/mcp/v1` `MT-01` `-32003` block, `C12` traversal/OpenAPI `404`.
3. If `v.rollback_recommended` is `True`, shift Cloud Run traffic `100%` back to the prior revision immediately via `gcloud run services update-traffic` and halt cutover.
4. Confirm Cloud Armor `advisor-edge-waf` declares `advanced_options_config { json_parsing = "STANDARD" }` (`--json-parsing=STANDARD`) so OWASP CRS (`sensitivity: 1`) parses JSON bodies structurally without false `id932105-rce` `403` blocks (`L#38`), and stage new OWASP CRS upgrades (`*-v422-stable`) with `preview = true` plus IAP cookie/query exclusions (`__Host-GCP_IAP_`, `GCP_IAP_`, `GCP_IAAP_`, `__Host-gia_session`, `gcp-iap-mode`, `redirect_token_v2`) for burn-in telemetry before blocking cutover (`L#52`).
5. Only after `12/12` canary checks pass and `@danieljweaver-controller` approves `DOOR-06` and `R-04` (`OnboardingDecision.allowed=True`), plan/apply `enable_edge_cutover=true`.
