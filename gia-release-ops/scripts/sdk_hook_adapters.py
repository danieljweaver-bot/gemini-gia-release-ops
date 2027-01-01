"""Live google.antigravity async @hooks.<phase>, ToolCall/StopArgs, and policy adapter (BUILD-04).

Behavior:
    Unpacks types.ToolCall (failing closed when dict args are absent) and types.StopArgs,
    wraps HeadlessAuditHooks methods in async @hooks.<phase> callbacks returning
    types.HookResult, types.QuestionHookResult, and types.StopHookResult, and wires
    policy.workspace_only([workspace_root]) on google.antigravity.LocalAgentConfig.
"""

from __future__ import annotations

import importlib
from typing import Any

__all__ = ("build_live_sdk_config", "unpack_stop_args", "unpack_tool_call")


def unpack_tool_call(tool_call: Any, tool_args: dict[str, Any] | None = None) -> tuple[str | None, dict[str, Any] | None, str | None]:
    """Extract (tool_name, args_dict, error) from (str, dict) or a types.ToolCall instance."""
    if isinstance(tool_call, str):
        return tool_call.strip(), tool_args, None
    raw_name = getattr(tool_call, "name", None)
    if not isinstance(raw_name, str) or not raw_name.strip():
        return None, None, "Fail-closed: ToolCall missing string name."
    has_a, has_b = hasattr(tool_call, "args"), hasattr(tool_call, "arguments")
    if not (has_a or has_b):
        return None, None, "Fail-closed: ToolCall missing dict args attribute."
    args_obj = getattr(tool_call, "args") if has_a else getattr(tool_call, "arguments")
    if not isinstance(args_obj, dict):
        return None, None, "Fail-closed: ToolCall args must be a dict."
    return raw_name.strip(), args_obj, None


def unpack_stop_args(stop_input: Any, response_text: str = "", continue_reason: str | None = "") -> tuple[Any, str, str | None]:
    """Extract (continuation_count, response_text, continue_reason) from int or types.StopArgs."""
    if not isinstance(stop_input, (int, bool)) and stop_input is not None and hasattr(stop_input, "continuation_count"):
        return (
            getattr(stop_input, "continuation_count", -1),
            str(getattr(stop_input, "response_text", response_text) or ""),
            getattr(stop_input, "continue_reason", continue_reason),
        )
    return stop_input, response_text, continue_reason


def build_live_sdk_config(harness: Any, project_id: str, dials: dict[str, int], denied: list[str], allowed: list[str]) -> Any:
    """Instantiate google.antigravity.LocalAgentConfig with real async hook and policy contracts."""
    agy = importlib.import_module("google.antigravity")
    hk = importlib.import_module("google.antigravity.hooks.hooks")
    pol = importlib.import_module("google.antigravity.hooks.policy")
    ws_list = [str(harness.workspace_root)]
    b_cfg = agy.types.BudgetConfig(**dials)
    policies = [pol.confirm_run_command(), pol.workspace_only(ws_list), *(pol.deny(t) for t in denied), *(pol.allow(t) for t in allowed), pol.deny_all()]

    @hk.on_session_start
    async def on_start() -> None:
        harness.on_session_start()

    @hk.on_session_end
    async def on_end() -> None:
        harness.on_session_end()

    @hk.pre_turn
    async def pre_turn(data: str) -> Any:
        return agy.types.HookResult(allow=bool(harness.pre_turn(data)["allow"]))

    @hk.post_turn
    async def post_turn(data: str) -> None:
        harness.post_turn(data)

    @hk.pre_tool_call_decide
    async def pre_tool(data: Any) -> Any:
        return agy.types.HookResult(allow=bool(harness.pre_tool_call_decide(data)["allow"]))

    @hk.post_tool_call
    async def post_tool(data: Any) -> str:
        return harness.post_tool_call("" if data is None else str(data))

    @hk.on_tool_error
    async def on_error(data: Exception) -> str:
        return harness.on_tool_error(data)

    @hk.on_interaction
    async def on_interact(data: Any) -> Any:
        harness.on_interaction(data)
        return agy.types.QuestionHookResult(responses=[])

    @hk.on_compaction
    async def on_compact(data: Any) -> str:
        return harness.on_compaction("" if data is None else str(data))

    @hk.stop
    async def on_stop(data: Any) -> Any:
        res = harness.stop(data)
        if res["decision"] == "CONTINUE":
            return agy.types.StopHookResult(decision=agy.types.StopDecision.CONTINUE, reason=res["reason"])
        return agy.types.StopHookResult(decision=agy.types.StopDecision.ALLOW_STOP)

    hook_objs = [on_start, on_end, pre_turn, post_turn, pre_tool, post_tool, on_error, on_stop, on_compact, on_interact]
    return agy.LocalAgentConfig(vertex=True, project=project_id, location="global", workspaces=ws_list, budget_config=b_cfg, policies=policies, hooks=hook_objs)
