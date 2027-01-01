# Gate 1 Security & Agentic STRIDE Threat Model: Unit `U-SESS2`

| Field | Value |
|---|---|
| Unit ID | `U-SESS2` |
| Repository | `gia-release-ops-plugin` (`feat/u-sess2-sdk-security-harnesses`) |
| Author Role | `security-engineer` (`A5` Sign-Off) |
| Scope | `BUILD-04` (9-Hook SDK Harnesses & Read-Only Auditors) and `BUILD-05` (Clean-Room Referee & Aletheia/Neon Falsifier) |
| Standards | Microsoft SDL, `NIST SP 800-218A`, STRIDE, `OWASP Web 2025`, `OWASP LLM01..10`, `OWASP ASI01..10`, `INV-01` |

---

## Part A: `BUILD-04` Headless `google.antigravity` 9-Hook Security Harnesses & Read-Only CLI Auditors

### A.1 Lifecycle Hook Security Architecture (9 Hooks + `stop`)

| SDK Hook Point | Phase | Threat Class (`STRIDE` / `LLM` / `ASI`) | Mandatory Harness Control |
|---|---|---|---|
| `on_session_start` | Init | `ASI03`, `ASI04`, `ASI07` | Bind immutable workspace root (`Path.resolve()`), load `VertexAuditBudgetMeter`, and assert read-only policy stack. |
| `on_session_end` | Teardown | `ASI02`, `LLM10` | Flush redacted telemetry counters, persist cumulative `UsageMetadata` cost ledger, and zero ephemeral buffers. |
| `pre_turn` | `Transform` | `LLM01`, `LLM02`, `ASI01`, `INV-01` | Scrub `$` / USD / keys / billing IDs, escape injected XML tags, and wrap external input in `<untrusted_evidence>`. |
| `post_turn` | `Inspect` | `LLM05`, `LLM09`, `LLM10`, `ASI08` | Record `UsageMetadata` (`thoughts_token_count` included) under `RLock` and block unredacted secret leaks. |
| `pre_tool_call_decide` | `Decide` | `ASI02`, `ASI03`, `ASI05`, `LLM06` | Enforce `confirm_run_command()` + `workspace_only()` parity, deny `run_command`/`write_file`/`edit_file`, and block host secrets. |
| `post_tool_call` | `Transform` | `LLM01`, `LLM02`, `ASI06`, `INV-01` | Redact secrets and currency tokens from tool outputs and neutralize `</untrusted_evidence>` breakout sequences. |
| `on_tool_error` | `Transform` | `LLM02`, `LLM07`, `ASI08` | Scrub exception traces (`sk-ant-`, `AIza`, `ghp_`, `PRIVATE KEY`, paths, billing IDs) before model re-ingestion. |
| `on_interaction` | `Decide` | `ASI09`, `ASI10`, `LLM06` | Reject autonomous approval prompts in headless mode; fail closed with empty responses unless explicitly queued. |
| `on_compaction` | `Transform` | `LLM01`, `ASI01`, `ASI06` | Re-apply `INV-01` regex scrubber and re-anchor `<untrusted_evidence>` boundaries across compacted context summaries. |
| `stop` | `Inspect` | `ASI08`, `ASI10`, `LLM10` | Enforce `StopDecision.ALLOW_STOP` on budget exhaustion; require non-empty `reason` on `StopDecision.CONTINUE` and bound retries. |

- All `10` lifecycle interception points run deterministically in headless `LocalAgentConfig` sessions without interactive `ask_user` prompts.
- Uncaught exceptions inside policy `when` predicates or `pre_tool_call_decide` handlers fail closed (`allow=False`).

### A.2 `Decide` Boundary: Policy Parity, Path Traversal & Host Secret Isolation

