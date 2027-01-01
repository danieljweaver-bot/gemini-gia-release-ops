# Unit `U-ONBOARD` Formal After Action Review: `gemini-gia-release-ops` Two-Account Repository Onboarding

| Metadata Field | Verified Value (`2027-01-01`) |
|---|---|
| Unit & Slices | `U-ONBOARD` (`S1A-PAT-ROTATE` `39` eff LOC, `S1B-GIT-INIT` `89` eff LOC, `S1C-ONBOARD-PR` `85` eff LOC) |
| Carriers | `scripts/Rotate-GeminiAgentsPat.ps1`, `scripts/Initialize-GiaReleaseOpsGit.ps1`, `scripts/Complete-GiaReleaseOpsOnboarding.ps1`, `scripts/protect-main-ruleset.json`, `tests/test_repo_onboarding_contract.py`, `../.git-cred-gemini.ps1` |
| Gate Verdicts | `static_gate.py` `3 / 3 PASS`; `17 / 17` bare-stdlib & PowerShell AST tests `OK`; `red-gm` (`c0bf3d78`) Pass 2 `9 / 9 PASS` |
| Peer Coordination | Coordinated with soak peer session `12375e3f-f71a-4459-b553-4c93b01c1960` (`gemini-agent-team` PR `#11` and `gemini-investment-advisor` untouched) |

## 1. What Was Supposed to Happen?

- Prepare turnkey Two-Account GitHub onboarding for `danieljweaver-bot/gemini-gia-release-ops` matching `gemini-agent-team` ruleset `28349414` and DPAPI PAT isolation without disturbing sibling soak sessions.
- Keep every implementation carrier under `<= 85..100` effective LOC (`L#36`), preserve One-Way Doors (`CODEOWNERS`, `.github/workflows/ci.yml`, `main` branch), and satisfy all Nine Quality Checks.

## 2. What Actually Happened?

- Verified `gemini-agents-pat.dpapi` is a fine-grained repository-scoped PAT (`HTTP 403` on `POST /user/repos`), recorded `@danieljweaver-controller` `APPROVED` ruling on Ask `#2`, and pre-wired local `origin` and `.git-cred-gemini.ps1`.
- Cold-context `red-gm` (`c0bf3d78`, `Gemini Neon (High)`) Pass 1 surfaced `8` real defects (`BF-ONBOARD-01..08`), including fail-open missing-`path` credential scope, UTF-16LE BSTR byte-vs-char floor math, fail-open ruleset checks, and pre-push PR ordering (`L#33, L#64`).
- Decomposed `U-ONBOARD` into three single-carrier PowerShell slices (`39`, `89`, `85` eff LOC, zero semicolons) with real `Language.Parser::ParseFile` AST checks (catching an unbraced `$ControllerLogin:` interpolation bug) and achieved `red-gm` Pass 2 `9 / 9 PASS`.
- Upon initial `integration` push (`cf68d44`), `L#33` pre-PR CI caught two Windows-vs-POSIX path canonicalization gaps on `ubuntu-latest` (`run 53157430697`); shipped `S2A-POSIX-MOBILE` (`87` eff LOC) and `S2B-POSIX-SDK` (`83` eff LOC) with `red-gm` `9 / 9 PASS`.

## 3. What Was Right or Wrong, and Why?

- **Sustained Strength (`the red general manager`, `the security engineer`)**: Mandatory `Language.Parser::ParseFile` AST testing and fail-closed `protocol`/`host`/`path` stdin probes caught both a subtle PowerShell drive-colon variable parse error and a pre-existing fail-open `credential.useHttpPath=false` path omission in `.git-cred-gemini.ps1`.
- **Standards Misses & Closures (`the release operations engineer`)**:
  1. Pass 1 checked `[Marshal]::ReadInt32($bstr, -4) -lt 40` (UTF-16LE byte count) instead of `$sec.Length -lt 40` characters and ran `Read-Host` outside `try/finally` (`L#37`).
  2. Pass 1 pushed `integration` before checking `pr list --state open` / `pr view` (`L#33, L#64`) and treated missing `Protect main` rulesets as warnings instead of fail-closed errors.

## 4. How Do We Perform to Standard Next Time?

- Always run `[System.Management.Automation.Language.Parser]::ParseFile` in unit suites covering `.ps1` scripts (`45s` `pwsh` timeout budget on Linux CI per `L#56`) and delimit `${Var}:` before colons in PowerShell strings.
- Validate `SecureString.Length` in characters and inspect UTF-16LE code units via `Marshal::ReadInt16` inside `try/finally` with atomic temp-file replacement (`L#37`).
- Fail closed whenever Git credential helpers omit `protocol`, `host`, or `path`, or whenever target `Protect main` rulesets are not confirmed `active` via parsed JSON.
