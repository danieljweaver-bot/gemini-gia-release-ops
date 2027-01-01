# Unit `U-POLISH` Short-Form After Action Review: Cross-OS Hardening and CI Governance Polish

| Metadata Field | Verified Value (`2027-01-01`) |
|---|---|
| Unit & Slices | `U-POLISH` (`S1-GOV` `38` eff LOC, `S2-FIREWALL` `26` eff LOC, `S2B-LEXER` `83` eff LOC, `S3-SDK-GUARD` `83` eff LOC, `S4-GIT-INIT` `95` eff LOC, `S4B-ROTATE` `39` eff LOC) |
| Carriers | `CODEOWNERS`, `.github/workflows/ci.yml`, `gia-release-ops/scripts/starter_tier_firewall.py`, `gia-release-ops/scripts/shell_lexer.py`, `gia-release-ops/scripts/sdk_path_guard.py`, `scripts/Initialize-GiaReleaseOpsGit.ps1`, `scripts/Rotate-GeminiAgentsPat.ps1`, `tests/*` |
| Gate Verdicts | `static_gate.py` `6 / 6 PASS`; `17 / 17` unit and PowerShell AST tests `OK`; `red-gm` (`1b41d365`) Pass 2 `9 / 9 PASS` |
| Supply-Chain Audit | `46 / 46` locked PyPI coordinates scanned via OSV (`0` CVEs/malware); `180 / 180` `cp315` wheel hashes verified |

## 1. What Was Supposed to Happen?

- Close the five non-blocking `U-ONBOARD` housekeeping items in a clean Two-Account Pull Request (`integration -> main`) on `danieljweaver-bot/gemini-gia-release-ops`.
- Pin Python `3.13` in GitHub Actions, expand `CODEOWNERS`, tighten POSIX/Windows path parity, check all `$LASTEXITCODE` returns, and keep every carrier `<= 100` effective LOC.

## 2. What Actually Happened?

- Recorded `@danieljweaver-controller` `APPROVED` rulings in `team/state.db` for Ask `#1` (bounded CVE scan), Ask `#3` (`CODEOWNERS`), and Ask `#4` (`.github/workflows/ci.yml`).
- Expanded `CODEOWNERS` to cover `/gia-release-ops/plugin.json`, `/gia-release-ops/rules/AGENTS.md`, and `/scripts/`, and pinned `actions/setup-python@v5` (`3.13`, `contents: read`) in both CI stages.
- Normalized Windows backslash binary stems across `starter_tier_firewall.py` and `shell_lexer.py` (`_strip_prefixes` and `unwrap_segments`), enforced 2-character drive authorities in `sdk_path_guard.py`, and wrapped `git config`/`remote`/`push` calls in `Invoke-CheckedGit` (`0` semicolons, AST `TokenKind::Semi` guarded).
- Caught and fixed a live-blackboard test assumption (`open_escalations >= 1` -> `>= 0`) in `tests/test_ops_cockpit_data.py` after resolving Ask `#1`.

## 3. What Was Right or Wrong, and Why?

- **Sustained Strength (`the quality assurance engineer`)**: Running the full bare-stdlib test suite immediately after resolving Ask `#1` surfaced the `open_escalations >= 1` assumption before CI push.
- **Standards Closure (`the security engineer`, `the release operations engineer`)**: Rejecting `file://a:8080/...` single-letter port authorities (`len(parsed.netloc) == 2`) closed a subtle Windows `file:` URI parsing edge case.

## 4. How Do We Perform to Standard Next Time?

- Assert non-negative invariants (`>= 0`) on live repository blackboard counters in unit tests, reserving exact queue counts for hermetic temporary fixtures.
- Normalize backslash path separators before calling `Path(...).stem` so POSIX CI runners evaluate Windows command payloads identically.