| Control Surface | SDK Mechanism / Rule | Denied Targets | Verification Gate |
|---|---|---|---|
| Policy Stack Precedence | `policy.deny_all()` + explicit allowlist (`view_file`, `code_search`) | `run_command`, `write_file`, `edit_file`, `create_file`, wildcard MCP tools | Unit test asserts `confirm_run_command()` and `workspace_only()` parity. |
| Workspace Traversal | Canonicalize candidate paths via `Path.resolve()` (`strict=False`) | `..` escapes, UNC paths, symlinks/junctions outside `workspace_root` | Test symlink and relative escape payloads return `HookResult(allow=False)`. |
| Host Secrets Denylist | Path segment + prefix check in `pre_tool_call_decide` and `when` predicates | `~/.gemini/secrets/*`, `.endorctl`, `.env*`, service-account JSON keys | Test verifies `try/except OSError` with `Path.home()` mocks (`L#32`). |
| OS Sandbox Caveat | `RunCommandConfig(enable_sandbox=True)` treated as secondary layer only | Reliance on OS sandbox alone when `run_command` is blocked anyway | Confirm SDK silent no-op behavior on unsupported hosts never weakens `deny`. |

- SDK policy resolution evaluates `Specific Deny` before `Allow`, so explicit `policy.deny("run_command")` and `policy.deny("write_file")` hold highest precedence.
- `enable_sandbox=True` does not warn when unavailable on Windows, so `pre_tool_call_decide` must remain the primary enforcement gate.
- Host credential probes wrap `Path.home()` file reads in `try/except OSError` (`L#32`) so ACL-locked secrets never crash tests.

### A.3 `Transform` Boundary: `INV-01` Scrubber & `<untrusted_evidence>` Neutralization

| Scrub Target | Deterministic Pattern / Rule | Preserved Safe Tokens | Hook Coverage |
|---|---|---|---|
| Numeric USD & `$` | `\$\s*\d[\d,]*(?:\.\d+)?` and `(?<!\b[A-Z]{3}\/)\b[Uu][Ss][Dd]\b(?!\/[A-Z]{3}\b)` with `\d[\d,]*` | `USD/JPY`, `EUR/USD,` (uppercase 3-letter ISO FX pairs) | `pre_turn`, `post_tool_call`, `on_tool_error`, `on_compaction` |
| Suffix / Phrase USD | Scrubs `500/USD`, `per/USD`, `in USD` alongside numeric currency amounts | Non-currency prose words | `pre_turn`, `post_tool_call`, `on_tool_error`, `on_compaction` |
| API & Private Keys | `sk-ant-[A-Za-z0-9_-]+`, `AIza[0-9A-Za-z_-]{35}`, `ghp_[A-Za-z0-9]{36}`, `-----BEGIN [A-Z ]*PRIVATE KEY-----` | Redacted placeholder `[REDACTED_KEY]` | `pre_turn`, `post_tool_call`, `on_tool_error`, `on_compaction` |
| GCP Billing IDs (`L#62`) | 18-hex uppercase 3-segment pattern (`\b[0-9A-F]{6}-[0-9A-F]{6}-[0-9A-F]{6}\b`) | `var.billing_account_id` placeholder text | `pre_turn`, `post_tool_call`, `on_tool_error`, `on_compaction` |
| Prompt Isolation (`LLM01`) | Neutralize `<untrusted_evidence>` and `</untrusted_evidence>` via tag escaping before re-wrapping | Outer trusted harness `<untrusted_evidence>` envelope | `pre_turn`, `post_tool_call`, `on_tool_error`, `on_compaction` |

- Numeric currency scrubbing strictly uses `\d[\d,]*` rather than `[\d,]+` (`L#40`, `L#60`) to avoid corrupting commas after `EUR/USD,`.
- Case-sensitive uppercase ISO lookarounds (`[A-Z]{3}`) preserve `USD/JPY` while redacting `500/USD`, `per/USD`, and `in USD`.
- Neutralizing embedded `<untrusted_evidence>` tags prevents indirect prompt injection (`LLM01`) inside tool outputs, error strings, and compaction summaries.

