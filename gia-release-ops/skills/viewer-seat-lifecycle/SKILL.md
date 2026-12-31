---
name: viewer-seat-lifecycle
description: Provision, deprovision, promote, demote, suspend, resume, inspect, or reset Passkey MFA credentials for Gemini Investment Advisor users from a single email address via scripts/manage_viewer_seat.py with dry-run previews, IAP-first Cloud SQL FORCE RLS synchronization, 403 isolation probes, and zero-egress onboarding cards.
---

# Single-Email Viewer & Tester Seat Lifecycle (`viewer-seat-lifecycle`)

Use this skill whenever Leader Daniel Weaver (`@danieljweaver-controller`, `danieljweaver@gmail.com`) passes an email address to onboard, revoke, promote, demote, suspend, resume, inspect, or reset FIDO2 Passkey MFA for a user on `https://advisor.weaveradvisor.com` (`C:\Antigravity.Development\gemini-investment-advisor`).

## 1. Four-Tier Capability Lattice & Mandatory Passkey MFA Invariants
- `owner` (`danieljweaver@gmail.com`, permanently immutable `OWNER_SEAT_IMMUTABLE`): scopes `{"viewer", "vault_owner", "admin", "owner"}`. Primary `FORCE RLS` Vault + exclusive authority over `POST /api/v1/admin/allowlist` and `POST /api/v1/admin/model-routes` (gated by `300s` Passkey step-up freshness).
- `co_admin` (`--tier co_admin`): scopes `{"viewer", "vault_owner", "admin"}`. Isolated `FORCE RLS` Sandbox Vault + `/admin` Sentinel, `27` Parameters, and Jobs; read-only (`403 OWNER_SCOPE_REQUIRED`) on Users and Model Routes.
- `vault_tester` (`--tier vault_tester`): scopes `{"viewer", "vault_owner"}`. Workspaces `01..05` read-only + own isolated `FORCE RLS` Sandbox Vault (`06 Vault`); `403` on `07 Admin`.
- `viewer` (`--tier viewer`, default): scopes `{"viewer"}`. Workspaces `01..05` read-only + `/mcp/v1`; `403` on `06 Vault` and `07 Admin`.
- **Mandatory Passkey MFA**: Every active seat starts in `frozenset({"mfa_pending"})` (`<= 900s` TTL) after Google Cloud IAP sign-in and must enroll or verify a FIDO2 WebAuthn Passkey (`12h` / `43200s` post-MFA TTL) before any `/api/v1/*` workspace, vault, MCP, or admin data hydrates.
- **Capacity & `R-04` Guard**: Maximum `10` total seats (`1` Owner + `0..9` non-Owner seats across `viewer`, `vault_tester`, and `co_admin`). Multi-seat access requires `--feed-mode sovereign_sec_derived_only` unless `--tiingo-tier internal_team_499`.

## 2. Two-Step Single-Email Execution Protocol (Dry-Run First, Execute After Confirmation)

Supported `--action` values (`LIFECYCLE_ACTIONS`):
`provision`, `deprovision`, `promote`, `demote`, `suspend`, `resume`, `reset-passkeys`, `status`

Supported `--tier` values (`LIFECYCLE_TIERS`):
`viewer` (default), `vault_tester`, `co_admin`

### Step 1: Run Zero-Side-Effect Dry-Run Preview (`--dry-run` is the CLI default)
Run inside `C:\Antigravity.Development\gemini-investment-advisor`:
```powershell
& "C:\Antigravity.Development\gemini-investment-advisor\.venv\Scripts\python.exe" `
    "C:\Antigravity.Development\gemini-investment-advisor\scripts\manage_viewer_seat.py" `
    --action provision `
    --email "<target-user@example.com>" `
    --tier viewer `
    --dry-run
