"""Recursive tool-argument, file:// URI, and search_web egress validator (BUILD-04).

Behavior:
    Enforces workspace_only() path resolution across nested dict/list/tuple tool
    arguments, parses case-insensitive file:// URIs via urlparse + url2pathname,
    blocks host secrets (.gemini/secrets, .endorctl, .env), and blocks search_web
    queries carrying INV-01 secrets, currency amounts, or billing IDs.
"""

from __future__ import annotations

import os, re, sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
from urllib.request import url2pathname

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from sdk_scrub_and_budget import scrub_inv01_payload  # noqa: E402

__all__ = ("ALLOWED_READONLY_TOOLS", "resolve_file_uri_or_path", "safe_home_posix", "validate_readonly_tool_args")

ALLOWED_READONLY_TOOLS = frozenset({
    "view_file", "read_file", "code_search", "grep_search", "find_by_name",
    "list_dir", "list_directory", "search_directory", "find_file", "search_web", "finish",
})
_DENY_PARTS = (".gemini/secrets", ".endorctl", ".env", "service_account", "private_key", "anthropic_api_key")
_PATH_KEYS = ("path", "file", "dir", "uri", "target", "cwd", "root", "folder", "workspace")
_LOOKS_LIKE_PATH_RE = re.compile(r"^(?:file:|~|/|\\|\.\.(?:/|\\|$)|[A-Za-z]:)", re.IGNORECASE)


def safe_home_posix() -> str:
    """Resolve Path.home() safely under try/except OSError (L#32)."""
    try:
        return Path.home().resolve().as_posix().lower()
    except OSError:
        return ""


def _has_drive(text: str) -> bool:
    return len(text) >= 2 and text[1] == ":" and text[0].isalpha()


def resolve_file_uri_or_path(raw_val: str, workspace_root: Path) -> Path:
    """Canonicalize a local path or case-insensitive file:// URI relative to workspace_root."""
    val = raw_val.strip().replace("\\", "/")
    if val.lower().startswith("file:"):
        parsed = urlparse(val)
        if parsed.netloc.lower() not in ("", "localhost"):
            if os.name == "nt" and len(parsed.netloc) == 2 and _has_drive(parsed.netloc):
                raw_p = Path(f"{parsed.netloc}{url2pathname(parsed.path)}")
            else:
                raise ValueError(f"Foreign or cross-OS file URI authority denied: {parsed.netloc}")
        else:
            p_str = url2pathname(parsed.path)
            if os.name != "nt" and _has_drive(p_str.lstrip("/")):
                raise ValueError("Windows drive-letter file URI denied on POSIX host.")
            raw_p = Path(p_str)
    elif os.name != "nt" and _has_drive(val):
        raise ValueError("Windows drive-letter path denied on POSIX host.")
    elif val.startswith("~"):
        home = safe_home_posix()
        if not home:
            raise OSError("Home directory unavailable for '~' expansion.")
        raw_p = Path(home) / val[1:].lstrip("/")
    else:
        raw_p = Path(val)
    return (raw_p if raw_p.is_absolute() else (workspace_root / raw_p)).resolve()


def _walk_values(node: Any, key_hint: str = "") -> list[tuple[str, str]]:
    """Flatten nested dict/list/tuple arguments into (key_hint, string_value) pairs."""
    if isinstance(node, str):
        return [(key_hint, node)]
    if isinstance(node, dict):
        return [pair for k, v in node.items() for pair in _walk_values(v, str(k))]
    if isinstance(node, (list, tuple, set)):
        return [pair for item in node for pair in _walk_values(item, key_hint)]
    return []


def validate_readonly_tool_args(tool_name: str, tool_args: Any, workspace_root: Path) -> str | None:
    """Return a denial reason if tool_args escape workspace_root, touch secrets, or leak via search_web."""
    if tool_args is not None and not isinstance(tool_args, dict):
        return "Malformed non-object tool_args rejected."
    ws = workspace_root.resolve()
    home_low = safe_home_posix()
    for key, val in _walk_values(tool_args or {}):
        if not val.strip():
            continue
        low_raw = val.replace("\\", "/").lower()
        if any(tok in low_raw for tok in _DENY_PARTS):
            return f"Blocked host secret or credential reference in '{key or tool_name}'."
        if tool_name == "search_web":
            if "[REDACTED_" in scrub_inv01_payload(val, wrap_xml=False):
                return "INV-01 egress block: search_web query contains sensitive currency, key, or billing data."
            continue
        is_path_key = any(k in key.lower() for k in _PATH_KEYS)
        if is_path_key or _LOOKS_LIKE_PATH_RE.match(val.strip()):
            try:
                cand = resolve_file_uri_or_path(val, ws)
            except (OSError, ValueError):
                return f"Fail-closed on unresolvable path in '{key or tool_name}'."
            cand_low = cand.as_posix().lower()
            if any(tok in cand_low for tok in _DENY_PARTS) or (home_low and f"{home_low}/.gemini" in cand_low):
                return f"Blocked resolved host secret path in '{key or tool_name}'."
            if not cand.is_relative_to(ws):
                return f"Workspace traversal denied outside workspace_root in '{key or tool_name}'."
    return None
