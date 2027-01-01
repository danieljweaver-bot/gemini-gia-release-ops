---
name: ios-remote-and-cockpit
description: Operate the zero-egress GIA SecOps and Release Cockpit MCP App, scheduled Sentinel sidecar checks, iOS Mobile read-only lock, Starter Tier firewall, and 9-hook google.antigravity SDK security harnesses.
---

# iOS Remote Control, SecOps Cockpit, and Starter Tier Firewall

Activate this skill when opening the **SecOps & Release Cockpit** MCP App, pairing or locking **Antigravity on iOS** (`Remote Control`), running `agy agentview`, or deploying synthetic UX previews (`crucible-sandbox`).

## 1. Zero-Egress SecOps & Release Cockpit (`BUILD-01`)
- **Surfaces**: Open **SecOps & Release Cockpit** from the side-pane `+` menu (`aux_pane`), the left sidebar under **Plugins** (`global`), or in chat via `open_secops_cockpit`.
- **Zero Egress (`SEP-1865`)**: Renders `ui://gia-ops-cockpit/app.html` inside an origin-isolated sandboxed iframe (`default-src 'none'`, `connectDomains: []`) reading local `team/state.db` files via SQLite `?mode=ro`.
- **Dry-Run Only**: Emergency controls emit `scripts/Invoke-SentinelEmergencyControls.ps1 -Mode <Mode> -DryRun` previews only; `-Execute` is never exposed in the UI.
- **Navigation & Compaction Re-Render**: `SEP-1865` MCP Apps do not appear in `GetSidecars` and never use `sidecar://` pills. Re-invoke `open_secops_cockpit` at turn end after context compaction or PR/queue merges to render a live card; verify scheduled sidecars (`morning-sentinel-soak-audit`) strictly via read-only `GetSidecars`/`GetSidecarLogs` RPCs plus `<automation-card>` (never edit `config.json`). When production web UI is frozen behind a soak gate, export a user-facing `.html` artifact preview.

## 2. iOS Mobile Remote Control Policy (`BUILD-02`)
- **Ratified Rule**: **Read, Comment & Queue-Ruling Only; Zero Mobile Destructive Shell**.
- **Pre-Away Latch**: Before stepping away from your Windows desk with iOS Remote Control paired, enable the workstation mobile latch:
  ```powershell
  Set-Content -Path "c:\Antigravity.Development\MOBILE_READONLY_LOCK" -Value "ios-active" -Encoding UTF8
  ```
- **What Remains Allowed While Locked**: Reading files, viewing diffs, adding Markdown notes under `team/*.md` (excluding `INTENT.md` and `doors.json`), running `-DryRun` Sentinel checks, and recording rulings via `blackboard.py resolve-ask`.
- **What Is Hard-Blocked (`PreToolUse`)**: Reading `.gemini/secrets/*` or `.endorctl`, `-Execute` rollbacks, `.gh-gemini.ps1` PR merges, mutating `git` (`push`, `merge`, `reset`), mutating `gcloud`/`terraform`, and source edits.
- **Desktop Unlock**: Remove the latch when back at your workstation:
  ```powershell
  Remove-Item -Path "c:\Antigravity.Development\MOBILE_READONLY_LOCK" -ErrorAction SilentlyContinue
  ```
- **CLI Triage (`agy agentview`)**: Run `agy server start` and `agy agentview --needs-you` for zero-quota `Space` previews across parallel lanes.

## 3. Starter Tier `.cloud.run` Production Firewall (`BUILD-03`)
- **Permitted (`0 USD` Synthetic UX Fast-Lane)**: Use Antigravity Apps or Starter Tier `.cloud.run` (`<=10` free apps) exclusively for `100%` fake-data UX sandboxes such as `crucible-sandbox` to verify iPhone 17 touch and `100%/115%/130%` Comfort Zoom.
- **Prohibited (`PreToolUse` Blocked)**: `mobile_and_starter_guard.py` denies `firebase deploy`, `gcloud alpha onboarding express`, and Starter Tier `gcloud ... run deploy --no-build / --run-upload` whenever targeting `gemini-investment-advisor` or `gia-secops-sentinel`.

## 4. Headless `google.antigravity` 9-Hook + `stop` SDK & Cross-OS Path Guards (`BUILD-04`)
- **Live SDK Signatures**: Implement all 10 `@hooks.<phase>` adapters as `async def` coroutines returning `HookResult(allow=bool)`, `QuestionHookResult(responses=[])`, or `StopHookResult` (non-empty `reason` required on `StopDecision.CONTINUE`). Meter Vertex USD/thinking tokens via `agent.total_usage` deltas (never `post_turn(str)`), and include `"finish"` (`BuiltinTools.FINISH`) in read-only tool allowlists.
- **Cross-OS Path & Test Hygiene**: Normalize `seg.replace("\\", "/")` before `Path(...).stem.lower()` across all tokenizers/wrappers (`shell_lexer.py`, `starter_tier_firewall.py`), restrict Windows `file://` drive authorities to exact 2-char `len(parsed.netloc) == 2`, assert non-negative (`>= 0`) live blackboard counters in unit tests, and avoid calling `Path()` while `patch("...os.name", "posix")` is active on Windows Python `3.13+`.
