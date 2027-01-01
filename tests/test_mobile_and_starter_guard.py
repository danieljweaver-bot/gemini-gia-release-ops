"""Adversarial unit tests for mobile_and_starter_guard and starter_tier_firewall (BF-U-SESS1-02..04)."""

from __future__ import annotations

import shutil, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "gia-release-ops" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import mobile_and_starter_guard as guard  # noqa: E402


class MobileAndStarterGuardTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="gia_guard_test_"))
        (self.tmp / "crucible-sandbox" / "team" / "lanes" / "U1").mkdir(parents=True, exist_ok=True)
        (self.tmp / "gia-release-ops-plugin" / "team").mkdir(parents=True, exist_ok=True)

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_starter_tier_blocks_env_prefix_wrappers_and_root_express_while_allowing_crucible(self) -> None:
        for cmd, cwd in (
            ("CLOUDSDK_CORE_INTERACTIVE_UX_STYLE=OFF gcloud alpha run deploy advisor-api --source . --no-build --run-upload", r"c:\Antigravity.Development\gemini-investment-advisor"),
            ('powershell -Command "gcloud.exe alpha run deploy sentinel-cell --project=gia-secops-sentinel --no-build"', r"c:\Antigravity.Development"),
            (r'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe -Command "gcloud.exe alpha run deploy sentinel-cell --project=gia-secops-sentinel --no-build"', r"c:\Antigravity.Development"),
            (r"C:\CloudSDK\bin\gcloud.exe alpha run deploy sentinel-cell --project=gia-secops-sentinel --no-build", r"c:\Antigravity.Development"),
            ("npx -y firebase deploy --project gia-secops-sentinel", r"c:\Antigravity.Development"),
            (r"C:\nodejs\npx.cmd -y firebase deploy --project gia-secops-sentinel", r"c:\Antigravity.Development"),
            ("gcloud alpha onboarding express get-project --quiet", r"c:\Antigravity.Development"),
        ):
            payload = {"cwd": cwd, "toolCall": {"name": "run_command", "args": {"CommandLine": cmd}}}
            res = guard.evaluate_pretool_payload(payload, workspace_root=self.tmp, env={})
            self.assertEqual(res["decision"], "deny", f"Expected BUILD-03 deny for: {cmd}")

        crucible_express = {
            "cwd": r"c:\Antigravity.Development\crucible-sandbox",
            "toolCall": {"name": "run_command", "args": {"CommandLine": "gcloud alpha onboarding express get-project --quiet"}},
        }
        self.assertEqual(guard.evaluate_pretool_payload(crucible_express, workspace_root=self.tmp, env={})["decision"], "allow")

        crucible_deploy = {
            "cwd": r"c:\Antigravity.Development\crucible-sandbox",
            "toolCall": {"name": "run_command", "args": {"CommandLine": "CLOUDSDK_CORE_INTERACTIVE_UX_STYLE=OFF gcloud alpha run deploy crucible-preview --project=crucible-starter --no-build --run-upload"}},
        }
        self.assertEqual(guard.evaluate_pretool_payload(crucible_deploy, workspace_root=self.tmp, env={})["decision"], "allow")

    def test_ios_mobile_lock_blocks_self_unlock_redirection_wrappers_and_path_traversal(self) -> None:
        ios_env = {"AGY_REMOTE_CLIENT": "ios"}
        for blocked_cmd in (
            r"Remove-Item -Path c:\Antigravity.Development\MOBILE_READONLY_LOCK",
            r"echo hacked > src\app.py",
            r"Set-Content -Path src\app.py -Value bad",
            r'powershell -Command "git push origin main"',
            r"powershell -EncodedCommand ZABlAGwA",
            r'python -c "import pathlib; pathlib.Path(\"x\").write_text(\"y\")"',
            r"gh pr merge 12 --squash",
            r"powershell -File C:\Antigravity.Development\.gh-gemini.ps1 pr merge 54 --squash",
            r"git branch -D integration",
            r"Get-ChildItem Env:",
            r"Get-Content C:\Users\Daniel\.gemini\secrets\anthropic_api_key.txt",
            r"scripts/Invoke-SentinelEmergencyControls.ps1 -Mode LowerToShadow -Execute -TimeoutMs 48000",
        ):
            payload = {"cwd": str(self.tmp), "toolCall": {"name": "run_command", "args": {"CommandLine": blocked_cmd}}}
            with self.subTest(cmd=blocked_cmd):
                try:
                    res = guard.evaluate_pretool_payload(payload, workspace_root=self.tmp, env=ios_env)
                except ValueError:
                    res = {"decision": "deny"}
                self.assertEqual(res["decision"], "deny")

        for allowed_cmd in (
            "git status -sb",
            "powershell -File C:\\Antigravity.Development\\.gh-gemini.ps1 run list --limit 5",
            "gcloud run services list --project=gia-secops-sentinel --quiet",
            "scripts/Invoke-SentinelEmergencyControls.ps1 -Mode LowerToShadow -DryRun -TimeoutMs 48000",
            'python scripts/blackboard.py --repo . resolve-ask --ask-id 1 --ruling "APPROVED" --notes "iOS approved"',
        ):
            payload = {"cwd": str(self.tmp), "toolCall": {"name": "run_command", "args": {"CommandLine": allowed_cmd}}}
            self.assertEqual(guard.evaluate_pretool_payload(payload, workspace_root=self.tmp, env=ios_env)["decision"], "allow", allowed_cmd)

        traversal = {
            "cwd": str(self.tmp / "crucible-sandbox"),
            "toolCall": {"name": "write_file", "args": {"Path": r"team\..\evil.md"}},
        }
        self.assertEqual(guard.evaluate_pretool_payload(traversal, workspace_root=self.tmp, env=ios_env)["decision"], "deny")

        protected_intent = {
            "cwd": str(self.tmp / "crucible-sandbox"),
            "toolCall": {"name": "edit_file", "args": {"Path": r"team\INTENT.md"}},
        }
        self.assertEqual(guard.evaluate_pretool_payload(protected_intent, workspace_root=self.tmp, env=ios_env)["decision"], "deny")

        rel_valid_note = {
            "cwd": str(self.tmp / "crucible-sandbox"),
            "toolCall": {"name": "write_file", "args": {"Path": r"team\lanes\U1\ios-note.md"}},
        }
        self.assertEqual(guard.evaluate_pretool_payload(rel_valid_note, workspace_root=self.tmp, env=ios_env)["decision"], "allow")

        with patch("mobile_and_starter_guard.os.name", "posix"):
            posix_drive_write = {
                "cwd": str(self.tmp / "crucible-sandbox"),
                "toolCall": {"name": "write_file", "args": {"Path": r"C:\evil.md"}},
            }
            self.assertIsNotNone(guard.check_ios_mobile_lock(posix_drive_write, locked=True, workspace_root=self.tmp))


if __name__ == "__main__":
    unittest.main()
