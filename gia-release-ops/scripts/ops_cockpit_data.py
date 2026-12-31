"""Read-only SecOps Sentinel soak, blackboard, and mobile-lock snapshot aggregator.

Behavior:
    Reads workspace SQLite blackboards in read-only URI mode, summarizes Sentinel
    14-day SHADOW_OBSERVE soak gates, checks iOS Mobile Read-Only Lock state, and
    emits strictly dry-run emergency rollback preview commands.
"""

from __future__ import annotations

import datetime as dt, json, os, sqlite3
from pathlib import Path
from typing import Any

__all__ = (
    "EMERGENCY_MODES", "WORKSPACE_REPOS", "build_dryrun_command",
    "collect_cockpit_snapshot", "is_mobile_readonly_locked", "read_repo_blackboard",
)

EMERGENCY_MODES = ("LowerToShadow", "PausePushTriggers", "IsolateSentinelRoles", "RollbackCrs422", "RestoreVerify")
WORKSPACE_REPOS = (
    "agent-team-plugin", "crucible-sandbox", "gemini-investment-advisor",
    "gia-explainer-studio", "gia-release-ops-plugin",
)
_REMOTE_TOKENS = {"ios", "iphone", "ipad", "android", "mobile", "remote"}


def build_dryrun_command(mode: str = "LowerToShadow") -> str:
    """Return a strictly -DryRun Sentinel emergency preview command for an allowlisted mode."""
    clean = str(mode or "LowerToShadow").strip()
    if clean not in EMERGENCY_MODES:
        raise ValueError(f"Unsupported Sentinel emergency mode: {clean!r}")
    return f"scripts/Invoke-SentinelEmergencyControls.ps1 -Mode {clean} -DryRun -TimeoutMs 48000 -StepTimeoutMs 15000"


def is_mobile_readonly_locked(workspace_root: Path, env: dict[str, str] | None = None) -> tuple[bool, str]:
    """Return (locked, reason) when iOS/remote read-only mode or MOBILE_READONLY_LOCK is active."""
    e = os.environ if env is None else env
    client = str(e.get("AGY_REMOTE_CLIENT") or e.get("ANTIGRAVITY_REMOTE_SURFACE") or "").strip().lower()
    if client in _REMOTE_TOKENS or str(e.get("ANTIGRAVITY_REMOTE_CONTROL") or "").strip() == "1":
        return True, f"Remote surface active ({client or 'remote-control'})"
    markers = [workspace_root / "MOBILE_READONLY_LOCK", *(workspace_root / r / "team" / "MOBILE_READONLY_LOCK" for r in WORKSPACE_REPOS)]
    for marker in markers:
        try:
            if marker.exists():
                return True, f"Sentinel file present ({marker.parent.name}/{marker.name})"
        except OSError:
            return True, "Fail-closed on lock marker stat OSError"
    return False, "Desktop workstation unlocked"


def _query_status_count(conn: sqlite3.Connection, sql: str) -> int:
    """Execute a read-only COUNT(*) query returning 0 if an older schema lacks that table."""
    try:
        return int(conn.execute(sql).fetchone()[0])
    except sqlite3.OperationalError:
        return 0


def read_repo_blackboard(repo_root: Path) -> dict[str, Any]:
    """Read open escalations, open AAR lessons, and lane counts from team/state.db via ?mode=ro."""
    db_file, q_uri = repo_root / "team" / "state.db", (repo_root / "team" / "queue.md").resolve().as_uri()
    row: dict[str, Any] = {"repo": repo_root.name, "online": False, "open_escalations": 0, "open_lessons": 0, "completed_lanes": 0, "queue_uri": q_uri}
    try:
        if not db_file.is_file():
            return row
        conn = sqlite3.connect(db_file.resolve().as_uri() + "?mode=ro", uri=True, timeout=3.0)
        try:
            conn.execute("SELECT 1").fetchone()
            row["open_escalations"] = _query_status_count(conn, "SELECT COUNT(*) FROM queue WHERE status='OPEN'")
            row["open_lessons"] = _query_status_count(conn, "SELECT COUNT(*) FROM aar_lessons WHERE status='OPEN'")
            row["completed_lanes"] = _query_status_count(conn, "SELECT COUNT(*) FROM lanes WHERE status='COMPLETED'")
            row["online"] = True
        finally:
            conn.close()
    except (OSError, sqlite3.Error):
        pass
    return row


def collect_cockpit_snapshot(workspace_root: Path | None = None, selected_mode: str = "LowerToShadow", env: dict[str, str] | None = None) -> dict[str, Any]:
    """Collect the zero-egress SecOps soak, blackboard, and governance posture snapshot."""
    ws = (Path(__file__).resolve().parents[3] if workspace_root is None else Path(workspace_root)).resolve()
    dryrun_cmd = build_dryrun_command(selected_mode)
    locked, lock_reason = is_mobile_readonly_locked(ws, env=env)
    repos = [read_repo_blackboard(ws / name) for name in WORKSPACE_REPOS]
    soak = {
        "project_id": "gia-secops-sentinel", "rollout_mode": "SHADOW_OBSERVE",
        "target_soak_days": 14, "min_soak_runs": 286,
        "monthly_budget_cap_usd": 75, "promotion_spend_gate_usd": 60, "ai_subcap_usd": 15,
        "crs422_gate": "DOOR-07a Preview/48h Step (1150..1750)",
        "canary_gate": "SC01..SC12 (12/12 CANARY_ALL_12_PASSED)",
    }
    totals = {"open_escalations": sum(r["open_escalations"] for r in repos), "open_lessons": sum(r["open_lessons"] for r in repos)}
    return {
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "mobile_lock": {"locked": locked, "badge": "LOCKED" if locked else "UNLOCKED", "reason": lock_reason},
        "sentinel_soak": soak,
        "emergency_preview": {"selected_mode": selected_mode, "modes": list(EMERGENCY_MODES), "dryrun_command": dryrun_cmd},
        "partner_mcp": {"endor_labs": "PHASE_1_STRIDE_COMPLETE_TOKEN_UNBOUND"},
        "blackboards": repos,
        "totals": totals,
    }


if __name__ == "__main__":
    print(json.dumps(collect_cockpit_snapshot(), indent=2))
