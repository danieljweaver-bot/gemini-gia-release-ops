---
name: partner-mcp-mixed-door
description: Govern external partner MCP plugins (Arize AX, SonarQube, Endor Labs Agent Kit, Context7, Sentry, and third-party SaaS MCPs) as Mixed Doors by splitting reversible local evaluation and STRIDE threat modeling from Leader-gated credential binding and data egress.
---

# Mixed-Door Governance for Partner MCP Plugins

Activate this skill whenever evaluating, installing, or connecting a third-party Marketplace MCP plugin (`antigravity-plugins-partners/*`) such as **Arize AX**, **SonarQube**, **Endor Labs Agent Kit**, **Context7**, or **Sentry**.

## Phase 1: Reversible Preparation (`Two-Way Door` - Autonomous)
Execute these steps locally before enabling any external credential or network exporter:
1. **Scope & Redundancy Check**: Verify that neither an installed official Google plugin (`google-cloud-developer`, `data-agent-kit-plugin`, `gemini-api`, `google-antigravity-sdk`, `chrome-devtools-plugin`, `modern-web-guidance-plugin`) nor `finding-google-skills` already covers the capability at `0 USD`.
2. **STRIDE Threat Model (`security-engineer`)**: Draft `team/lanes/<unit>/threat-model.md` auditing:
   - **Data Egress Surface**: Exact prompts, source files, OpenTelemetry spans, or dependency manifests transmitted off-workstation.
   - **Standing Invariant `INV-01`**: Hard guarantee that `D3` portfolio vault holdings, `CapabilityToken` secrets, Secret Manager payloads, and viewer PII cannot enter MCP tool arguments or trace attributes.
   - **Credential Least Privilege**: Read-only or project-scoped token boundaries, rotation path, and storage isolation.
   - **Budget & Token Overhead**: Monthly SaaS spend impact against the `150.00 USD/mo` platform cap (`Within budget`) and MCP tool-schema impact on `A6` (`<15%` coordinator overhead).

## Phase 2: Irreversible Binding (`One-Way Door` - Leader Ruling Required)
Before connecting external API keys, OAuth accounts, or CI/CD webhooks:
1. Enqueue a four-part escalation in `team/queue.md` via `blackboard.py`:
   ```powershell
   python "c:\Antigravity.Development\agent-team-plugin\agent-team\scripts\blackboard.py" --repo . enqueue-ask `
       --unit <UNIT_ID> `
       --bad-news "<Egress scope, monthly SaaS cost, and token blast radius>" `
       --door "mixed (Phase 1 threat model complete; Phase 2 external token & egress binding gated)" `
       --ask "Approve binding scoped <Plugin Name> credentials under <threat-model path> by <date>" `
       --pick "<Single concrete recommendation with one-sentence rationale>"
   ```
2. Halt credential binding until `@danieljweaver-controller` records `APPROVED` in `team/decisions.md` via `resolve-ask`.
