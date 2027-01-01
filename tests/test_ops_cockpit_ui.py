"""Hermetic UI contract, CSP, WCAG AAA token, and SEP-1865 handshake tests for ops_cockpit_ui.html."""

from __future__ import annotations

import unittest
from pathlib import Path

UI_HTML = Path(__file__).resolve().parents[1] / "gia-release-ops" / "scripts" / "ops_cockpit_ui.html"


class OpsCockpitUiContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.html = UI_HTML.read_text(encoding="utf-8")

    def test_strict_csp_parent_origin_guard_and_zero_unsafe_sinks(self) -> None:
        self.assertNotRegex(self.html, r"\.innerHTML\s*=")
        self.assertNotRegex(self.html, r"\.outerHTML\s*=")
        self.assertNotRegex(self.html, r"insertAdjacentHTML")
        self.assertNotRegex(self.html, r"\.style\.[a-zA-Z_$]")
        self.assertNotIn('style="', self.html)
        self.assertNotRegex(self.html, r"https?://")
        self.assertNotIn("-Execute", self.html)
        self.assertIn("ev.source !== window.parent", self.html)
        self.assertIn("tbl-wrap", self.html)
        self.assertIn("outline:3px solid var(--ring)", self.html)

    def test_sep1865_host_tokens_testids_and_presbyopia_typography_floor(self) -> None:
        for host_var in (
            "--color-background-primary",
            "--color-background-secondary",
            "--color-background-tertiary",
            "--color-text-primary",
            "--color-text-secondary",
            "--color-border-primary",
            "--color-ring-primary",
            "--color-text-success",
            "--color-text-warning",
            "--color-text-danger",
            "--font-sans",
        ):
            self.assertIn(host_var, self.html)

        for tid in (
            "ios-lock-badge",
            "refresh-btn",
            "soak-metrics",
            "emergency-mode-select",
            "copy-dryrun-btn",
            "dryrun-preview",
            "attach-context-btn",
            "blackboard-table",
            "open-queue-btn",
        ):
            self.assertIn(tid, self.html)

        for rpc_method in (
            "ui/initialize",
            "ui/notifications/initialized",
            "ui/notifications/tool-result",
            "ui/notifications/host-context-changed",
            "com.google.antigravity/toggle-aux-pane",
            "ui/update-model-context",
        ):
            self.assertIn(rpc_method, self.html)

        self.assertIn("min-height:2.75rem", self.html)
        self.assertIn(".875rem", self.html)
        non_empty = [ln for ln in self.html.splitlines() if ln.strip() and not ln.strip().startswith("//")]
        self.assertLessEqual(len(non_empty), 85)


if __name__ == "__main__":
    unittest.main()
