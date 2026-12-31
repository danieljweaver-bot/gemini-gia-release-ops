"""Hermetic unit tests for ops_cockpit_data (BUILD-01, including BF-U-SESS1-01 aar_lessons parity)."""

from __future__ import annotations

import shutil, sqlite3, sys, tempfile, unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / "gia-release-ops" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import ops_cockpit_data as data  # noqa: E402


class OpsCockpitDataTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="gia_cockpit_test_"))
        for name in data.WORKSPACE_REPOS:
            tdir = self.tmp / name / "team"
            tdir.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(str(tdir / "state.db"))
            try:
                conn.executescript(
                    "CREATE TABLE queue (id INTEGER PRIMARY KEY, status TEXT);"
                    "CREATE TABLE aar_lessons (id INTEGER PRIMARY KEY, status TEXT);"
                    "CREATE TABLE lanes (id INTEGER PRIMARY KEY, status TEXT);"
                )
                if name == "crucible-sandbox":
                    conn.execute("INSERT INTO queue (status) VALUES ('OPEN'), ('OPEN'), ('RESOLVED');")
                if name == "gia-release-ops-plugin":
                    conn.execute("INSERT INTO queue (status) VALUES ('OPEN');")
                    conn.execute("INSERT INTO aar_lessons (status) VALUES ('OPEN'), ('CLOSED');")
                    conn.execute("INSERT INTO lanes (status) VALUES ('COMPLETED');")
                conn.commit()
            finally:
                conn.close()

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_dryrun_command_never_emits_execute_and_rejects_unknown_mode(self) -> None:
        for mode in data.EMERGENCY_MODES:
            cmd = data.build_dryrun_command(mode)
            self.assertIn("-DryRun", cmd)
            self.assertNotIn("-Execute", cmd)
        with self.assertRaises(ValueError):
            data.build_dryrun_command("DropDatabase")

    def test_snapshot_aggregates_canonical_aar_lessons_and_live_repo_state(self) -> None:
        snap = data.collect_cockpit_snapshot(self.tmp, selected_mode="RollbackCrs422", env={})
        self.assertTrue(all(r["online"] for r in snap["blackboards"]))
        self.assertEqual(snap["totals"]["open_escalations"], 3)
        self.assertEqual(snap["totals"]["open_lessons"], 1)
        self.assertIn("-Mode RollbackCrs422 -DryRun", snap["emergency_preview"]["dryrun_command"])

        live_row = data.read_repo_blackboard(REPO_ROOT)
        self.assertTrue(live_row["online"])
        self.assertGreaterEqual(live_row["completed_lanes"], 1)
        self.assertGreaterEqual(live_row["open_escalations"], 1)

        snap_ios = data.collect_cockpit_snapshot(self.tmp, env={"AGY_REMOTE_CLIENT": "ios"})
        self.assertTrue(snap_ios["mobile_lock"]["locked"])
        self.assertEqual(snap_ios["mobile_lock"]["badge"], "LOCKED")


if __name__ == "__main__":
    unittest.main()
