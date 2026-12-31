"""Hermetic JSON-RPC 2.0 unit tests for ops_cockpit_mcp_server (BUILD-01)."""

from __future__ import annotations

import json, os, sys, tempfile, unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "gia-release-ops" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import ops_cockpit_mcp_server as srv  # noqa: E402


class OpsCockpitMcpServerTests(unittest.TestCase):
    def test_initialize_declares_tools_and_resources_capabilities(self) -> None:
        resp = srv.parse_and_dispatch_line(json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize"}))
        self.assertIsNotNone(resp)
        caps = resp["result"]["capabilities"]
        self.assertIn("tools", caps)
        self.assertIn("resources", caps)

    def test_tools_list_exposes_aux_pane_global_and_app_only_visibility(self) -> None:
        resp = srv.parse_and_dispatch_line(json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}))
        tools = {t["name"]: t for t in resp["result"]["tools"]}
        self.assertEqual(tools["open_secops_cockpit"]["_meta"]["ui"]["resourceUri"], srv.APP_URI)
        eps = tools["open_secops_cockpit"]["_meta"]["com.google.antigravity/ui"]["entrypoints"]
        self.assertEqual({e["type"] for e in eps}, {"aux_pane", "global"})
        self.assertEqual(tools["cockpit_refresh_snapshot"]["_meta"]["ui"]["visibility"], ["app"])

    def test_empty_args_entrypoint_call_returns_structured_content_under_1mib(self) -> None:
        resp = srv.parse_and_dispatch_line(
            json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "open_secops_cockpit", "arguments": {}}})
        )
        res = resp["result"]
        self.assertFalse(res.get("isError", False))
        self.assertIn("structuredContent", res)
        self.assertLess(len(json.dumps(res)), 1024 * 1024)
        self.assertNotIn("-Execute", res["structuredContent"]["emergency_preview"]["dryrun_command"])

    def test_resources_read_enforces_zero_egress_csp_and_malformed_json_recovers(self) -> None:
        with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as fh:
            fh.write("<!doctype html><title>Cockpit</title>")
            tmp_html = fh.name
        old_env = os.environ.get("GIA_COCKPIT_UI_HTML")
        os.environ["GIA_COCKPIT_UI_HTML"] = tmp_html
        try:
            resp = srv.parse_and_dispatch_line(
                json.dumps({"jsonrpc": "2.0", "id": 4, "method": "resources/read", "params": {"uri": srv.APP_URI}})
            )
            item = resp["result"]["contents"][0]
            self.assertEqual(item["mimeType"], "text/html;profile=mcp-app")
            self.assertEqual(item["_meta"]["ui"]["csp"]["connectDomains"], [])
        finally:
            if old_env is None:
                os.environ.pop("GIA_COCKPIT_UI_HTML", None)
            else:
                os.environ["GIA_COCKPIT_UI_HTML"] = old_env
            Path(tmp_html).unlink(missing_ok=True)

        bad = srv.parse_and_dispatch_line("{not-json")
        self.assertEqual(bad["error"]["code"], -32700)


if __name__ == "__main__":
    unittest.main()
