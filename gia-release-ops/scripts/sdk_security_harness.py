"""Headless google.antigravity 9-hook + stop security policy harness (BUILD-04).

Behavior:
    Implements Decide, Transform, and Inspect callbacks across all 9 Antigravity SDK
    hook points plus stop (supporting both direct primitives and types.ToolCall /
    types.StopArgs instances), decouples string-only post_turn from cumulative
    conversation.total_usage metering, and wires LocalAgentConfig via sdk_hook_adapters.
"""

from __future__ import annotations

import importlib.util, sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from sdk_hook_adapters import build_live_sdk_config, unpack_stop_args, unpack_tool_call  # noqa: E402
from sdk_path_guard import ALLOWED_READONLY_TOOLS, safe_home_posix, validate_readonly_tool_args  # noqa: E402
from sdk_scrub_and_budget import VertexAuditBudgetMeter, scrub_inv01_payload  # noqa: E402

__all__ = ("ALLOWED_READONLY_TOOLS", "HeadlessAuditHooks", "build_sdk_audit_config")


class HeadlessAuditHooks:
    """Deterministic 9-hook + stop security harness for headless Antigravity SDK audit sessions."""

    def __init__(self, workspace_root: Path, meter: VertexAuditBudgetMeter | None = None, max_continuations: int = 2) -> None:
        """Bind immutable resolved workspace_root and VertexAuditBudgetMeter."""
        self.workspace_root = Path(workspace_root).resolve()
        self.meter = VertexAuditBudgetMeter() if meter is None else meter
        self.max_continuations = int(max_continuations)
        self.events: list[dict[str, Any]] = []

    def on_session_start(self) -> dict[str, Any]:
        """Initialize headless session audit trail and assert read-only workspace binding."""
        rec = {"event": "on_session_start", "workspace": self.workspace_root.as_posix(), "budget": self.meter.snapshot()}
        self.events.append(rec)
        return rec

    def on_session_end(self) -> dict[str, Any]:
        """Flush final redacted UsageMetadata summary and clear ephemeral event buffers."""
        rec = {"event": "on_session_end", "recorded_events": len(self.events), "budget": self.meter.snapshot()}
        self.events.clear()
        return rec

    def pre_turn(self, prompt: str) -> dict[str, Any]:
        """Gate turn start on Vertex budget ceiling and scrub/wrap prompt in <untrusted_evidence>."""
        ok, reason = self.meter.can_start_turn()
        return {"allow": ok, "reason": reason, "transformed_prompt": scrub_inv01_payload(prompt, wrap_xml=True) if ok else ""}

    def post_turn(self, response_text: str, usage: Any = None, failed: bool = False) -> dict[str, Any]:
        """Scrub response text; charge UsageMetadata only when usage is supplied or failed=True."""
        snap = self.meter.snapshot() if (usage is None and not failed) else self.meter.record_usage(usage=usage, failed=failed)
        is_err = False if (usage is None and not failed) else (failed or snap["zero_usage_failures"] > 0)
        return {"status": "ERROR" if is_err else "OK", "response_text": scrub_inv01_payload(response_text, wrap_xml=False), "budget": snap}

    def record_total_usage(self, total_usage: Any, failed: bool = False) -> dict[str, Any]:
        """Compute per-turn token deltas from cumulative conversation.total_usage and update meter."""
        if total_usage is None:
            return self.meter.record_usage(usage=None, failed=True)
        prev = self.meter.snapshot()
        g = lambda k: int((total_usage.get(k, 0) if isinstance(total_usage, dict) else getattr(total_usage, k, 0)) or 0)
        delta = {"prompt_token_count": max(0, g("prompt_token_count") - prev["prompt_tokens"]), "cached_content_token_count": max(0, g("cached_content_token_count") - prev["cached_tokens"]), "candidates_token_count": max(0, g("candidates_token_count") - prev["candidates_tokens"]), "thoughts_token_count": max(0, g("thoughts_token_count") - prev["thoughts_tokens"])}
        return self.meter.record_usage(usage=delta, failed=failed)

    def pre_tool_call_decide(self, tool_call: Any, tool_args: dict[str, Any] | None = None) -> dict[str, Any]:
        """Fail-closed Decide hook accepting (tool_name, tool_args) or types.ToolCall objects."""
        try:
            clean, args_obj, u_err = unpack_tool_call(tool_call, tool_args)
            if u_err or not clean:
                return {"allow": False, "reason": u_err or "Empty tool name denied."}
            if clean not in ALLOWED_READONLY_TOOLS:
                return {"allow": False, "reason": f"Headless SDK policy denies non-read tool '{clean}'."}
            err = validate_readonly_tool_args(clean, args_obj, self.workspace_root)
            return {"allow": False, "reason": err} if err else {"allow": True, "reason": "Allowed read-only workspace tool"}
        except BaseException as exc:
            return {"allow": False, "reason": f"Fail-closed Decide exception: {type(exc).__name__}"}

    def post_tool_call(self, tool_output: str) -> str:
        """Transform tool outputs via INV-01 scrubbing and <untrusted_evidence> wrapping."""
        return scrub_inv01_payload(tool_output, wrap_xml=True)

    def on_tool_error(self, error: BaseException | str) -> str:
        """Scrub stack traces, home paths, keys, and billing IDs before error re-ingestion."""
        self.meter.record_usage(usage=None, failed=True)
        raw, home = str(error), safe_home_posix()
        if home:
            raw = raw.replace(home, "[REDACTED_HOME]").replace(home.replace("/", "\\"), "[REDACTED_HOME]")
        return scrub_inv01_payload(raw, wrap_xml=True)

    def on_interaction(self, interaction_spec: Any = None) -> dict[str, Any]:
        """Reject interactive human-trust prompts in headless automated security runs (ASI09)."""
        return {"allow": False, "responses": [], "reason": "Interactive prompts disabled in headless audit mode."}

    def on_compaction(self, compacted_summary: str) -> str:
        """Re-apply INV-01 scrubbing and XML isolation across compacted context summaries."""
        return scrub_inv01_payload(compacted_summary, wrap_xml=True)

    def stop(self, stop_input: Any = 0, response_text: str = "", continue_reason: str | None = "") -> dict[str, Any]:
        """Accept int or types.StopArgs and enforce ALLOW_STOP on budget/count limits or empty reasons."""
        cnt, _, c_reason = unpack_stop_args(stop_input, response_text, continue_reason)
        ok, _ = self.meter.can_start_turn()
        reason_txt = str(c_reason or "").strip()
        bad_cnt = isinstance(cnt, bool) or not isinstance(cnt, int) or cnt < 0
        if not ok or bad_cnt or cnt >= self.max_continuations or not reason_txt:
            return {"decision": "ALLOW_STOP", "reason": "Stop condition satisfied"}
        return {"decision": "CONTINUE", "reason": scrub_inv01_payload(reason_txt, wrap_xml=False)}


