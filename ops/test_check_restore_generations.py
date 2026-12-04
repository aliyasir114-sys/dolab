"""Tests of ops/check_restore_generations.py (notice #95): run with python -m unittest."""

import json
import unittest
from pathlib import Path

from check_restore_generations import check, check_new

ONE = [{"date": "2027-01-10", "backup_id": "snap-2027-01-09", "generation": 1}]
TWO = ONE + [{"date": "2027-03-02", "backup_id": "snap-2027-03-01", "generation": 2}]


def text(entries) -> str:
    return json.dumps(entries)


class AppendOnly(unittest.TestCase):
    def test_the_register_in_the_repository_is_valid(self):
        register = Path(__file__).with_name("restore-generations.json").read_text(encoding="utf-8")
        self.assertEqual(check(None, register), [])

    def test_appending_with_a_higher_generation_is_allowed(self):
        self.assertEqual(check(text([]), text(ONE)), [])
        self.assertEqual(check(text(ONE), text(TWO)), [])
        self.assertEqual(check(text(ONE), text(ONE)), [])  # unchanged

    def test_the_same_backup_restored_twice_gets_two_generations(self):
        again = ONE + [{"date": "2027-01-11", "backup_id": "snap-2027-01-09", "generation": 2}]
        self.assertEqual(check(text(ONE), text(again)), [])

    def test_removing_editing_or_reordering_is_refused(self):
        for head in ([], [dict(ONE[0], generation=5)], [dict(ONE[0], backup_id="other")], list(reversed(TWO))):
            with self.subTest(head=head):
                self.assertTrue(check(text(TWO if len(head) == 2 else ONE), text(head)))
        self.assertTrue(check(text(TWO), text(ONE)))

    def test_a_generation_not_above_the_previous_one_is_refused(self):
        for generation in (1, 0, -1, 1.5, "2", True):
            bad = ONE + [{"date": "2027-03-02", "backup_id": "snap", "generation": generation}]
            with self.subTest(generation=generation):
                self.assertTrue(check(text(ONE), text(bad)))

    def test_malformed_entries_are_refused(self):
        for entry in ({"date": "2027-1-10", "backup_id": "s", "generation": 1},
                      {"date": "2027-02-30", "backup_id": "s", "generation": 1},
                      {"date": "2027-01-10", "backup_id": "", "generation": 1},
                      {"date": "2027-01-10", "backup_id": "a b", "generation": 1},
                      {"date": "2027-01-10", "generation": 1},
                      {"date": "2027-01-10", "backup_id": "s", "generation": 1, "note": "x"},
                      "2027-01-10"):
            with self.subTest(entry=entry):
                self.assertTrue(check(text([]), text([entry])))

    def test_an_unreadable_or_invalid_base_fails_the_check(self):
        # Copilot's review of #96: append-only cannot be shown against a broken base.
        reordered = [dict(TWO[1], generation=1), dict(TWO[0], generation=2)]
        for base in ("not json", "{}", text([{"date": "x"}]), text(list(reversed(TWO)))):
            with self.subTest(base=base):
                problems = check(base, text(reordered))
                self.assertTrue(problems)
                self.assertIn("the base register is not valid", problems[-1])

    def test_a_new_register_must_start_empty(self):
        self.assertEqual(check_new(text([])), [])
        self.assertTrue(check_new(text(ONE)))
        self.assertTrue(check_new("not json"))

    def test_a_file_that_is_not_a_json_list_is_refused(self):
        self.assertTrue(check(text([]), "{}"))
        self.assertTrue(check(text([]), "not json"))


if __name__ == "__main__":
    unittest.main()
