# GIA Release Ops (`gia-release-ops` v1.0.0)

Workspace plugin packaging staged Cloud Run deployment, reversible Cloud SQL PostgreSQL `18.6` migration verification, 12-check OWASP Top 10 `2025` canary smoke gates, two-account `.gh-gemini.ps1` release promotion, and Mixed-Door partner MCP governance for Gemini Investment Advisor and Gemini Agent Team.

## Bundled Components
- `rules/AGENTS.md`: Always-on release guardrails, dynamic GCP skill routing, and Mixed-Door partner MCP governance.
- `skills/staged-cutover-and-canary/SKILL.md`: Six-stage Cloud Run, Secret Manager, Cloud SQL `18.6`, and 12-check canary runbook.
- `skills/two-account-pr-release/SKILL.md`: Two-account GitHub release verification and merge workflow via `.gh-gemini.ps1`.
- `skills/partner-mcp-mixed-door/SKILL.md`: Two-phase Mixed-Door threat review before connecting external partner MCP servers.
- `skills/viewer-seat-lifecycle/SKILL.md`: Single-email user seat provisioning, deprovisioning, tier transitions, and Passkey MFA resets via `scripts/manage_viewer_seat.py`.
