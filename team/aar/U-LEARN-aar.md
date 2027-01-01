# Unit `U-LEARN` Short-Form After Action Review: Closed-Loop `/learn` Promotion (`BUILD-01..08`)

| Metadata Field | Verified Value (`2027-01-01`) |
|---|---|
| Unit & Slice | `U-LEARN` (`S1-LEARN` `Tier 2` progressive skills + monotonic regression test + `Tier 3` global rule) |
| Carriers | `gia-release-ops/skills/ios-remote-and-cockpit/SKILL.md`, `gia-release-ops/skills/two-account-pr-release/SKILL.md`, `tests/test_repo_onboarding_contract.py`, `docs/00-README-HANDOFF.md`, `~/.gemini/config/rules/hybrid-chief-of-staff.md` |
| Gate Verdicts | `static_gate.py` `PASS` (`0` runtime eff LOC, `18 / 18` unit and PowerShell AST tests `OK`, `+1` monotonic test); `red-gm` (`1b41d365`) `9 / 9 PASS` |
| Token & Peer Hygiene | `hybrid-chief-of-staff.md` `8,551 / 24,000` bytes; `+0` baseline tokens for `Tier 2` skills; `0` edits to sibling `agent-team-plugin` or `gemini-investment-advisor` |

## 1. What Was Supposed to Happen?

- Distill five deduplicated field lessons from `BUILD-01..08`, `U-ONBOARD`, and `U-POLISH` into permanent skills, rules, and monotonic regression tests after explicit Leader approval of `learning_proposal.md`.

## 2. What Actually Happened?

- Presented `learning_proposal.md` (`RequestFeedback: true`) before modifying any file; `@danieljweaver-controller` approved the proposal.
- Updated `hybrid-chief-of-staff.md` (`8,551` bytes) with parallel multi-series soak coordination and `PreToolUse` stdin hook vs MCP App compaction re-render invariants.
- Updated `ios-remote-and-cockpit/SKILL.md` and `two-account-pr-release/SKILL.md` (`0` baseline tokens) and added `test_learned_skill_guardrails_and_zero_dash_hygiene` (`17 -> 18` tests).

## 3. What Was Right or Wrong, and Why?

- **Sustained Strength (`the learning curator`)**: Routing detailed SDK 9-hook signatures, cross-OS `PosixPath` backslash rules, and PowerShell `TokenKind::Semi` onboarding checklists to progressive `Tier 2` skills kept always-on rule overhead around `~25%` of the `20,000`-token budget (`35.6%` of the `24,000`-byte per-file cap).

## 4. How Do We Perform to Standard Next Time?

- Pair every `/learn` skill promotion with a monotonic regression test (`countTestCases()` `+1`) and keep active sibling-session repositories untouched during multi-series sprints.
