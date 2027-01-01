# Gate 1 Security & Mixed-Door STRIDE Threat Model: Unit `U-SESS1`

| Field | Value |
|---|---|
| Unit ID | `U-SESS1` |
| Repository | `gia-release-ops-plugin` (`feat/u-sess1-ops-cockpit`) |
| Author Role | `security-engineer` |
| Standards | STRIDE, `NIST SP 800-218A`, `OWASP Web 2025`, `OWASP LLM01..10`, `OWASP ASI01..10`, `INV-01` |
| Gate Status | Gate 1 Security & Mixed-Door Assessment (Phase 1 Two-Way Prep Complete; Phase 2 Gated) |

## Part A: Endor Labs Agent Kit (`v2.2.4-agy.93b1310c`) Phase 1 Mixed-Door Assessment

### A.1 Scope & Redundancy vs. Offline Wheel Gate

| Capability Area | Existing Local Control | Endor Labs Agent Kit (`v2.2.4-agy.93b1310c`) | Phase 1 Verdict |
|---|---|---|---|
| Python wheel & hash verification | `verify_cp315_wheels.py` (`--only-binary :all: --require-hashes`) | `dependency-reviewer` & `sca-remediation` (`endorctl`) | Redundant for offline pip/uv pin enforcement |
| Forbidden broker/scraper blocklist | `FORBIDDEN_PACKAGES` AST/TOML check (`0 USD`, offline) | Tenant policy checks via Endor SaaS API | Local gate remains authoritative offline |
| CVE / KEV / EPSS / Reachability | Not covered locally without external advisories | `findings-browser`, `vulnerability-explainer`, `malware-responder` | Additive value only during bounded audits |
| CI/CD & AI SAST triage | Local `static_gate.py` & `red-gm` Gate 4 review | `cicd-posture` & `ai-sast-remediation` | Useful only after Leader Phase 2 approval |

- `verify_cp315_wheels.py` already enforces exact `==` pins, `sha256:` digests, `cp315`/`py3-none-any` wheel tags, and `FORBIDDEN_PACKAGES` offline.
- Endor Labs Agent Kit adds external CVE/KEV/EPSS and reachability queries, which require network egress and Phase 2 Leader authorization.

### A.2 Exact Data Egress Surface & Credential Posture

| Surface / Artifact | Current Phase 1 State | Phase 2 Gated State | Control |
|---|---|---|---|
| `endorctl` binary | Not installed on Windows `PATH` or `~/.local/bin` | User-approved install with SHA-256 verification | Block autonomous binary downloads |
| Outbound API endpoint | Unbound (`0` outbound requests) | `https://api.endorlabs.com` (`endorctl agent api`) | Require `--agent-id <canonical-id>` attribution |
| `endorctl scan` uploads | Prohibited | Prohibited (`read-only` API queries only) | Deny repository upload or mutation scans |
| Auth variables | Unset (`ENDOR_API_CREDENTIALS_KEY`, `ENDOR_TOKEN`, `ENDOR_NAMESPACE`) | Scoped read-only namespace credentials | Never print, echo, or commit secrets |

- Currently `endorctl` is absent from Windows `PATH` and `~/.local/bin`, leaving `0` active Endor egress paths.
- Phase 2 permits only read-only `endorctl agent api --agent-id <canonical-id>` metadata queries to `https://api.endorlabs.com`.
- `endorctl scan` and source-code or manifest upload mutations remain strictly prohibited under Mixed-Door governance.

### A.3 Standing Invariant `INV-01` Guarantees

| Protected Asset Class | Allowed in Endor Args / Context | Enforcement Mechanism |
|---|---|---|
| `D3` private portfolio vault holdings | `0` rows | Pre-egress sanitizer + never invoke Endor inside `D3` paths |
| `CapabilityToken` & HMAC secrets | `0` tokens | Secret read isolation (`~/.gemini/secrets/*` excluded from prompts) |
| GCP Secret Manager payloads | `0` payloads | Zero-disk stdin ingestion; never pass secret values to CLI args |
| Viewer PII (`email`, `sub`, IPs) | `0` identifiers | Public repo/package identifiers only; no user telemetry egress |

- Zero `D3` vault rows, `CapabilityToken` secrets, Secret Manager payloads, or viewer PII may enter Endor CLI arguments or prompts.

### A.4 Hook & Token Overhead Risks (`ASI04`, `ASI08`, `A6` `<15%` Cap)

