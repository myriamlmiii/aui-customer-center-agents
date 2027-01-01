import json
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier

from handoff import CASES, DATA, claim, connect, finish, inbox, submit


class HandoffTests(unittest.TestCase):
    def setUp(self):
        self.db = connect()
        self.addCleanup(self.db.close)

    def test_full_fixture_is_idempotent_and_sorted(self):
        for key in CASES:
            self.assertTrue(submit(self.db, key))
            self.assertFalse(submit(self.db, key))
        items = list(inbox(self.db))
        self.assertEqual([t["state"] for t in items], ["review"] * 6 + ["draft"] * 12)
        by_id = {t["case_id"]: t for t in items}
        for case in DATA["questions"]:
            row = by_id[case["id"]]
            self.assertEqual(row["state"], case["expected_route"])
            if case["gold"]:
                self.assertIn(row["source"], case["gold"])
                self.assertEqual(row["draft"], DATA["docs"][row["source"]])
            else:
                self.assertIsNone(row["source"])
                self.assertIsNone(row["draft"])

    def test_no_raw_enquiry_in_queue_or_export(self):
        submit(self.db, "q16")
        self.assertNotIn(CASES["q16"], "".join(self.db.iterdump()))
        self.assertNotIn(CASES["q16"], json.dumps(list(inbox(self.db))))

    def test_redelivery_does_not_reopen_or_reassign(self):
        submit(self.db, "q16")
        self.assertFalse(finish(self.db, "q16", "A"))
        self.assertTrue(claim(self.db, "q16", "A"))
        self.assertFalse(submit(self.db, "q16"))
        self.assertFalse(claim(self.db, "q16", "B"))
        self.assertFalse(finish(self.db, "q16", "B"))
        self.assertTrue(finish(self.db, "q16", "A"))
        self.assertFalse(submit(self.db, "q16"))
        self.assertEqual(list(inbox(self.db)), [])

    def test_simultaneous_claims_across_connections(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "queue.sqlite3"
            with closing(connect(path)) as db:
                submit(db, "q8")
            ready = Barrier(2, timeout=5)

            def attempt(worker):
                with closing(connect(path)) as db:
                    ready.wait()
                    return claim(db, "q8", worker)

            with ThreadPoolExecutor(max_workers=2) as pool:
                won = list(pool.map(attempt, ["A", "B"]))
            self.assertEqual(sum(won), 1)
            with closing(connect(path)) as db:
                self.assertEqual(next(inbox(db))["owner"], "A" if won[0] else "B")

    def test_rejects_unknown_cases_and_blank_owners(self):
        with self.assertRaises(KeyError):
            submit(self.db, "unknown")
        with self.assertRaises(ValueError):
            claim(self.db, "q8", "  ")
        self.assertEqual(list(inbox(self.db)), [])
