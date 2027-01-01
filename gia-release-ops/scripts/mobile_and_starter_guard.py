#!/usr/bin/env python3
"""Fail-closed PreToolUse hook enforcing iOS Mobile Remote Lock (BUILD-02) and Starter Tier Firewall (BUILD-03).

Behavior:
    Evaluates PreToolUse payloads against BUILD-03 Starter Tier firewall rules and,
    whenever iOS/remote mode or MOBILE_READONLY_LOCK is active, enforces the Leader's
    'Read, Comment & Queue-Ruling Only; Zero Mobile Destructive Shell' policy.
"""

from __future__ import annotations

import json, os, sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from ops_cockpit_data import WORKSPACE_REPOS, is_mobile_readonly_locked  # noqa: E402
from starter_tier_firewall import check_starter_tier_firewall, unwrap_segments  # noqa: E402

__all__ = ("check_ios_mobile_lock", "evaluate_pretool_payload", "main")

_SECRET_TOKENS = ("mobile_readonly_lock", ".gemini/secrets", ".gemini\\secrets", ".endorctl", "anthropic_api_key", "anthropic_workspace_id", "endor_token", "endor_api_credentials", "cloudsdk_auth_access_token", "env:")
_MUTATION_VERBS = {"rm", "del", "erase", "remove-item", "ri", "mv", "move", "move-item", "mi", "cp", "copy", "copy-item", "ci", "set-content", "sc", "add-content", "ac", "out-file", "clear-content", "clc", "ni", "new-item", "rename-item", "rni", "tee", "tee-object", "printenv", "export", "set-item", "remove-variable", "endorctl", "terraform"}
_GIT_READONLY = {"status", "diff", "log", "show", "rev-parse", "ls-files"}
_GH_READONLY = {("run", "list"), ("run", "view"), ("pr", "list"), ("pr", "view"), ("status",)}
_GCLOUD_READONLY = {"describe", "list", "help", "version", "info", "get-iam-policy"}


def _is_allowed_mobile_note(raw_path: str, cwd: str, ws: Path) -> bool:
    """Verify resolved Path lies inside <workspace_repo>/team/*.md and excludes constitutional files."""
    norm_raw, norm_cwd = raw_path.strip().replace("\\", "/"), cwd.strip().replace("\\", "/")
    if not norm_raw or (os.name != "nt" and len(norm_raw) >= 2 and norm_raw[1] == ":" and norm_raw[0].isalpha()):
        return False
    try:
        base = Path(norm_cwd).resolve() if norm_cwd else ws
        cand = (Path(norm_raw) if Path(norm_raw).is_absolute() else (base / norm_raw)).resolve()
    except (OSError, ValueError):
        return False
    if cand.suffix.lower() != ".md" or cand.name.lower() in {"intent.md", "doors.json"} or "mobile_readonly_lock" in cand.as_posix().lower():
        return False
    return any(cand.is_relative_to((ws / repo / "team").resolve()) for repo in WORKSPACE_REPOS)


def check_ios_mobile_lock(payload: dict[str, Any], locked: bool, workspace_root: Path) -> str | None:
    """Enforce 'Read, Comment & Queue-Ruling Only; Zero Mobile Destructive Shell' when locked."""
    if not locked:
        return None
    tool_call, cwd = (payload.get("toolCall") or {}), str(payload.get("cwd") or "")
    tool_name, args = str(tool_call.get("name") or ""), (tool_call.get("args") or {})
    if tool_name in ("write_file", "edit_file"):
        if _is_allowed_mobile_note(str(args.get("Path") or ""), cwd, workspace_root):
            return None
        return "BUILD-02 iOS Mobile Lock: file mutations outside resolved <repo>/team/*.md notes are blocked on mobile."
    if tool_name != "run_command":
        return None
    cmd = str(args.get("CommandLine") or "")
    cmd_low = cmd.lower()
    if any(s in cmd_low for s in _SECRET_TOKENS):
        return "BUILD-02 iOS Mobile Lock: lock self-removal and secret/env access are blocked on mobile."
    if "invoke-sentinelemergencycontrols.ps1" in cmd_low and "-execute" in cmd_low:
        return "BUILD-02 iOS Mobile Lock: live Sentinel -Execute rollbacks are blocked on mobile; use -DryRun only."
    try:
        segs = unwrap_segments(cmd)
    except ValueError as exc:
        return f"BUILD-02 iOS Mobile Lock fail-closed command parse: {exc}"
    for seg in segs:
        if ">" in seg or ">>" in seg:
            return "BUILD-02 iOS Mobile Lock: shell output redirection (> / >>) is blocked on mobile."
        stem = Path(seg[0].replace("\\", "/")).stem.lower()
        if stem in _MUTATION_VERBS:
            return f"BUILD-02 iOS Mobile Lock: mutating or external '{stem}' command is blocked on mobile."
        if stem in ("python", "python3", "py", "node", "ruby", "perl") and any(f in seg[1:] for f in ("-c", "-e", "--eval")):
            return f"BUILD-02 iOS Mobile Lock: inline '{stem}' code execution is blocked on mobile."
        if stem == "git" and (sub := next((t for t in seg[1:] if not t.startswith("-")), "")) not in _GIT_READONLY:
            return f"BUILD-02 iOS Mobile Lock: non-read git subcommand '{sub or 'git'}' is blocked on mobile."
        if stem in ("gh", ".gh-gemini") or any(".gh-gemini.ps1" in t for t in seg):
            verbs = tuple(t for t in seg[1:] if not t.startswith("-") and not t.endswith(".gh-gemini.ps1"))[:2]
            if verbs not in _GH_READONLY and verbs[:1] not in _GH_READONLY:
                return "BUILD-02 iOS Mobile Lock: non-read GitHub CLI operations require desktop verification."
        if stem == "gcloud" and not any(v in _GCLOUD_READONLY for v in seg[1:]):
            return "BUILD-02 iOS Mobile Lock: mutating gcloud commands are blocked on mobile."
    return None


def evaluate_pretool_payload(payload: dict[str, Any], workspace_root: Path | None = None, env: dict[str, str] | None = None) -> dict[str, Any]:
    """Evaluate a PreToolUse hook payload against BUILD-02 iOS lock and BUILD-03 Starter Tier rules."""
    ws = (Path(__file__).resolve().parents[3] if workspace_root is None else Path(workspace_root)).resolve()
    tool_call = payload.get("toolCall") or {}
    tool_name, args = str(tool_call.get("name") or ""), (tool_call.get("args") or {})
    if tool_name == "run_command":
        if reason := check_starter_tier_firewall(str(args.get("CommandLine") or ""), cwd=str(payload.get("cwd") or "")):
            return {"decision": "deny", "reason": reason}
    locked, _ = is_mobile_readonly_locked(ws, env=env)
    if reason := check_ios_mobile_lock(payload, locked=locked, workspace_root=ws):
        return {"decision": "deny", "reason": reason}
    return {"decision": "allow"}


def main() -> int:
    """Read PreToolUse JSON from stdin and emit fail-closed allow/deny decision."""
    try:
        raw = sys.stdin.read()
        parsed = json.loads(raw) if raw.strip() else None
        out = evaluate_pretool_payload(parsed) if isinstance(parsed, dict) else {"decision": "deny", "reason": "FAIL-CLOSED: invalid PreToolUse payload."}
        print(json.dumps(out))
        return 0
    except BaseException as exc:
        print(json.dumps({"decision": "deny", "reason": f"FAIL-CLOSED boundary guard error: {exc}"}))
        return 0


if __name__ == "__main__":
    sys.exit(main())
