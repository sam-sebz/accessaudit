"""End-to-end tests: build the weak client environment, audit, remediate, audit again.
Needs a TEST PostgreSQL server (PGHOST/PGPORT/PGUSER as a superuser). Run: python -m unittest -v"""
import json, pathlib, subprocess, unittest
from accessaudit.__main__ import run
from accessaudit.db import query

ROOT = pathlib.Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "config.json").read_text())

def psql_file(name):
    subprocess.run(["psql", "-X", "-q", "-v", "ON_ERROR_STOP=1", "-d", "postgres", "-f", str(ROOT / "sql" / name)],
                   check=True, capture_output=True, text=True)

def by_id(results):
    return {r["id"]: r for r in results}

class AuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        psql_file("01_client_environment.sql")
        cls.before = by_id(run(CFG))
        psql_file("02_remediation.sql")
        cls.after = by_id(run(CFG))

    def accounts(self, results, cid):
        return sorted(e["account"] for e in results[cid]["evidence"])

    def test_unapproved_superuser_found(self):
        self.assertEqual(self.accounts(self.before, "LA-01"), ["legacy_admin"])

    def test_leaver_with_active_login_found(self):
        self.assertEqual(self.accounts(self.before, "LA-02"), ["ex_emp_karthik"])

    def test_login_without_password_found(self):
        self.assertEqual(self.accounts(self.before, "LA-03"), ["report_reader"])

    def test_excessive_write_access_found(self):
        self.assertEqual(self.accounts(self.before, "LA-04"), ["ex_emp_karthik", "finance_team", "intern_priya"])

    def test_approved_users_not_flagged(self):
        flagged = {e.get("account") for r in self.before.values() for e in r["evidence"]}
        self.assertNotIn("dba_ravi", flagged)       # approved superuser
        self.assertNotIn("app_service", flagged)    # approved service account
        self.assertNotIn("analyst_arun", self.accounts(self.before, "LA-04"))  # Finance user, read-only on payroll

    def test_all_controls_fail_before_remediation(self):
        self.assertEqual(sum(r["status"] == "FAIL" for r in self.before.values()), 15)

    def test_remediation_clears_all_but_orphan_reporting_account(self):
        remaining = sorted(cid for cid, r in self.after.items() if r["status"] == "FAIL")
        self.assertEqual(remaining, ["LA-06"])
        self.assertEqual(self.accounts(self.after, "LA-06"), ["report_reader"])

    def test_audit_tool_cannot_modify_the_database(self):
        with self.assertRaises(RuntimeError) as ctx:
            query(CFG["database"], "SELECT nextval('ops.backup_log_run_id_seq') AS changed")  # any write must be refused
        self.assertIn("read-only", str(ctx.exception))

if __name__ == "__main__":
    unittest.main()
