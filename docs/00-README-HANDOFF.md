# `gia-release-ops` v1.1.0 Architecture Reference & Operator Handoff Runbook

**Framework:** Diataxis (Reference + How-To Runbook) | **Version:** `1.1.0` | **Last Verified:** `2027-01-01`

---

## 1. Architecture Reference (`BUILD-01` through `BUILD-04` & `U-ONBOARD`)

```mermaid
flowchart LR
  UI["SEP-1865 Cockpit UI (ops_cockpit_ui.html)"] --> MCP["Stdio MCP Server (ops_cockpit_mcp_server.py)"]
  MCP --> RO["Read-Only SQLite ?mode=ro & DryRun Preview (ops_cockpit_data.py)"]
  Hook["PreToolUse Hook (mobile_and_starter_guard.py)"] --> Lex["O(n) Cross-OS Unwrapper (shell_lexer.py)"]
  Hook --> FW["Starter Tier Firewall (starter_tier_firewall.py)"]
  SDK["9-Hook SDK Harness (sdk_security_harness.py)"] --> PG["URI & Egress Guard (sdk_path_guard.py)"]
  SDK --> SB["INV-01 Scrubber & RLock Meter (sdk_scrub_and_budget.py)"]
```

| Subsystem | Carrier Files | Security & Operational Invariants |
|---|---|---|
| **SecOps & Release Cockpit (`BUILD-01`)** | `gia-release-ops/scripts/ops_cockpit_data.py`, `gia-release-ops/scripts/ops_cockpit_mcp_server.py`, `gia-release-ops/scripts/ops_cockpit_ui.html` | Serves `ui://gia-ops-cockpit/app.html` (`aux_pane` and `global`) with `connectDomains: []`, strict parent-origin `postMessage` checks, `>= 16px` typography, and `-DryRun`-only rollback commands. |
| **iOS Mobile Lock & Cron Sidecar (`BUILD-02`)** | `gia-release-ops/scripts/mobile_and_starter_guard.py`, `gia-release-ops/skills/ios-remote-and-cockpit/SKILL.md` | Enforces `Read, Comment & Queue-Ruling Only; Zero Mobile Destructive Shell` when `AGY_REMOTE_CLIENT=ios` or `MOBILE_READONLY_LOCK` exists; pairs with weekday `07:00 America/Chicago` `morning-sentinel-soak-audit`. |
| **Starter Tier Firewall (`BUILD-03`)** | `gia-release-ops/scripts/shell_lexer.py`, `gia-release-ops/scripts/starter_tier_firewall.py` | Unwraps `KEY=VALUE`, `env`/`npx`, and nested `powershell`/`cmd`/`bash` wrappers in `O(n)` time across POSIX and Windows; blocks `--no-build`/`--run-upload`/Express deploys outside `crucible-sandbox`. |
| **9-Hook SDK Security Harness (`BUILD-04`)** | `gia-release-ops/scripts/sdk_scrub_and_budget.py`, `gia-release-ops/scripts/sdk_path_guard.py`, `gia-release-ops/scripts/sdk_hook_adapters.py`, `gia-release-ops/scripts/sdk_security_harness.py`, `gia-release-ops/agents/secops-soak-auditor.md`, `gia-release-ops/agents/hcit-rls-auditor.md` | Binds `policy.workspace_only()`, `confirm_run_command()`, 10 async `@hooks.<phase>` adapters, `<untrusted_evidence>` wrapping, ISO-FX-safe `INV-01` scrubbing (`USD/JPY` kept, dollar amounts redacted), and `RLock` USD budget caps. |
| **Two-Account Repo Onboarding (`U-ONBOARD`, `U-POLISH`)** | `scripts/protect-main-ruleset.json`, `scripts/Rotate-GeminiAgentsPat.ps1`, `scripts/Initialize-GiaReleaseOpsGit.ps1`, `scripts/Complete-GiaReleaseOpsOnboarding.ps1`, `CODEOWNERS`, `.github/workflows/ci.yml` | Mirrors `gemini-agent-team` ruleset `28349414` (`1` approving review, Code Owner review, `require_last_push_approval`, status checks `stage1_source_and_sbom` and `stage2_unit_and_integration_tests` on Python `3.13`). |

---

## 2. Operator How-To Runbooks

### 2.1 Opening the Live GIA SecOps & Release Cockpit UI
- **In Chat**: Invoke `gia-ops-cockpit_cockpit` tool `open_secops_cockpit` (modes: `LowerToShadow`, `PausePushTriggers`, `IsolateSentinelRoles`, `RollbackCrs422`, `RestoreVerify`).
- **In Antigravity Side Pane**: Click `+` in the top-right corner of the Auxiliary Pane and choose **`GIA SecOps & Release Cockpit`**.
- **Full-Page View**: Click **`GIA SecOps & Release Cockpit`** in Antigravity's left vertical sidebar.

### 2.2 Rotating the Isolated Bot Fine-Grained PAT (`L#37`)
Run `scripts/Rotate-GeminiAgentsPat.ps1` (`param([string]$SecretPath = "$HOME\.gemini\secrets\gemini-agents-pat.dpapi")`) in a standalone Windows PowerShell window:
```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Antigravity.Development\gia-release-ops-plugin\scripts\Rotate-GeminiAgentsPat.ps1"
```
- Validates `40..256` printable ASCII characters via UTF-16LE `Marshal::ReadInt16`, writes atomically via temp file, zeroes `BSTR` memory, and wipes the clipboard via `cmd /c "echo off | clip"`.

### 2.3 Executing Two-Account PR Promotion (`integration -> main`)
Run `scripts/Complete-GiaReleaseOpsOnboarding.ps1` (`param($Repo, $ControllerLogin, $RepoRoot, $GhWrapper, $CredHelper, $PrTitle, $PrBody, $CiTimeoutSeconds, [switch]$DryRun)`):
```powershell
powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass `
  -File "C:\Antigravity.Development\gia-release-ops-plugin\scripts\Complete-GiaReleaseOpsOnboarding.ps1" `
  -PrTitle "feat: concise release title" `
  -PrBody "Verified Gate 3 and Red GM Gate 4 PASS summary."
```
- Checks `pr list --state open` and `pr view` before pushing `integration` (`L#33, L#64`), verifies active `Protect main` ruleset, waits for green `integration` `push` CI via `.gh-gemini.ps1 run list`, and requests `@danieljweaver-controller` review.

### 2.4 Running the Hermetic Verification Suite (`18` Tests across `6` Suites)
```powershell
Set-Location "C:\Antigravity.Development\gia-release-ops-plugin"
python -m unittest discover -s tests -v
```
- Covers `test_ops_cockpit_data.py` (`2`), `test_ops_cockpit_mcp_server.py` (`4`), `test_ops_cockpit_ui.py` (`2`), `test_mobile_and_starter_guard.py` (`2`), `test_sdk_security_harness.py` (`5`), and `test_repo_onboarding_contract.py` (`3`, including real PowerShell `Language.Parser::ParseFile`, `0` `TokenKind::Semi` AST checks, and `/learn` skill contract guards).