def _probe_sdk() -> bool:
    """Safely check whether google.antigravity is importable without raising on missing parent pkg."""
    try:
        return bool(importlib.util.find_spec("google.antigravity"))
    except (ImportError, ValueError):
        return "google.antigravity" in sys.modules


def build_sdk_audit_config(workspace_root: Path, project_id: str = "gia-secops-sentinel", warn_usd: float = 5.0, cap_usd: float = 10.0) -> dict[str, Any]:
    """Build a Vertex ADC headless audit spec and instantiate LocalAgentConfig when google.antigravity is available."""
    meter = VertexAuditBudgetMeter(warn_usd=warn_usd, cap_usd=cap_usd)
    harness = HeadlessAuditHooks(workspace_root=workspace_root, meter=meter)
    dials = {"max_model_calls": 12, "max_tool_calls": 30, "max_input_tokens": 120_000, "max_output_tokens": 16_000, "max_total_tokens": 136_000}
    denied, allowed = ["run_command", "write_file", "edit_file", "create_file"], sorted(ALLOWED_READONLY_TOOLS)
    sdk_ok = _probe_sdk()
    sdk_cfg = build_live_sdk_config(harness, project_id, dials, denied, allowed) if sdk_ok else None
    return {"sdk_installed": sdk_ok, "sdk_config": sdk_cfg, "vertex": True, "project": project_id, "location": "global", "budget_config": dials, "allowed_tools": allowed, "denied_tools": denied, "hooks": harness, "meter": meter}
