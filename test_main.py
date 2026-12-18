import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent


class CLI(unittest.TestCase):
    def run_case(self, update=None, raw=None):
        doc = json.loads((HERE / "demo.json").read_text())
        doc.update(update or {})
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "input.json"
            path.write_text(json.dumps(doc) if raw is None else raw)
            return subprocess.run([sys.executable, HERE / "main.py", path],
                                  capture_output=True, text=True)

    def test_demo(self):
        r = self.run_case()
        self.assertEqual(r.returncode, 1)
        d = json.loads(r.stdout)
        self.assertEqual([x["net"] for x in d["timeline"]], [15, 7, -7, 3])
        self.assertEqual((d["first_shortfall_day"], d["minimum_units"],
                          d["rounded_units"], d["order_cents"],
                          d["excluded_inbound_units"]), (3, 7, 12, 8400, 30))

    def test_equal_limit(self):
        r = self.run_case({"approval_cents": 8400})
        self.assertEqual(r.returncode, 0)
        self.assertEqual(json.loads(r.stdout)["status"], "REVIEW")

    def test_no_reorder(self):
        r = self.run_case({"on_hand": 35})
        self.assertEqual(r.returncode, 0)
        self.assertIsNone(json.loads(r.stdout)["first_shortfall_day"])

    def test_arrivals_before_same_day_demand(self):
        r = self.run_case({"on_hand": 0, "demand": [2], "inbound": [
            dict(id="one", day=1, units=2, confirmed=True)]})
        self.assertEqual(json.loads(r.stdout)["status"], "NO_REORDER")

    def test_future_inbound_excluded(self):
        r = self.run_case({"demand": [10]})
        self.assertEqual(json.loads(r.stdout)["excluded_inbound_units"], 56)

    def test_duplicate_inbound(self):
        order = dict(id="duplicate", day=1, units=1, confirmed=True)
        self.assertEqual(self.run_case({"inbound": [order, order]}).returncode, 2)

    def test_invalid_inputs(self):
        for raw in ("{", '{"x":1,"x":2}', "[" * 1500 + "]" * 1500):
            r = self.run_case(raw=raw)
            self.assertEqual((r.returncode, r.stdout), (2, ""))
            self.assertNotIn("Traceback", r.stderr)

    def test_invalid_quantities(self):
        for change in ({"on_hand": True}, {"case_pack": 0}, {"demand": [-1]},
                       {"unit_cents": 1.5}, {"approval_cents": -1}):
            self.assertEqual(self.run_case(change).returncode, 2)