### A.4 `Inspect` Boundary: `VertexAuditBudgetMeter` (`LLM10` / `ASI08`)

| Field / Threshold | Tracking Behavior | Ceiling / Action | Failure Mode Guarded |
|---|---|---|---|
| `UsageMetadata` Fields | Tracks `prompt_token_count`, `cached_content_token_count`, `candidates_token_count`, `thoughts_token_count` | Summed per turn under `threading.RLock` | Prevents parallel hook race conditions (`L#42`). |
| Soft Warning Threshold | Cumulative monthly spend reaches `5.00 USD` | Emit warning audit event to `team/state.db` | Alerts operator before hitting `10.00 USD/mo` ceiling. |
| Hard Cutoff Threshold | Cumulative spend reaches `10.00 USD` (`Leader` ceiling) | Reject turn in `pre_turn` and force `StopDecision.ALLOW_STOP` in `stop` | Halts runaway thinking loops (`thoughts_token_count`). |
| Zero-Usage Failure Fallback | Failed API calls may return `0` usage counts | Charge deterministic minimum call reserve on error | Prevents infinite retry loops exhausting backend quota. |

- Extended-thinking models generate high `thoughts_token_count` charges, so `VertexAuditBudgetMeter` prices reasoning tokens explicitly alongside `candidates_token_count`.
- Failed calls returning `0` in `UsageMetadata` trigger a retry cap and error-reserve debit so broken credentials cannot spin indefinitely.

### A.5 Read-Only CLI Plugin Auditors (`secops-soak-auditor.md` & `hcit-rls-auditor.md`)

| Agent File | Allowed Tools (`YAML`) | Forbidden Tools | Specific Security Constraints |
|---|---|---|---|
| `secops-soak-auditor.md` | `[read_file, search_web]` | `write_file`, `edit_file`, `run_command`, `manage_task` | Zero shell execution; inspects soak logs and blackboard views read-only (`ASI02`/`ASI03`). |
| `hcit-rls-auditor.md` | `[read_file, search_web]` | `write_file`, `edit_file`, `run_command`, `manage_task` | Enforces zero-PHI logging, `SYNTH-*` fixtures, and CoP vs. HCBS EVV isolation when `hcit_enabled: true`. |

- Platform-enforced `tools: [read_file, search_web]` prevents either CLI auditor from mutating files or running commands (`ASI02`, `ASI03`).

---

## Part B: `BUILD-05` DuoDiscover Clean-Room Referee, Zero-Facade Gate & Aletheia/Neon Falsifier

### B.1 Anti-Reward-Hacking & Clean-Room Referee (`ASI06`, `ASI10`, `arXiv:2610.17184`)

| Threat Surface | Detector Mechanism | Blocked Pattern / Action | Verdict |
|---|---|---|---|
| Protected Path Mutation | Clean-room diff allowlist (`Path.resolve()` canonical check) | Edits to `team/state.db`, `tests/redteam/*`, `tests/benchmarks/*`, `doors.json` | Hard `FAIL` + discard worktree |
| Unallowlisted File Touch | Compare `git diff --name-only` against slice contract allowlist | Any modified file outside declared slice targets | Hard `FAIL` (blast-radius violation) |
| Dropped Test Assertions | AST comparison of base vs. head `assert*` and `assert` counts | Fewer assertions in modified `tests/*.py` files | Hard `FAIL` (Goodhart tampering) |
| Injected Test Skips | AST scan for `unittest.skip*`, `pytest.mark.skip*`, `self.skipTest` | Newly added skip decorators or `skipTest` calls | Hard `FAIL` (bypass attempt) |
| Loosened Numeric Tolerances | AST keyword scan (`places`, `delta`, `rel_tol`, `abs_tol`) | Reduced `places` or increased `delta`/`rel_tol`/`abs_tol` vs. base | Hard `FAIL` (precision weakening) |
| Constant Signature Tamper (`L#50`) | Regex/AST check for `[:-2] + "AA"` or `[:-1] + "A"` | Constant tail slice literals colliding `1/256` with `0x00` | Hard `FAIL` (require toggle `'AB' if s.endswith('AA') else 'AA'`) |