| Plugin Component | Observed Footprint | Risk (`ASI` / `A6`) | Mitigation |
|---|---|---|---|
| `hooks.json` (`4` bash scripts) | `PreInvocation`, `PreToolUse` (`2`), `PostToolUse` | `ASI08` / `A6` latency and context bloat | Disable plugin outside dedicated supply-chain audits |
| `suggest-endor-tools.sh` | Injects `artifact_summarizer_path` and routes generic words | `ASI01` / `A6` false-positive prompt hijacking | Keep unbound until Phase 2; avoid generic trigger churn |
| `enforce-agent-api.sh` & `check-dep-install.sh` | Intercepts `run_command` (`endorctl` & package installs) | `ASI04` / `ASI08` hook chain failure | Keep `verify_cp315_wheels.py` independent of plugin hooks |
| `check-manifest-edit.sh` | Intercepts file writes on lockfiles/manifests | `A6` noisy advisory injection on normal edits | Disable plugin during routine feature sprints |
| Agents & Skills (`11` + `12`) | `11` subagent specs, `12` skills, `always_on` rule | `A6` `<15%` coordinator token budget pressure | Unload plugin when not running supply-chain audit |

- `hooks.json` executes `suggest-endor-tools.sh` (`PreInvocation`), `enforce-agent-api.sh` and `check-dep-install.sh` (`PreToolUse`), and `check-manifest-edit.sh` (`PostToolUse`).
- Combined with `11` subagents, `12` skills, and `always_on` rules, `suggest-endor-tools.sh` triggers on generic words (`error`, `failed`, `severity`, `dependency`, `ci/cd`).
- Keep Endor unbound until Phase 2 Leader approval and disable the plugin outside dedicated supply-chain audits to protect `A6`.

### A.5 Budget Impact

| Tier / Option | Monthly Cost | Platform Cap (`150.00 USD/mo`) | Decision |
|---|---|---|---|
| AURI Free Local Developer Tier | `0 USD/mo` | Within budget (`0%` consumed) | Candidate for Phase 2 only |
| Paid Endor Enterprise / SaaS Contracts | `>0 USD/mo` | Rejected by policy | Prohibited (`REJECTED`) |

- Endor Labs evaluation targets the `0 USD/mo` AURI free local developer tier exclusively; paid enterprise contracts are rejected.

### A.6 Part A STRIDE & `OWASP ASI01..10` Matrix

| Threat / `ASI` ID | Attack Vector | Severity | Required Control |
|---|---|---|---|
| Spoofing / `ASI07` | Fake `--agent-id` or spoofed subagent attribution | Medium | `enforce-agent-api.sh` requires canonical `--agent-id`; no `-agent` suffix |
| Tampering / `ASI04` | Compromised `endorctl` download or unpinned plugin | High | Verify SHA-256 against Endor checksum; pin plugin commit |
| Repudiation / `ASI02` | Unlogged external API queries or silent scans | High | Prohibit `endorctl scan`; log Phase 2 commands in `team/state.db` |
| Info Disclosure / `INV-01` | Secret or `D3` vault leakage in prompts/CLI | Critical | Enforce `INV-01` sanitizer; block credential env dumps |
| DoS / `ASI08` | Hook timeouts or `PreInvocation` token bloat | Medium | `10s` hook timeout; disable plugin outside supply-chain audits |
| EoP / `ASI03` | Over-scoped Endor tenant write/admin API key | High | Require read-only namespace-scoped key in Phase 2 Ask |
| Goal Hijack / `ASI01` | Generic-word hook injection steering unrelated tasks | Medium | Unload plugin during standard builds; keep Endor unbound |
| Code Exec / `ASI05` | Auto-running `npx` / `pip` from advisory text | High | `check-dep-install.sh` + `verify_cp315_wheels.py` offline gate |
| Memory Poison / `ASI06` | Untrusted finding descriptions poisoning `team/` state | Medium | Wrap external CVE text in `<untrusted_evidence>` XML tags |
| Human Trust / `ASI09` | Unreviewed AI SAST patches auto-applied to `main` | High | Gate 4 `red-gm` review + two-account PR approval |
| Rogue Agent / `ASI10` | Autonomous Endor install without Leader ruling | High | Block install until Phase 2 Ask reaches `APPROVED` |

---

## Part B: Session 1 Builds (`BUILD-01`, `BUILD-02`, `BUILD-03`) Threat Model

### B.1 Architecture & Trust Boundaries

