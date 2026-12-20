import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fake_velrun  # noqa: E402
import velrun_run  # noqa: E402


def run(scenario="pass", pat="good-pat", **extra):
    srv, state = fake_velrun.make(scenario)
    out = tempfile.mkdtemp()
    env = {"VELRUN_URL": f"http://127.0.0.1:{srv.server_port}", "VELRUN_PAT": pat,
           "VELRUN_ORG_ID": "o", "VELRUN_PROJECT_ID": "p", "VELRUN_SUITE_ID": "s",
           "VELRUN_POLL_SEC": "0.05", "OUT_DIR": out}
    env.update(extra)
    lines = []
    code = velrun_run.main(env, log=lines.append)
    srv.shutdown()
    return code, lines, Path(out), state


class Client(unittest.TestCase):
    def test_pass_exits_0_and_saves_reports(self):
        code, lines, out, state = run("pass")
        self.assertEqual(code, 0)
        self.assertTrue((out / "reports" / "R7_US_1_TC_1.html").exists())
        data = json.loads((out / "summary.json").read_text())
        self.assertTrue(data["passed"])
        self.assertEqual(state["seen_auth"], ["Bearer sess-123"])

    def test_failed_test_exits_1(self):
        code, lines, out, _ = run("fail")
        self.assertEqual(code, 1)
        self.assertFalse(json.loads((out / "summary.json").read_text())["passed"])
        self.assertIn("FAIL", (out / "summary.md").read_text())

    def test_refused_token_exits_2(self):
        code, lines, *_ = run("pass", pat="wrong")
        self.assertEqual(code, 2)
        self.assertTrue(any("Token refused" in l for l in lines))

    def test_user_not_allowed_exits_2_with_reason(self):
        code, lines, *_ = run("not_allowed")
        self.assertEqual(code, 2)
        self.assertTrue(any("doesn't have access" in l for l in lines))

    def test_timeout_exits_2(self):
        code, lines, *_ = run("hang", VELRUN_TIMEOUT_MIN="0.01")
        self.assertEqual(code, 2)
        self.assertTrue(any("timed out" in l for l in lines))

    def test_missing_settings_exit_2(self):
        lines = []
        self.assertEqual(velrun_run.main({"VELRUN_URL": "x"}, log=lines.append), 2)
        self.assertTrue(any("missing settings" in l for l in lines))

    def test_token_never_printed(self):
        _, lines, *_ = run("pass")
        self.assertFalse(any("good-pat" in l or "sess-123" in l for l in lines))


if __name__ == "__main__":
    unittest.main()
