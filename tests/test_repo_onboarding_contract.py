"""Unit tests for gemini-gia-release-ops Two-Account repository onboarding artifacts."""

import json
from pathlib import Path
import shutil
import subprocess
import unittest

REPO_ROOT = Path(__file__).resolve().parents[1]
WORKFLOW_PATH = REPO_ROOT / ".github" / "workflows" / "ci.yml"
CODEOWNERS_PATH = REPO_ROOT / "CODEOWNERS"
PLUGIN_JSON_PATH = REPO_ROOT / "gia-release-ops" / "plugin.json"
RULESET_PATH = REPO_ROOT / "scripts" / "protect-main-ruleset.json"
INIT_PS1 = REPO_ROOT / "scripts" / "Initialize-GiaReleaseOpsGit.ps1"
ONBOARD_PS1 = REPO_ROOT / "scripts" / "Complete-GiaReleaseOpsOnboarding.ps1"
ROTATE_PS1 = REPO_ROOT / "scripts" / "Rotate-GeminiAgentsPat.ps1"
CRED_HELPER_PS1 = REPO_ROOT.parent / ".git-cred-gemini.ps1"


class RepoOnboardingContractTests(unittest.TestCase):
    """Verify Protect main ruleset, CI check parity, PowerShell AST safety, and L#37/L#56/L#64 guards."""

    def test_ruleset_matches_two_account_governance_and_ci_job_ids(self) -> None:
        raw_rs = RULESET_PATH.read_bytes().replace(b"\r\n", b"\n")
        self.assertNotIn(b"\r", raw_rs)
        rs_txt = raw_rs.decode("utf-8", "strict")
        self.assertTrue(rs_txt.isascii())
        data = json.loads(rs_txt)

        self.assertEqual(data["name"], "Protect main")
        self.assertEqual(data["target"], "branch")
        self.assertEqual(data["enforcement"], "active")
        self.assertEqual(data["bypass_actors"], [])
        self.assertEqual(data["conditions"]["ref_name"]["include"], ["~DEFAULT_BRANCH"])

        by_type = {r["type"]: r for r in data["rules"]}
        self.assertIn("deletion", by_type)
        self.assertIn("non_fast_forward", by_type)
        pr_params = by_type["pull_request"]["parameters"]
        self.assertEqual(pr_params["required_approving_review_count"], 1)
        self.assertTrue(pr_params["dismiss_stale_reviews_on_push"])
        self.assertTrue(pr_params["require_code_owner_review"])
        self.assertTrue(pr_params["require_last_push_approval"])

        checks = by_type["required_status_checks"]["parameters"]["required_status_checks"]
        ci_txt = WORKFLOW_PATH.read_text(encoding="utf-8")
        self.assertIn("actions/setup-python@v5", ci_txt)
        self.assertIn("python-version: '3.13'", ci_txt)
        self.assertEqual([c["context"] for c in checks], ["stage1_source_and_sbom", "stage2_unit_and_integration_tests"])
        for chk in checks:
            self.assertEqual(chk["integration_id"], 15368)
            self.assertIn(f"  {chk['context']}:", ci_txt)

        owners_txt = CODEOWNERS_PATH.read_text(encoding="utf-8")
        for protected in ("/gia-release-ops/plugin.json", "/gia-release-ops/rules/AGENTS.md", "/scripts/"):
            self.assertIn(f"{protected} @danieljweaver-controller", owners_txt)

        plugin_ver = json.loads(PLUGIN_JSON_PATH.read_text(encoding="utf-8"))["version"]
        self.assertIn(f"v{plugin_ver}", ONBOARD_PS1.read_text(encoding="utf-8"))

    def test_powershell_scripts_ast_dryrun_fail_closed_and_l37_secret_hygiene(self) -> None:
        ps_files = [INIT_PS1, ONBOARD_PS1, ROTATE_PS1]
        if CRED_HELPER_PS1.is_file():
            ps_files.append(CRED_HELPER_PS1)

        for fp in ps_files:
            raw = fp.read_bytes().replace(b"\r\n", b"\n")
            self.assertNotIn(b"\r", raw, fp.name)
            txt = raw.decode("utf-8", "strict")
            self.assertTrue(txt.isascii(), fp.name)
            self.assertNotIn("\u2014", txt, fp.name)
            self.assertNotIn("\u2013", txt, fp.name)
            self.assertNotIn("github_pat_", txt, fp.name)
            self.assertNotIn("ghp_", txt, fp.name)

        rot_txt = ROTATE_PS1.read_text(encoding="utf-8")
        self.assertLess(rot_txt.index("try {"), rot_txt.index("Read-Host"))
        self.assertIn("$sec.Length -lt 40", rot_txt)
        self.assertIn("ReadInt16", rot_txt)
        self.assertIn("Move-Item -LiteralPath $tmpPath -Destination $SecretPath -Force", rot_txt)
        self.assertIn("ZeroFreeBSTR", rot_txt)
        self.assertIn("$sec.Dispose()", rot_txt)
        self.assertIn('cmd /c "echo off | clip"', rot_txt)

        onb_txt = ONBOARD_PS1.read_text(encoding="utf-8")
        self.assertLess(onb_txt.index("pr list --repo $Repo --state open"), onb_txt.index("push -u origin integration"))
        self.assertIn('reviewDecision -eq "APPROVED"', onb_txt)

        init_txt = INIT_PS1.read_text(encoding="utf-8")
        self.assertNotIn("Python314", init_txt)
        self.assertIn("Invoke-CheckedGit", init_txt)
        self.assertIn('merge-base --is-ancestor main integration', init_txt)
        self.assertIn('$_.enforcement -eq "active"', init_txt)

        ps_bin = shutil.which("powershell.exe") or shutil.which("pwsh")
        if ps_bin is not None:
            # 1. Real PowerShell Language.Parser AST verification + zero-semicolon check (L#56 45s budget)
            ast_cmd = (
                "$errs = @(); "
                "foreach ($p in @([Console]::In.ReadToEnd() -split \"`r?`n\" | Where-Object { $_ })) { "
                "  $t = $null; $e = $null; "
                "  [void][System.Management.Automation.Language.Parser]::ParseFile($p, [ref]$t, [ref]$e); "
                "  if ($e.Count -gt 0) { $errs += ($e | ForEach-Object { $_.ToString() }) }; "
                "  if (($p -notlike '*.git-cred-gemini.ps1') -and (@($t | Where-Object { $_.Kind -eq [System.Management.Automation.Language.TokenKind]::Semi }).Count -gt 0)) { "
                "    $errs += \"Semicolon token prohibited in $p\" "
                "  } "
                "}; "
                "if ($errs.Count -gt 0) { [Console]::Error.WriteLine(($errs -join \"`n\")); exit 1 }"
            )
            ast_res = subprocess.run(
                [ps_bin, "-NoProfile", "-NonInteractive", "-Command", ast_cmd],
                input="\n".join(str(p) for p in ps_files),
                capture_output=True,
                text=True,
                timeout=45,
                check=False,
            )
            self.assertEqual(ast_res.returncode, 0, ast_res.stderr)

            # 2. DryRun execution with valid temporary stub paths (portable on Linux CI where C:\ is absent)
            stub_gh = RULESET_PATH
            dry = subprocess.run(
                [
                    ps_bin,
                    "-NoProfile",
                    "-NonInteractive",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-File",
                    str(ONBOARD_PS1),
                    "-GhWrapper",
                    str(stub_gh),
                    "-CredHelper",
                    str(RULESET_PATH.as_posix()),
                    "-DryRun",
                ],
                capture_output=True,
                text=True,
                timeout=45,
                check=True,
            )
            payload = json.loads(dry.stdout)
            self.assertEqual(payload["mode"], "DRY_RUN")
            self.assertEqual(payload["repo"], "danieljweaver-bot/gemini-gia-release-ops")
            self.assertEqual(payload["controller_login"], "danieljweaver-controller")

            # 3. Fail-closed behavioral verification of .git-cred-gemini.ps1 when present on workstation
            if CRED_HELPER_PS1.is_file():
                for bad_stdin in (
                    "protocol=https\nhost=github.com\n\n",
                    "protocol=http\nhost=github.com\npath=danieljweaver-bot/gemini-gia-release-ops.git\n\n",
                    "protocol=https\nhost=evil.example\npath=danieljweaver-bot/gemini-gia-release-ops.git\n\n",
                    "protocol=https\nhost=github.com\npath=danieljweaver-bot/unlisted-repo.git\n\n",
                ):
                    res = subprocess.run(
                        [ps_bin, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(CRED_HELPER_PS1), "get"],
                        input=bad_stdin,
                        capture_output=True,
                        text=True,
                        timeout=45,
                        check=True,
                    )
                    self.assertEqual(res.stdout, "")

    def test_learned_skill_guardrails_and_zero_dash_hygiene(self) -> None:
        skills_dir = REPO_ROOT / "gia-release-ops" / "skills"
        cockpit_skill = skills_dir / "ios-remote-and-cockpit" / "SKILL.md"
        pr_skill = skills_dir / "two-account-pr-release" / "SKILL.md"
        for sp in (cockpit_skill, pr_skill):
            raw = sp.read_bytes().replace(b"\r\n", b"\n")
            self.assertNotIn(b"\r", raw, sp.name)
            txt = raw.decode("utf-8", "strict")
            self.assertTrue(txt.isascii(), sp.name)
            self.assertNotIn("\u2014", txt, sp.name)
            self.assertNotIn("\u2013", txt, sp.name)
        cockpit_txt = cockpit_skill.read_text(encoding="utf-8")
        for needle in ("open_secops_cockpit", "GetSidecars", "StopHookResult", "BuiltinTools.FINISH", "len(parsed.netloc) == 2"):
            self.assertIn(needle, cockpit_txt)
        pr_txt = pr_skill.read_text(encoding="utf-8")
        for needle in ("gemini-gia-release-ops", "Rotate-GeminiAgentsPat.ps1", "credential.usehttppath", "TokenKind::Semi"):
            self.assertIn(needle, pr_txt)


if __name__ == "__main__":
    unittest.main()
