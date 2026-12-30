import json
import unittest
from demo import DATA, ROOT, run, report


class DemoTests(unittest.TestCase):
    def test_decisions(self):
        for row in DATA["questions"]:
            with self.subTest(row=row["id"]):
                result = run(row["query"])
                self.assertEqual(result["route"], row["expected_route"])
                if row["gold"]:
                    self.assertIn(row["gold"][0],result["ranked"])
                else:
                    self.assertEqual(result["ranked"],[])

    def test_traces_exclude_messages(self):
        self.assertNotIn("example.org",json.dumps(run("me@example.org")))
        self.assertIn("threshold",run("unknown"))

    def test_regression(self):
        wanted = json.loads((ROOT/"results.json").read_text())
        for kind in wanted:
            self.assertEqual(report(kind),wanted[kind])

    def test_empty(self):
        self.assertEqual(run("")["route"],"review")
