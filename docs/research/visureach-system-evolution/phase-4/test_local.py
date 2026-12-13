"""Check derived totals and incomplete or inconsistent records against an actual local rerun."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

from check_local import check


class Accounting(unittest.TestCase):
    rows = None

    def setUp(self):
        if self.rows is None:
            self.skipTest("pass a trials.py --detail output to test_local.py")

    def test_local_report(self):
        result = check(iter(self.rows))
        self.assertEqual(result["verified_trials"], 40 * result["repeats"])

    def test_inconsistent_reports(self):
        for mutate in (
            lambda rows: rows.pop(1),
            lambda rows: rows.append(rows[1]),
            lambda rows: rows[1]["result"].update(unseen_runs=[[-1, -1]]),
            lambda rows: rows[1]["result"]["cost"].update(images=0),
            lambda rows: rows[1]["result"].update(proof=[-1]),
            lambda rows: rows[-1]["medians"].update(tool_ms=-1),
        ):
            data = deepcopy(self.rows)
            mutate(data)
            with self.assertRaises(ValueError):
                check(iter(data))


if __name__ == "__main__":
    with Path(sys.argv.pop(1)).open(encoding="utf8") as file:
        Accounting.rows = list(map(json.loads, file))
    unittest.main()
