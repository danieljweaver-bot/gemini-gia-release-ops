"""BUILD-03 Starter Tier production firewall preventing shadow deploys on GIA and Sentinel.

Behavior:
    Uses shell_lexer.unwrap_segments to block Antigravity Apps / GCP Starter Tier
    Cloud Run or Firebase deployments targeting gemini-investment-advisor or
    gia-secops-sentinel, while permitting synthetic sandboxes such as crucible-sandbox.
"""

from __future__ import annotations

import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from shell_lexer import tokenize_command, unwrap_segments  # noqa: E402

__all__ = ("check_starter_tier_firewall", "tokenize_command", "unwrap_segments")

_PROD_TARGETS = ("gemini-investment-advisor", "gia-secops-sentinel", "advisor-api", "sentinel-cell")
_STARTER_FLAGS = ("--no-build", "--run-upload", "--base-image", "google/system:managedby/gcp-saas")


def check_starter_tier_firewall(command: str, cwd: str = "") -> str | None:
    """Deny Antigravity Apps / Starter Tier Cloud Run or Firebase deploys outside synthetic sandboxes."""
    try:
        segs = unwrap_segments(command)
    except ValueError as exc:
        return f"BUILD-03 Firewall fail-closed command parse: {exc}"
    cwd_low, cmd_low = cwd.replace("\\", "/").lower(), command.replace("\\", "/").lower()
    hits_prod = any(t in cmd_low or t in cwd_low for t in _PROD_TARGETS)
    in_sandbox = "crucible-sandbox" in cwd_low or "crucible-starter" in cmd_low
    for seg in segs:
        joined, stem = " ".join(seg), Path(seg[0].replace("\\", "/")).stem.lower()
        if stem == "gcloud" and "onboarding" in seg and "express" in seg and (hits_prod or not in_sandbox):
            return "BUILD-03 Firewall: GCP Express Starter Tier onboarding is prohibited outside crucible-sandbox."
        if hits_prod and stem == "firebase" and "deploy" in seg[1:]:
            return "BUILD-03 Firewall: Firebase / Antigravity Apps deploy is prohibited for GIA and SecOps Sentinel."
        if hits_prod and stem == "gcloud" and "run" in seg and "deploy" in seg and any(f in joined for f in _STARTER_FLAGS):
            return "BUILD-03 Firewall: Starter Tier Cloud Run (--no-build/--run-upload) is blocked on GIA and Sentinel; use Option 4C OIDC/Terraform."
    return None