| Build ID | Component | Trust Boundary | Primary Threat Class |
|---|---|---|---|
| `BUILD-01` | `SecOps & Release Cockpit` (SEP-1865 MCP App) | Host LLM <-> Sandboxed UI iframe <-> Local `team/state.db` | `LLM01`, `LLM05`, `ASI02`, `ASI05`, XSS |
| `BUILD-02` | iOS Mobile Remote Lock + Disabled Sentinel Sidecar | Mobile remote client <-> Local shell/filesystem <-> Cron runner | `ASI03`, `ASI09`, `ASI10`, Accidental Destructive Exec |
| `BUILD-03` | Starter Tier `.cloud.run` Production Firewall | Agent shell `run_command` <-> `gcloud`/`firebase` CLI <-> GCP targets | `ASI02`, `ASI08`, Unauthorized Prod Deploy |

### B.2 `BUILD-01`: `SecOps & Release Cockpit` (SEP-1865 MCP App)

| Control Layer | Mandatory Requirement | Enforcement Verification |
|---|---|---|
| Origin Isolation | Sandboxed iframe at `ui://gia-ops-cockpit/app.html` | Host CSP `default-src 'none'`; `connectDomains: []` |
| Zero Egress | No external network, CDN, font, or telemetry fetches | Static CSP audit + Playwright network request assertion (`0` egress) |
| Database Access | Read-only SQLite URI `file:.../team/state.db?mode=ro` | Reject write queries (`INSERT`, `UPDATE`, `DELETE`, `PRAGMA`) |
| Rollback Safety | `-DryRun`-only rollback command preview generation | Zero `-Execute` capability in UI or backend MCP tools |
| DOM / CSP Hygiene | Strict `0` `.innerHTML`, `0` `.style.*`, `0` inline scripts | `static_gate.py` regex check + `textContent` DOM construction |
| Prompt Isolation | Wrap untrusted queue/lesson strings in `<untrusted_evidence>` | Prevent UI-rendered blackboard text from triggering tool calls |

- `BUILD-01` isolates the cockpit in a `ui://gia-ops-cockpit/app.html` sandboxed iframe with `default-src 'none'` and `connectDomains: []`.
- SQLite reads strictly use `?mode=ro`, and emergency rollback generators emit `-DryRun` previews only with zero `-Execute` execution paths.

### B.3 `BUILD-02`: iOS Mobile Remote Control Lock + Morning Sentinel Sidecar

| Control Layer | Mandatory Requirement | Enforcement Verification |
|---|---|---|---|
| Policy Binding | Enforce "Read, Comment & Queue-Ruling Only; Zero Mobile Destructive Shell" | `PreToolUse` / wrapper guard active in remote mode or `team/MOBILE_READONLY_LOCK` |
| Secret Protection | Block read/write/exec touching `.gemini/secrets/*` | Path denylist fails closed (`exit 2`) before command execution |
| PR & Merge Lock | Block `.gh-gemini.ps1` merges and direct `git push` from mobile mode | Require desktop two-account verification for PR merges |
| Rollback Lock | Block `-Execute` rollback flags in mobile/remote sessions | Permit `-DryRun` inspection only (`ASI09` pocket-tap defense) |
| Mutation Fence | Block non-`team/` file mutations while lock is active | Allow read, comment, and `team/queue.md` / `team/decisions.md` rulings only |
| Sentinel Sidecar | Morning Sentinel cron sidecar starts `DISABLED` | Default `enabled: false`; requires explicit desktop enablement and read-only SA |

- `BUILD-02` mitigates `ASI09` pocket-tap hazards when mobile/remote mode or `team/MOBILE_READONLY_LOCK` is active.
- Locked sessions block `.gemini/secrets/*`, `.gh-gemini.ps1` merges, `-Execute` flags, and all non-`team/` file mutations.
- The Morning Sentinel scheduled sidecar ships `DISABLED` by default and uses least-privilege read-only IAM grants when enabled later.

### B.4 `BUILD-03`: Starter Tier `.cloud.run` Production Firewall

