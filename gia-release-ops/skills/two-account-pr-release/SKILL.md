---
name: two-account-pr-release
description: Verify release readiness, inspect GitHub Actions pipeline runs, and execute two-account Pull Request promotions on gemini-* repositories via C:\Antigravity.Development\.gh-gemini.ps1 without disturbing sibling workstation credentials.
---

# Two-Account PR Verification and Release Promotion (`DOOR-07`)

Use this skill whenever opening, verifying, or merging Pull Requests targeting `integration` or `main` across `danieljweaver-bot` repositories (`gemini-investment-advisor`, `agent-team-plugin`).

## 1. Workstation Credential Isolation Guardrails
- Run all GitHub CLI operations exclusively through `C:\Antigravity.Development\.gh-gemini.ps1` (decrypts `$HOME\.gemini\secrets\gemini-agents-pat.dpapi` into isolated `$HOME\.gemini\gh-gemini-agents` and zeroes `BSTR` memory in `finally`).
- **Never** invoke `gh auth login`, **never** mutate `%APPDATA%\GitHub CLI`, and **never** alter global Git Credential Manager.
- Always inspect CI status via `run list` rather than `pr checks`:
  ```powershell
  & "C:\Antigravity.Development\.gh-gemini.ps1" run list --repo danieljweaver-bot/gemini-investment-advisor --limit 5
  ```

## 2. Pre-PR Readiness Gate (`evaluate_release_readiness`)
Before promoting `integration -> main` (`DOOR-07`) on `gemini-investment-advisor`, evaluate end-to-end readiness:
```powershell
python -c "from src.ops.release_readiness import evaluate_release_readiness; r = evaluate_release_readiness(custom_domain_waf_ready=False, pr_approved=False); print('staging_ready=', r.staging_ready, 'blocking=', r.blocking_reasons)"
```
- Confirm `r.staging_ready == True` (`migrations_verified`, `0007_economist_council`, `13` active secret shells / `4` required core secrets healthy, `advisor-ingest == 'OK'`, `advisor-synthesize` in `{'OK', 'DETERMINISTIC_FALLBACK'}`, and `12/12` canary checks green).
- Confirm all five CI stages in `.github/workflows/ci.yml` (`cp315` wheel/SBOM gate, unittest suite, non-root `UID 10001` read-only rootfs container smoke, and staging canary) are green on the pushed `integration` commit via `run list --branch integration` **before** opening the release Pull Request (`L#33`, `U33-P1`).

## 3. Two-Account Approval & Immediate Merge Protocol
1. Never push or merge directly to `main` (`git:push:main` is hard-blocked by `door_gate.py`).
2. Only after the `integration` `push` workflow run reaches `completed` and `success` (`L#33`, `U33-P1`), open the Pull Request via `.gh-gemini.ps1 pr create` and request review from `@danieljweaver-controller`, freezing further `integration` commits until merge so `dismiss_stale_reviews_on_push` rulesets never dismiss an early approval.
3. Once `@danieljweaver-controller` confirms Pull Request approval, re-verify `evaluate_release_readiness(..., custom_domain_waf_ready=True, pr_approved=True)` (`production_cutover_ready == True`) and execute `.gh-gemini.ps1 pr merge --merge` immediately without asking the human controller to click Merge. If a transient runner flake blocks the `pull_request` check while the fine-grained PAT lacks `actions:write` (`run rerun`), execute `.gh-gemini.ps1 pr close <N>` followed immediately by `pr reopen <N>` to re-trigger `pull_request` CI at the identical head SHA without dismissing `@danieljweaver-controller`'s `APPROVED` review (`L#33, L#52`).
