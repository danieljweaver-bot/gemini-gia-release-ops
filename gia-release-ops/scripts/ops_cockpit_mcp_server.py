#!/usr/bin/env python3
"""Zero-dependency SEP-1865 MCP App stdio server (`gia-ops-cockpit`, BUILD-01).

Behavior:
    Serves ui://gia-ops-cockpit/app.html (`text/html;profile=mcp-app`) under a
    default-src 'none' zero-egress CSP (`connectDomains: []`) alongside read-only
    SecOps Sentinel soak, blackboard, and -DryRun rollback preview tools.
"""

from __future__ import annotations

import json, os, sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from ops_cockpit_data import EMERGENCY_MODES, collect_cockpit_snapshot  # noqa: E402

__all__ = (
    "APP_URI", "configure_utf8_stdio", "get_resources", "get_tools",
    "handle_tool_call", "main", "parse_and_dispatch_line", "process_rpc_message", "read_ui_resource",
)

APP_URI = "ui://gia-ops-cockpit/app.html"
_CSP_EMPTY = {"connectDomains": [], "resourceDomains": [], "frameDomains": [], "baseUriDomains": []}
_ZERO_EGRESS_META: dict[str, Any] = {"ui": {"prefersBorder": False, "csp": _CSP_EMPTY}}


def configure_utf8_stdio() -> None:
    """Force UTF-8 encoding on Windows stdin and stdout pipes to prevent cp1252 decode faults."""
    for stream_name, err_mode in (("stdin", "replace"), ("stdout", "strict")):
        reconf = getattr(getattr(sys, stream_name, None), "reconfigure", None)
        if callable(reconf):
            reconf(encoding="utf-8", errors=err_mode)


def get_resources() -> list[dict[str, Any]]:
    """Return SEP-1865 MCP App UI resource descriptors with empty zero-egress CSP domains."""
    desc = "Zero-egress side-pane and sidebar cockpit for SecOps Sentinel soak, dry-run rollbacks, and open doors."
    return [{"uri": APP_URI, "name": "GIA SecOps & Release Cockpit", "description": desc, "mimeType": "text/html;profile=mcp-app", "_meta": _ZERO_EGRESS_META}]


def read_ui_resource(uri: str) -> dict[str, Any]:
    """Load the self-contained HTML bundle for ui://gia-ops-cockpit/app.html."""
    if uri != APP_URI:
        raise ValueError(f"Unknown UI resource URI: {uri!r}")
    override = os.environ.get("GIA_COCKPIT_UI_HTML", "").strip()
    html = (Path(override) if override else (SCRIPT_DIR / "ops_cockpit_ui.html")).read_text(encoding="utf-8")
    return {"contents": [{"uri": APP_URI, "mimeType": "text/html;profile=mcp-app", "text": html, "_meta": _ZERO_EGRESS_META}]}


def get_tools() -> list[dict[str, Any]]:
    """Return SEP-1865 MCP tools with aux_pane, global, inline, and app-only visibility metadata."""
    mode_prop = {"mode": {"type": "string", "enum": list(EMERGENCY_MODES), "default": "LowerToShadow"}}
    eps = [{"type": "aux_pane", "title": "SecOps & Release Cockpit"}, {"type": "global", "title": "SecOps & Release Cockpit"}]
    pane_meta = {"ui": {"resourceUri": APP_URI, "visibility": ["model", "app"]}, "com.google.antigravity/ui": {"entrypoints": eps}}
    inline_meta = {"ui": {"resourceUri": APP_URI, "visibility": ["model", "app"]}}
    return [
        {"name": "open_secops_cockpit", "title": "SecOps & Release Cockpit", "description": "Opens the zero-egress GIA SecOps Sentinel soak and blackboard cockpit.", "inputSchema": {"type": "object", "properties": mode_prop}, "_meta": pane_meta},
        {"name": "preview_sentinel_rollback_dryrun", "title": "Preview Sentinel Emergency Dry-Run", "description": "Renders a read-only -DryRun Invoke-SentinelEmergencyControls.ps1 command preview.", "inputSchema": {"type": "object", "properties": mode_prop, "required": ["mode"]}, "_meta": inline_meta},
        {"name": "cockpit_refresh_snapshot", "title": "Refresh Cockpit Snapshot", "description": "App-only refresh endpoint returning read-only blackboard and soak status.", "inputSchema": {"type": "object", "properties": mode_prop}, "_meta": {"ui": {"visibility": ["app"]}}},
    ]


def handle_tool_call(name: str, args: dict[str, Any], workspace_root: Path | None = None) -> dict[str, Any]:
    """Execute a read-only cockpit tool and return paired text content and structuredContent."""
    if name not in {"open_secops_cockpit", "preview_sentinel_rollback_dryrun", "cockpit_refresh_snapshot"}:
        raise ValueError(f"Unknown tool: {name!r}")
    snap = collect_cockpit_snapshot(workspace_root=workspace_root, selected_mode=str((args or {}).get("mode") or "LowerToShadow"))
    summary = f"Sentinel={snap['sentinel_soak']['rollout_mode']} | iOS={snap['mobile_lock']['badge']} | Asks={snap['totals']['open_escalations']} | DryRun={snap['emergency_preview']['dryrun_command']}"
    return {"content": [{"type": "text", "text": summary}], "structuredContent": snap}


def process_rpc_message(msg: dict[str, Any]) -> dict[str, Any] | None:
    """Dispatch one JSON-RPC 2.0 request across initialize, resources/*, and tools/*."""
    msg_id, method, params = msg.get("id"), str(msg.get("method") or ""), (msg.get("params") or {})
    if method == "initialize":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}, "resources": {}}, "serverInfo": {"name": "gia-ops-cockpit", "version": "1.0.0"}}}
    if method.startswith("notifications/"):
        return None
    if method == "resources/list":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"resources": get_resources()}}
    if method == "resources/read":
        try:
            return {"jsonrpc": "2.0", "id": msg_id, "result": read_ui_resource(str(params.get("uri") or ""))}
        except Exception as exc:
            return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": -32602, "message": str(exc)}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"tools": get_tools()}}
    if method == "tools/call":
        try:
            return {"jsonrpc": "2.0", "id": msg_id, "result": handle_tool_call(str(params.get("name") or ""), params.get("arguments") or {})}
        except Exception as exc:
            return {"jsonrpc": "2.0", "id": msg_id, "result": {"isError": True, "content": [{"type": "text", "text": f"Error: {exc}"}]}}
    return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": -32601, "message": f"Method not found: {method}"}} if msg_id is not None else None


def parse_and_dispatch_line(raw_line: str) -> dict[str, Any] | None:
    """Parse one newline-delimited JSON-RPC frame safely with -32700 recovery."""
    line = raw_line.strip()
    if not line:
        return None
    try:
        parsed = json.loads(line)
    except json.JSONDecodeError as exc:
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"Parse error: {exc.msg}"}}
    if not isinstance(parsed, dict):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid Request: expected JSON object."}}
    return process_rpc_message(parsed)


def main() -> None:
    """Run the stdio JSON-RPC event loop for gia-ops-cockpit."""
    configure_utf8_stdio()
    for raw_line in sys.stdin:
        if (resp := parse_and_dispatch_line(raw_line)) is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
