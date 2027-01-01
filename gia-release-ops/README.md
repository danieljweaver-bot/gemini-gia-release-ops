# GIA Release Ops (`gia-release-ops` v1.1.0)

Workspace plugin packaging staged Cloud Run cutovers, reversible Cloud SQL PostgreSQL `18.6` migration gates, 12-check OWASP Top 10 `2025` canary smoke verification, Two-Account `.gh-gemini.ps1` release promotion, Mixed-Door partner MCP governance, zero-egress SecOps Cockpit MCP App tooling, iOS Mobile Remote locks, Starter Tier production firewalls, and 9-hook `google.antigravity` SDK audit harnesses.

## Bundled Components

| Category | Relative Path | Purpose |
|---|---|---|
| Manifest | `gia-release-ops/plugin.json` | Plugin metadata (`v1.1.0`) and suggested release-readiness prompts. |
| Rule | `gia-release-ops/rules/AGENTS.md` | Always-on plugin token efficiency (`A6`), Mixed-Door MCP governance (`INV-01`), and `DOOR-03..07` gates. |
| Agent | `gia-release-ops/agents/secops-soak-auditor.md` | Read-only (`read_file`, `search_web`) CLI and subagent SecOps Sentinel soak and `DOOR-07a/07b` auditor (`BUILD-04`). |
| Agent | `gia-release-ops/agents/hcit-rls-auditor.md` | Read-only (`read_file`, `search_web`) CLI and subagent PostgreSQL `18.6` `FORCE RLS` and HCIT compliance auditor (`BUILD-04`). |
| Skill | `gia-release-ops/skills/gcp-org-and-cloudhub-onboarding/SKILL.md` | `0.00 USD` Cloud Identity Free Org onboarding, Gmail IAP org-policy pre-clearance, SCC Standard V2, and App Hub wiring. |
| Skill | `gia-release-ops/skills/ios-remote-and-cockpit/SKILL.md` | Zero-egress SecOps Cockpit MCP App, iOS read-only remote lock, `agy agentview`, and Starter Tier firewall (`BUILD-01..03`). |
| Skill | `gia-release-ops/skills/partner-mcp-mixed-door/SKILL.md` | Two-phase Mixed-Door STRIDE evaluation and Leader-gated credential binding for partner MCP plugins. |
| Skill | `gia-release-ops/skills/staged-cutover-and-canary/SKILL.md` | Staged Cloud Run deployment, zero-disk Secret Manager ingest, Cloud SQL `18.6` migration, and 12-check canary gates. |
| Skill | `gia-release-ops/skills/two-account-pr-release/SKILL.md` | Two-Account GitHub PR readiness, `run list` pre-PR CI verification (`L#33`), and `.gh-gemini.ps1` merge workflow. |
| Skill | `gia-release-ops/skills/viewer-seat-lifecycle/SKILL.md` | Single-email user seat provisioning, tier changes, and Passkey MFA resets with `FORCE RLS` synchronization. |
| Runtime | `gia-release-ops/scripts/ops_cockpit_data.py` | Read-only `?mode=ro` cross-repo SQLite blackboard aggregator and `-DryRun` rollback command builder (`BUILD-01`). |
| Runtime | `gia-release-ops/scripts/ops_cockpit_mcp_server.py` | Zero-egress `SEP-1865` stdio JSON-RPC `2.0` MCP App server (`ui://gia-ops-cockpit/app.html`, `connectDomains: []`). |
| Runtime | `gia-release-ops/scripts/ops_cockpit_ui.html` | Strict-CSP WCAG `2.2` AAA (`>= 16px` presbyopia floor) interactive SecOps and Release Cockpit UI bundle. |
| Runtime | `gia-release-ops/scripts/shell_lexer.py` | Linear-time `O(n)` shell command tokenizer and cross-OS recursive wrapper unwrapper (`-EncodedCommand` fail-closed). |
| Runtime | `gia-release-ops/scripts/starter_tier_firewall.py` | Blocks GCP Express Starter Tier and Firebase shadow deploys on GIA and SecOps Sentinel (`BUILD-03`). |
| Runtime | `gia-release-ops/scripts/mobile_and_starter_guard.py` | Fail-closed `PreToolUse` hook enforcing iOS read-only remote lock (`BUILD-02`) and Starter Tier firewall (`BUILD-03`). |
| Runtime | `gia-release-ops/scripts/sdk_scrub_and_budget.py` | `L#40/L#60` ISO-FX-safe `INV-01` scrubber and thread-safe `RLock` `VertexAuditBudgetMeter` (`BUILD-04`). |
| Runtime | `gia-release-ops/scripts/sdk_path_guard.py` | Cross-OS `workspace_only()` path and `file://` authority validator with `search_web` `INV-01` egress blocking. |
| Runtime | `gia-release-ops/scripts/sdk_hook_adapters.py` | Ten async `@hooks.<phase>` `google.antigravity` SDK lifecycle adapters returning typed `HookResult` and `StopHookResult` objects. |
| Runtime | `gia-release-ops/scripts/sdk_security_harness.py` | Headless 9-hook + `stop` `LocalAgentConfig` builder and cumulative delta token meter (`BUILD-04`). |