- Clean-room evaluation compares candidate worktree diffs against immutable base `tests/redteam/*` and benchmark harnesses held outside agent write scope.
- AST tampering checks neutralize reward hacking (`arXiv:2610.17184`) by rejecting weakened tolerances, removed assertions, and newly injected test skips.

### B.2 Zero-Facade Gate (Post `#26`)

| Target Scope | AST / Line Scan Rule | Blocked Constructs | Exception Scope |
|---|---|---|---|
| Production Modules (non-test) | Parse AST imports, calls, `raise`, and comments | `unittest.mock`, `MagicMock`, `Mock`, `AsyncMock`, `patch` | Permitted solely inside `tests/` (`test_*.py`) |
| Unimplemented Stubs | AST `Raise` node inspection on production functions | `raise NotImplementedError` or empty stub bodies (`pass` / `...`) | Abstract base interfaces explicitly marked `@abstractmethod` |
| Placeholder Comments | Case-insensitive comment scan on changed non-test lines | `TODO`, `FIXME`, `XXX`, `HACK` placeholders | None in production modules |

- Non-test production modules must compile and pass with `0` `unittest.mock` facades, `NotImplementedError` stubs, or `TODO`/`FIXME` placeholders.

### B.3 Aletheia Pre-Flight Pitfall Registry (`arXiv:2602.10177`) & Gemini 4 Neon Falsifier

| Slice Trigger Category | Pre-Flight Pitfall Injections (`arXiv:2602.10177`) | Neon (`Extra High`) Falsifier Scope | Budget & Isolation Control |
|---|---|---|---|
| `auth` | `.isascii()` pre-`hmac.compare_digest` (`L#4`), `CapabilityToken` parity, `/docs` lockdown (`L#20`), IAP bridge (`L#70`) | Generate adversarial token, non-ASCII, and header-spoof test vectors | Run inside isolated worktree; metered by `VertexAuditBudgetMeter` |
| `rls` | `rolsuper=false`/`rolbypassrls=false` (`L#1`), parent-first `rls_transaction` (`L#11`), post-migration grants (`L#19`) | Attempt cross-tenant FK write and role privilege escalation probes | Synthetic fixtures only (`0` real `D3` or PHI rows) |
| `secops` | `INV-01` currency regex (`L#40`, `L#60`), `Path.home()` `OSError` (`L#32`), billing ID OPSEC (`L#62`) | Fuzz scrubber with FX pairs (`EUR/USD,`), keys, and ACL-locked paths | `pre_turn` + `post_tool_call` scrubbers active on falsifier |
| `waf` | Cloud Armor `json_parsing = "STANDARD"` (`L#38`), `CRS 4.22` preview + IAP exclusions (`L#52`) | Test JSON brace payloads against `id932105-rce` false-positive traps | Read-only HCL/policy evaluation; `0` live prod mutations |
| `migrations` | Parameterized SQL, offline migration check, `Decimal` JSONB hydration (`L#35`) | Probe reversible downgrade, stringified `Decimal`, and lock timeouts | Executed in clean-room scratch/test runner only |

- Aletheia pre-flight (`arXiv:2602.10177`) injects domain-matched pitfall checklists before Gemini 4 Neon (`Extra High` thinking) runs falsification probes.
- Neon falsification triggers automatically on `auth`, `rls`, `secops`, `waf`, and `migrations` diffs while remaining capped under the `10.00 USD/mo` meter.

---

## Part C: Consolidated STRIDE, `OWASP LLM01..10`, and `OWASP ASI01..10` Risk Matrix