```
- Confirm exit code `0`, `"allowed":true`, `"dry_run":true`, `"reason_code":"DRY_RUN_READY"`, and planned `steps` (`IAP:plan_*` -> `SQL:plan_*` -> `Vault:plan_*` -> `IsolationProbe:plan_verify_403`).
- Present the planned action, target tier, and stage plan to Leader Daniel Weaver and request confirmation before running `--execute` when mutating live Cloud IAP / Cloud SQL state.

### Step 2: Execute Live IAP-First Transition (`--execute`)
Ensure live Cloud SQL connectivity (`DATABASE_URL` or Cloud SQL Auth Proxy `PGHOST`/`PGPORT`/`PGUSER`) and `IAP_EXPECTED_AUDIENCE` (`/projects/1085362188375/global/backendServices/<BACKEND_ID>`) are exported in the execution environment without printing secrets, then run:
```powershell
& "C:\Antigravity.Development\gemini-investment-advisor\.venv\Scripts\python.exe" `
    "C:\Antigravity.Development\gemini-investment-advisor\scripts\manage_viewer_seat.py" `
    --action provision `
    --email "<target-user@example.com>" `
    --tier viewer `
    --execute
```
- **IAP-First Ordering Guarantee**: `execute_seat_lifecycle` updates Google Cloud IAP (`advisor-edge-backend`) **before** writing or deleting Cloud SQL `users_allowlist` or `user_vaults` rows. If IAP sync fails (`409`/`412` optimistic `etag` conflict or IAM denial), SQL and sandbox vault data remain untouched.
- **Post-Mutation Verification**: Confirm exit code `0`, `"allowed":true`, `"iap_synced":true`, `"sql_persisted":true`, `"isolation_verified":true`, and `"reason_code":"LIFECYCLE_APPLIED"`.
- **Zero-Egress Onboarding Card**: On `provision`, `promote`, or `resume`, copy the returned `onboarding_card` (`email`, `tier`, `origin`, `mfa_required: true`, `feed_mode`) into your reply so the Leader can share sign-in and first-login Passkey MFA instructions directly (`0` SMTP or third-party egress).

## 3. Prerequisite & Leaf-Validated `gcloud iap web` Emergency Fallback

1. **One-Time `DOOR-06` OAuth Audience Prerequisite**: Before external non-workspace Google accounts can pass Google Cloud IAP, confirm in GCP Console (`APIs & Services -> OAuth consent screen -> Audience`) that client `1085362188375-aqv00l30g1ss111obuvg9g5r27lc3b4d.apps.googleusercontent.com` (`openid`, `email`, `profile` scopes only) is set to `In production`.
2. **Leaf-Validated Emergency CLI Inspection / Recovery** (always validate via `gcloud help iap web <subcommand>` first):
   ```powershell
   gcloud iap web get-iam-policy `
       --project=gemini-investment-advisor `
       --resource-type=backend-services `
       --service=advisor-edge-backend `
       --format=json `
       --quiet

   gcloud iap web add-iam-policy-binding `
       --project=gemini-investment-advisor `
       --resource-type=backend-services `
       --service=advisor-edge-backend `
       --member="user:<target-user@example.com>" `
       --role="roles/iap.httpsResourceAccessor" `
       --quiet

   gcloud iap web remove-iam-policy-binding `
       --project=gemini-investment-advisor `
       --resource-type=backend-services `
       --service=advisor-edge-backend `
       --member="user:<target-user@example.com>" `
       --role="roles/iap.httpsResourceAccessor" `
       --condition=None `
       --quiet
   ```
   Never remove `user:danieljweaver@gmail.com` from `roles/iap.httpsResourceAccessor`.

## 4. One-Click `/admin` UI Provisioning & Gmail API Sender Hot-Swap (`v1.5.0`, Unit 21)

- **Browser Primary Path (`https://advisor.weaveradvisor.com/admin`)**: Sign in as Owner `danieljweaver@gmail.com` with `<=300s` Passkey step-up freshness and open `07 System > Users`. Enter optional `NAME`, `EMAIL`, and `TIER` (`Viewer`, `Vault Tester`, `Co-Admin`), then click `GRANT`. `advisor-api` updates Cloud IAP first, upserts Cloud SQL (`FORCE RLS` vault when applicable), and sends a `gmail.send` invite. Click per-row `INVITE` to resend or `COPY` to copy the onboarding card (`0` third-party SaaS egress).
- **Zero-Disk Gmail OAuth Setup & Sender Hot-Swap (`scripts/setup_invite_gmail_oauth.py`)**: Secret `projects/1085362188375/secrets/invite-gmail-oauth` grants `roles/secretmanager.secretAccessor` solely to `sa-advisor-api`. Rotate credentials to switch live mail from `danieljweaver@gmail.com` to `invites@weaveradvisor.com` within `300s` with zero code redeploy. Never bind GCP Org Super Admin `orgadmin@weaveradvisor.com` to mail credentials; preview with `--dry-run` before running `--execute`:
  ```powershell
  & "C:\Antigravity.Development\gemini-investment-advisor\.venv\Scripts\python.exe" `
      "C:\Antigravity.Development\gemini-investment-advisor\scripts\setup_invite_gmail_oauth.py" `
      --project-id gemini-investment-advisor `
      --client-id 1085362188375-aqv00l30g1ss111obuvg9g5r27lc3b4d.apps.googleusercontent.com `
      --sender-email invites@weaveradvisor.com `
      --dry-run
  ```
