# Standing Release Operations & Plugin Governance Rules (`gia-release-ops` v1.0.0)

## 1. Plugin Stack & Token Efficiency Posture (`Within budget`, `Secure`, `A6`)
- Default to official Two-Way bundles (`google-cloud-developer`, `data-agent-kit-plugin`, `gemini-api`, `google-antigravity-sdk`, `chrome-devtools-plugin`, `modern-web-guidance-plugin`) with `0 USD` SaaS cost and zero third-party egress.
- Route GCP infrastructure, observability, and architecture tasks on demand through `finding-google-skills` (`cloud-run-basics`, `cloud-sql-basics`, `cloud-logging-*`, `cloud-monitoring-*`, `google-cloud-waf-*`, `agent-platform-*`).
- Keep non-GCP cloud bundles (such as `cloudflare`) disabled during Gemini Investment Advisor sprints to protect `A6` (`<15%` coordinator token overhead).

## 2. Mixed-Door Governance for External Partner MCP Servers
- Classify external partner MCP plugins (`Arize AX`, `SonarQube`, `Endor Labs Agent Kit`, `Context7`, and third-party SaaS MCPs) as **Mixed Doors** (`partner-mcp-mixed-door` skill):
  1. **Reversible Preparation (`Two-Way`)**: Inspect documentation, tool schemas, and cost tiers locally; author `team/lanes/<unit>/threat-model.md` (`security-engineer` STRIDE review).
  2. **Irreversible Binding (`One-Way`)**: Halt before binding API tokens, repo credentials, or live trace exporters. Enqueue a four-part escalation in `team/queue.md` and require `@danieljweaver-controller` `APPROVED` ruling in `team/decisions.md`.
- Enforce `INV-01`: `D3` private portfolio vault rows, `CapabilityToken` secrets, and user identifiers never egress to external SaaS MCP endpoints.

## 3. Staged Cloud Run, Cloud SQL 18.6, and Canary Gates (`DOOR-03..07`)
- Validate every `gcloud` leaf subcommand via `gcloud help <leaf_command>` prior to proposing or executing cloud commands.
- Upload Secret Manager versions exclusively via zero-disk stdin (`scripts/render_secret_ingest_commands.py` + `--data-file=-`); never write plaintext secrets to disk or shell history.
- Run `verify_all_migrations_offline()`, `verify_db_role_safety` (`rolsuper=false`, `rolbypassrls=false`), and `upgrade_to_head(..., dry_run=True)` before any `DOOR-05` Cloud SQL PostgreSQL `18.6` migration to `0005_vault_surfaces`.
- Require `12/12` `run_canary_smoke_suite` checks (`C01..C12`, `rollback_recommended=False`) and `evaluate_release_readiness` verification before `DOOR-06` WAF cutover or `DOOR-07` `main` promotion.
- Execute GitHub PR checks (`run list`, never `pr checks`) and merges on `gemini-*` repositories exclusively via `C:\Antigravity.Development\.gh-gemini.ps1` after `@danieljweaver-controller` approval.