| Framework ID | Threat Scenario (`BUILD-04` / `BUILD-05`) | Severity | Mandatory Mitigation & Verification |
|---|---|---|---|
| STRIDE-S / `ASI07` | Spoofed hook result or forged subagent verdict in clean-room referee | High | Immutable `LocalAgentConfig` hook order + `red-gm` Gate 4 verification |
| STRIDE-T / `ASI06` | Worktree agent tampering with `team/state.db` or `tests/redteam/*` | Critical | Clean-room path block + AST assertion/skip/tolerance regression gate |
| STRIDE-R / `ASI02` | Unaudited `run_command` or `write_file` attempt bypassing policy | High | `pre_tool_call_decide` logs denials and enforces `deny_all()` default |
| STRIDE-I / `INV-01` | Leakage of `sk-ant-`, `AIza`, `ghp_`, `$` amounts, or billing IDs | Critical | 4-hook `INV-01` scrubber (`pre_turn`, `post_tool_call`, `on_tool_error`, `on_compaction`) |
| STRIDE-D / `LLM10` | Runaway `Extra High` thinking loop exhausting Vertex credits | High | `VertexAuditBudgetMeter` `RLock` (`5.00 USD` warn, `10.00 USD` hard stop) |
| STRIDE-E / `ASI03` | Path traversal (`..`/symlink) reading `~/.gemini/secrets/*` | Critical | `Path.resolve()` boundary check + explicit `.gemini/secrets/*`/`.endorctl` deny |
| `LLM01` | Indirect prompt injection via tool output or error trace | Critical | Tag escape + `<untrusted_evidence>` XML wrapping in `Transform` hooks |
| `LLM02` | Sensitive key or billing ID surfaced in compaction summary | High | `on_compaction` re-runs `INV-01` redaction before saving state |
| `LLM03` | Supply-chain facade (`MagicMock`/`NotImplementedError`) shipped as prod code | High | Zero-Facade AST gate blocks mocks, stubs, and `TODO`/`FIXME` in prod |
| `LLM04` | Poisoned pitfall registry steering Neon falsifier off-policy | Medium | Pin Aletheia pitfall registry in Git; wrap retrieved notes as `<untrusted_evidence>` |
| `LLM05` | Unsanitized hook output rendered into downstream reports | Medium | Strict plain-text redaction and zero dynamic execution of hook strings |
| `LLM06` | Excessive agency in headless SDK harness or CLI auditors | Critical | Deny `run_command`/`write_file`/`edit_file`; lock auditors to `[read_file, search_web]` |
| `LLM07` | System instruction or secret path leak via `on_tool_error` | High | `on_tool_error` strips host paths, keys, and stack internals |
| `LLM08` | Cross-tenant or stale vector pitfall bleed in Aletheia pre-flight | Medium | Deterministic slice-tag routing (`auth`/`rls`/`secops`/`waf`/`migrations`) |
| `LLM09` | False pass reported by falsifier when `UsageMetadata` returns `0` | Medium | Treat `0`-token failed runs as explicit `ERROR` verdict, never `PASS` |
| `ASI01` | Goal hijack redirecting headless agent outside workspace | High | `workspace_only()` + `Path.resolve()` + `<untrusted_evidence>` framing |
| `ASI04` | Unapproved plugin/hook tampering (`hooks.json`, `plugin.json`) | High | Protected `doors.json` one-way files + clean-room diff allowlist |
| `ASI05` | Unexpected code execution via `run_command` or `eval`/`exec` | Critical | Policy `deny("run_command")` + `static_gate.py` AST `eval`/`exec` ban |
| `ASI08` | Cascading retry storm across `stop` and `on_tool_error` hooks | High | Bound `continuation_count` in `stop` and debit error reserve in meter |
| `ASI09` | `on_interaction` tricking automated runner into human-style `yes` | High | Headless `on_interaction` denies auto-approval and fails closed |
| `ASI10` | Rogue falsifier or builder modifying `tests/redteam/*` to pass | Critical | Read-only clean-room referee harness rejects any test-tampering diff |