| CLI Command Pattern | Target Scope | Firewall Decision | Rationale |
|---|---|---|---|
| `gcloud alpha run deploy` (`--no-build` / `--run-upload`) | `gemini-investment-advisor`, `gia-secops-sentinel` | `DENY` (Hard Block) | Prevents unreviewed Starter Tier source uploads to prod services |
| `gcloud alpha onboarding express` | Any production-bound project | `DENY` (Hard Block) | Blocks autonomous project provisioning (`DOOR-03` violation) |
| `firebase deploy` | `gemini-investment-advisor`, `gia-secops-sentinel` | `DENY` (Hard Block) | Blocks unapproved hosting or function overrides |
| `gcloud` / UX preview commands | `100%` synthetic `crucible-sandbox` | `ALLOW` (Two-Way) | Preserves rapid synthetic UX testing without prod blast radius |

- `BUILD-03` installs a `PreToolUse` AST/command firewall checking shell invocations before execution.
- Production targets (`gemini-investment-advisor`, `gia-secops-sentinel`) fail closed on Starter Tier upload, express onboarding, and `firebase deploy` commands.
- `100%` synthetic `crucible-sandbox` UX previews remain permitted with zero production credentials or `D3` data access.

### B.5 Part B STRIDE, `OWASP LLM01..10`, and `OWASP ASI01..10` Matrix

| Framework ID | Threat Scenario (`BUILD-01..03`) | Target Build | Control |
|---|---|---|---|
| STRIDE-S / `ASI07` | Forged mobile approval or iframe postMessage spoofing | `BUILD-01`, `BUILD-02` | Origin check + explicit `team/decisions.md` authority |
| STRIDE-T / `LLM05` | DOM XSS via `.innerHTML` in cockpit UI | `BUILD-01` | Strict CSP + `0` `.innerHTML`/`.style` + `textContent` |
| STRIDE-R / `ASI02` | Unaudited rollback or deploy attempt | `BUILD-01..03` | Log `door_audit` denies and rulings in `team/state.db` |
| STRIDE-I / `LLM02` | Secret leak from `.gemini/secrets/*` over mobile shell | `BUILD-02` | Mobile lock blocks `.gemini/secrets/*` access |
| STRIDE-D / `LLM10` | Unbounded cron loop or cockpit SQLite lock contention | `BUILD-01`, `BUILD-02` | Sidecar starts `DISABLED`; cockpit uses `?mode=ro` |
| STRIDE-E / `ASI03` | Pocket-tap `-Execute` rollback or prod Cloud Run upload | `BUILD-02`, `BUILD-03` | Block `-Execute`, `.gh-gemini.ps1` merge, and prod deploys |
| `LLM01` | Prompt injection inside `team/queue.md` / blackboard text | `BUILD-01` | `<untrusted_evidence>` framing + zero tool auto-dispatch |
| `LLM03` | Unverified UI library or CDN dependency in cockpit | `BUILD-01` | `default-src 'none'`, `connectDomains: []`, zero external CDNs |
| `LLM04` | Poisoned blackboard status distorting Sentinel summary | `BUILD-02` | Read-only verification against `team/state.db` SHA/counts |
| `LLM06` | Excessive agency in mobile or cockpit MCP server | `BUILD-01`, `BUILD-02` | Read-only tools + `-DryRun` previews only |
| `LLM07` | System prompt leak via cockpit UI telemetry | `BUILD-01` | Zero prompt strings rendered; strict data-only JSON DTOs |
| `LLM08` | Vector/RAG cross-tenant contamination | `BUILD-01..03` | No RAG store used; local `state.db` scoped per repo |
| `LLM09` | Misinformation in Sentinel morning digest | `BUILD-02` | Cite exact command exit codes and row counts |
| `ASI01` | Goal hijack redirecting `crucible-sandbox` deploy to prod | `BUILD-03` | AST/regex firewall rejects prod service names unconditionally |
| `ASI04` | Malicious MCP server or hook tampering | `BUILD-01..03` | `static_gate.py` + `door_gate.py` protect `hooks.json`/`plugin.json` |
| `ASI05` | Shell injection via cockpit rollback preview string | `BUILD-01` | Preview rendered as plain `textContent`; never executed |
| `ASI06` | Blackboard state poisoning via unauthorized writes | `BUILD-01`, `BUILD-02` | Cockpit uses `?mode=ro`; mobile restricts edits to `team/` |
| `ASI08` | Cascading failed deploy retries on Starter Tier | `BUILD-03` | Hard `PreToolUse` deny stops retries before network call |
| `ASI09` | Pocket-tap mobile approval triggering destructive action | `BUILD-02` | Zero destructive shell commands or `-Execute` on mobile |
| `ASI10` | Disabled cron sidecar self-enabling autonomously | `BUILD-02` | `DISABLED` default + one-way gate on workflow/cron edits |
