# SPDX-License-Identifier: Apache-2.0
"""Synthetic scenarios, including the CLI error and privacy contract."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

import doorlab


DOORS = {
    "front": {"reader": "G6 Entry", "access": "event.front", "lock": "lock.front"},
    "side": {"reader": "G6 Pro Entry", "access": "event.side", "lock": "lock.side"},
}


def grant(at, door="front", stamp="sample", kind="access_granted", **extra):
    return {"at": at, "entity_id": f"event.{door}", "state": stamp,
            "attributes": {"event_type": kind}, **extra}


def lock(at, door="front", state="unlocked", **extra):
    return {"at": at, "entity_id": f"lock.{door}", "state": state, **extra}


def replay(*events):
    return doorlab.replay({"doors": DOORS, "events": list(events)})


def outcomes(*events):
    return [row["outcome"] for row in replay(*events)]


class ReplayTests(unittest.TestCase):
    def test_isolated_doors_and_equal_stamps(self):
        rows = replay(grant(0), grant(0, "side"), lock(1, "side"))
        self.assertEqual([(r["at"], r["door"], r["outcome"]) for r in rows], [
            (0, "front", "granted"), (0, "side", "granted"),
            (1, "side", "confirmed"), (5, "front", "timeout")])
        self.assertEqual(rows[2]["reader"], "G6 Pro Entry")

    def test_late_feedback_cannot_rewrite_timeout(self):
        self.assertEqual(outcomes(grant(1), lock(7)), ["granted", "timeout", "unlocked"])

    def test_inclusive_feedback_and_age_boundaries(self):
        for at in (0, 5):
            with self.subTest(at=at):
                self.assertEqual(outcomes(grant(0, age=5), lock(at)), ["granted", "confirmed"])

    def test_stale_or_restored_feedback(self):
        self.assertEqual(outcomes(grant(3), lock(4, age=2),
                                  lock(4, attributes={"restored": True})),
                         ["granted", "stale", "ignored", "timeout"])

    def test_denied_cannot_create_a_pending_grant(self):
        self.assertEqual(outcomes(grant(0, kind="access_denied"), lock(0)),
                         ["denied", "unlocked"])

    def test_stale_and_duplicate_do_not_reopen(self):
        self.assertEqual(outcomes(grant(0, age=6), grant(1), lock(2)),
                         ["stale", "duplicate", "unlocked"])
        self.assertEqual(outcomes(grant(0), grant(4), lock(6)),
                         ["granted", "duplicate", "timeout", "unlocked"])

    def test_unavailable_unknown_and_restored_access_ignored(self):
        restored = grant(0)
        restored["attributes"]["restored"] = True
        self.assertEqual(outcomes(restored, grant(1, stamp="unknown"),
                                  grant(2, stamp="unavailable"), grant(3, "other")),
                         ["ignored"] * 4)

    def test_lock_observations_do_not_imply_grant(self):
        states = ["locked", "unknown", "unavailable", "jammed", "unlocked"]
        self.assertEqual(outcomes(grant(0), *(lock(i, state=s) for i, s in enumerate(states))),
                         ["granted", *states])

    def test_pending_replacement_preserves_expiry_order(self):
        rows = replay(grant(0), grant(1, "side"), grant(2, stamp="next"))
        self.assertEqual([r["outcome"] for r in rows],
                         ["granted", "granted", "superseded", "granted", "timeout", "timeout"])
        self.assertEqual([r["at"] for r in rows[-2:]], [6, 7])

    def test_invalid_events(self):
        for event in (None, {}, grant(True), grant(1, age=-1), grant(1, kind="other"),
                      lock(1, state="open"), lock(1, age=False), grant(1, extra=True)):
            with self.subTest(event=event), self.assertRaises(ValueError):
                replay(event)
        with self.assertRaises(ValueError):
            replay(lock(3), grant(2))

    def test_reader_labels_do_not_change_door_matching(self):
        for model in ["G3 Reader Flex", "Intercom", "Lab reader #2", "A" * 80]:
            doors = {key: {**door, "reader": model} for key, door in DOORS.items()}
            rows = doorlab.replay({"doors": doors, "events": [grant(0), lock(1, "side")]})
            self.assertEqual([r["outcome"] for r in rows], ["granted", "unlocked", "timeout"])
            self.assertTrue(all(r["reader"] == model for r in rows))

    def test_invalid_labels(self):
        for label in [None, 7, [], " ", " left", "right ", "a\nb", "\x1b[31m", "A" * 81]:
            with self.subTest(label=label), self.assertRaises(ValueError):
                doorlab.replay({"doors": {"front": {**DOORS["front"], "reader": label}},
                                "events": []})

    def test_invalid_mapping(self):
        for change in ({"lock": "lock.side"}, {"access": "event.side"},
                       {"reader": ""}, {"lock": "sensor.front"}):
            doors = {**DOORS, "front": {**DOORS["front"], **change}}
            with self.subTest(change=change), self.assertRaises(ValueError):
                doorlab.replay({"doors": doors, "events": []})


class CommandTests(unittest.TestCase):
    def run_cli(self, content, *args):
        output = io.StringIO()
        with patch("sys.argv", ["doorlab.py", "scenario.json", *args]), \
             patch("pathlib.Path.read_text", return_value=content), redirect_stdout(output):
            doorlab.main()
        return output.getvalue()

    def test_json_and_text_with_private_metadata(self):
        event = grant(1)
        event["attributes"]["actor"] = "PRIVATE_ACTOR"
        scenario = json.dumps({"doors": DOORS, "events": [event, lock(2)]})
        text = self.run_cli(scenario)
        self.assertIn("confirmed", text)
        self.assertNotIn("PRIVATE_ACTOR", text)
        rows = json.loads(self.run_cli(scenario, "--json"))
        self.assertEqual(rows[0], {"at": 1, "door": "front", "reader": "G6 Entry",
                                   "outcome": "granted"})

    def test_reject_bad_json_and_duplicate_fields(self):
        valid = json.dumps({"doors": DOORS, "events": []})
        duplicated = '{"doors": {}, ' + valid[1:]
        event = grant(1)
        event["attributes"]["actor"] = float("nan")
        invalid_number = json.dumps({"doors": DOORS, "events": [event]})
        for content in (duplicated, invalid_number, "PRIVATE_ACTOR"):
            with self.subTest(content=content), redirect_stderr(io.StringIO()) as err:
                with self.assertRaises(SystemExit) as exit_error:
                    self.run_cli(content)
                self.assertEqual(exit_error.exception.code, 2)
                self.assertNotIn("PRIVATE_ACTOR", err.getvalue())


if __name__ == "__main__":
    unittest.main()
