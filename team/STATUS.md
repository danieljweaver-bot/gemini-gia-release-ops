# Team Operational Status

| Metric | Value |
|---|---|
| Total Recorded Lanes | 29 |
| Total Gate Critiques | 47 |
| Open One-Way Escalations | 0 |
| Blocked One-Way Attempts | 0 |
| Open AAR Lessons | 0 |
| Coordinator Token Share | 0.0% (0 / 0) |

## Recent Specialist Lanes

| ID | Unit | Slice | Role | Tier | Status | Summary |
|---|---|---|---|---|---|---|
| 29 | U-LEARN | S1-LEARN | `learning-curator` | `flash` | COMPLETED | Promoted 5 approved /learn lessons across hybrid-chief-of-staff.md, ios-remote-and-cockpit/SKILL.md, and two-account-pr-release/SKILL.md with monotonic regression test (18/18 tests OK). |
| 28 | U-CLOSEOUT | S1-DOCS | `tech-writer` | `flash` | COMPLETED | Authored Diataxis v1.1.0 reference/runbook docs/00-README-HANDOFF.md, series closeout & 2027-01-12 soak handoff ledger docs/01-antigravity-blog-build-series-closeout.md, synced READMEs to v1.1.0, and recorded U-CLOSEOUT-aar.md. |
| 27 | U-POLISH | S4B-ROTATE | `security-engineer` | `flash` | COMPLETED | Remediated BF-U-POLISH-01 & 03 + Nits 1..2: 0-semicolon AST TokenKind::Semi enforcement across Initialize-GiaReleaseOpsGit.ps1 (95 eff LOC) and Rotate-GeminiAgentsPat.ps1 (39 eff LOC), least-privilege contents:read ci.yml, and synced U-POLISH-aar.md. |
| 26 | U-POLISH | S2B-LEXER | `security-engineer` | `flash` | COMPLETED | Remediated BF-U-POLISH-02: normalized Windows backslash binary stems in shell_lexer.py _strip_prefixes and unwrap_segments (83 eff LOC) with full-path powershell.exe and npx.cmd tests. |
| 25 | U-POLISH | S4-GIT-INIT | `release-ops` | `flash` | COMPLETED | Added Invoke-CheckedGit 0 verification across git config and remote mutations in Initialize-GiaReleaseOpsGit.ps1 (96 eff LOC); 17/17 tests OK. |
| 24 | U-POLISH | S3-SDK-GUARD | `security-engineer` | `flash` | COMPLETED | Restricted Windows file:// authority drive fallback in sdk_path_guard.py (83 eff LOC) to exact 2-char drive tokens so file://a:8080/... fails closed. |
| 23 | U-POLISH | S2-FIREWALL | `security-engineer` | `flash` | COMPLETED | Normalized Windows backslash binary stems in starter_tier_firewall.py (26 eff LOC), added POSIX check_ios_mobile_lock drive test, and relaxed live open_escalations >= 0 invariant. |
| 22 | U-POLISH | S1-GOV | `devops` | `flash` | COMPLETED | Expanded CODEOWNERS to plugin.json, rules/AGENTS.md, and scripts/ and pinned Python 3.13 via actions/setup-python@v5 in ci.yml (39 eff LOC). |
| 21 | U-ONBOARD | S2B-POSIX-SDK | `security-engineer` | `flash` | COMPLETED | Hardened sdk_path_guard.py against foreign UNC file:// authorities and Windows drive-letter URIs/paths on POSIX hosts, verified with os.name=posix unit tests. |
| 20 | U-ONBOARD | S2A-POSIX-MOBILE | `security-engineer` | `flash` | COMPLETED | Normalized Windows backslashes and blocked Windows drive paths on POSIX hosts in mobile_and_starter_guard.py so Linux CI and cross-OS payloads resolve identically. |
| 19 | U-ONBOARD | S1C-ONBOARD-PR | `release-ops` | `flash` | COMPLETED | Remediated BF-ONBOARD-04,07 and Nits 3..5: single-carrier Complete-GiaReleaseOpsOnboarding.ps1 enforcing pre-push open-PR and APPROVED checks (L#33, L#64), run list CI gate, and v1.1.0 PR metadata. |
| 18 | U-ONBOARD | S1B-GIT-INIT | `release-ops` | `flash` | COMPLETED | Remediated BF-ONBOARD-03,05,06,07: extracted single-carrier Initialize-GiaReleaseOpsGit.ps1 with ProcessStartInfo git config, quoted CredHelper, strict branches JSON + ancestor check on baseline main, and fail-closed active Protect main ruleset verification. |
| 17 | U-ONBOARD | S1A-PAT-ROTATE | `security-engineer` | `flash` | COMPLETED | Remediated BF-ONBOARD-01,02,08: fail-closed protocol/host/path in .git-cred-gemini.ps1 and atomic 40..256-char ASCII BSTR validation + try/finally clipboard wipe in Rotate-GeminiAgentsPat.ps1. |
| 16 | U-ONBOARD | S1-ONBOARD | `release-ops` | `flash` | COMPLETED | Prepared Protect main ruleset JSON matching gemini-agent-team 28349414, L#37 DPAPI PAT rotation helper, and idempotent Complete-GiaReleaseOpsOnboarding.ps1 (85 eff LOC); 17/17 tests OK. |
| 15 | U-SESS2 | S2G-REMEDIATE-SDK | `security-engineer` | `flash` | COMPLETED | Remediated BF-SESS2-10 via single-carrier sdk_hook_adapters.py (68 LOC) and sdk_security_harness.py (76 LOC): policy.workspace_only([workspace_root]), 10 async @hooks.<phase> adapters returning HookResult/QuestionHookResult/StopHookResult, fail-closed ToolCall/StopArgs unpacking, decoupled string-only post_turn + cumulative record_total_usage delta metering, and BuiltinTools.FINISH allowlist; 15/15 tests OK |
| 14 | U-SESS2 | S2F-REMEDIATE | `security-engineer` | `flash` | COMPLETED | Remediated BF-SESS2-03..05 and Nit 2 across single-carrier slices sdk_scrub_and_budget.py (71 LOC), sdk_path_guard.py (74 LOC), and sdk_security_harness.py (77 LOC): urlparse+url2pathname file:// guard, recursive list/dict args, search_web INV-01 egress block, truncated PEM/dollars/ya29/github_pat/case-insensitive billing scrub, NaN/bool meter checks, real LocalAgentConfig instantiation, and on_session_end buffer clear; 15/15 tests OK |
| 13 | U-SESS2 | S2C | `security-engineer` | `flash` | COMPLETED | Authored read-only CLI plugin auditors secops-soak-auditor and hcit-rls-auditor |
| 12 | U-SESS2 | S2B | `security-engineer` | `flash` | COMPLETED | Built headless 9-hook + stop google.antigravity security policy harness |
| 11 | U-SESS2 | S2A | `security-engineer` | `flash` | COMPLETED | Built L#40/L#60 ISO FX-safe INV-01 scrubber and RLock VertexAuditBudgetMeter |
| 10 | U-SESS2 | G1-SEC | `security-engineer` | `flash` | COMPLETED | Authored Gate 1 STRIDE, OWASP LLM01..10, ASI01..10, and INV-01 threat model for BUILD-04 (9-hook SDK harnesses, VertexAuditBudgetMeter, read-only CLI auditors) and BUILD-05 (Clean-Room Referee, Zero-Facade Gate, Aletheia/Neon falsifier); static_gate.py --skip-tests PASS. |
| 9 | U-SESS1 | S1F-REMEDIATE | `security-engineer` | `flash` | COMPLETED | Remediated BF-U-SESS1-01..05 and all 3 nits (aar_lessons query, shell_lexer wrapper/redirection/EncodedCommand guard, Path.resolve team/*.md boundary, Starter Tier env/express checks, and UI ev.source/320px/3px focus) |
| 8 | U-SESS1 | S1E | `tech-writer` | `flash` | COMPLETED | Authored iOS Remote Control, Cockpit MCP App, and Starter Tier firewall skill |
| 7 | U-SESS1 | S1D2 | `security-engineer` | `flash` | COMPLETED | Built fail-closed BUILD-02 iOS Mobile Remote Control PreToolUse lock |
| 6 | U-SESS1 | S1D1 | `security-engineer` | `flash` | COMPLETED | Built O(n) shell tokenizer and BUILD-03 Starter Tier production firewall |
| 5 | U-SESS1 | S1C | `builder-frontend` | `flash` | COMPLETED | Built WCAG 2.2 AAA strict-CSP SEP-1865 SecOps and Release Cockpit UI |

## Recent Gate Verdicts

| ID | Unit | Slice | Gate | Reviewer | Verdict | Failed Checks |
|---|---|---|---|---|---|---|
| 47 | U-LEARN | S1-LEARN | G4 | `red-gm` | **PASS** | None |
| 46 | U-LEARN | S1-LEARN | G3 | `static_gate` | **PASS** | None |
| 45 | U-CLOSEOUT | S1-DOCS | G4 | `red-gm` | **PASS** | None |
| 44 | U-CLOSEOUT | S1-DOCS | G3 | `static_gate` | **PASS** | None |
| 43 | U-POLISH | S4B-ROTATE | G4 | `red-gm` | **PASS** | None |
| 42 | U-POLISH | S4-GIT-INIT | G4 | `red-gm` | **PASS** | None |
| 41 | U-POLISH | S3-SDK-GUARD | G4 | `red-gm` | **PASS** | None |
| 40 | U-POLISH | S2B-LEXER | G4 | `red-gm` | **PASS** | None |
| 39 | U-POLISH | S2-FIREWALL | G4 | `red-gm` | **PASS** | None |
| 38 | U-POLISH | S1-GOV | G4 | `red-gm` | **PASS** | None |
| 37 | U-POLISH | S4B-ROTATE | G3 | `static_gate` | **PASS** | None |
| 36 | U-POLISH | S2B-LEXER | G3 | `static_gate` | **PASS** | None |
| 35 | U-POLISH | ALL | G4 | `red-gm` | **FAIL** | Functional,Stable,Usable,Secure,Interoperable,Within budget |
| 34 | U-POLISH | S4-GIT-INIT | G3 | `static_gate` | **PASS** | None |
| 33 | U-POLISH | S3-SDK-GUARD | G3 | `static_gate` | **PASS** | None |
| 32 | U-POLISH | S2-FIREWALL | G3 | `static_gate` | **PASS** | None |
| 31 | U-POLISH | S1-GOV | G3 | `static_gate` | **PASS** | None |
| 30 | U-ONBOARD | S2B-POSIX-SDK | G4 | `red-gm` | **PASS** | None |
| 29 | U-ONBOARD | S2A-POSIX-MOBILE | G4 | `red-gm` | **PASS** | None |
| 28 | U-ONBOARD | S2B-POSIX-SDK | G3 | `static_gate` | **PASS** | None |
| 27 | U-ONBOARD | S2A-POSIX-MOBILE | G3 | `static_gate` | **PASS** | None |
| 26 | U-ONBOARD | S1C-ONBOARD-PR | G4 | `red-gm` | **PASS** | None |
| 25 | U-ONBOARD | S1B-GIT-INIT | G4 | `red-gm` | **PASS** | None |
| 24 | U-ONBOARD | S1A-PAT-ROTATE | G4 | `red-gm` | **PASS** | None |
| 23 | U-ONBOARD | S1C-ONBOARD-PR | G3 | `static_gate` | **PASS** | None |
