# SPDX-License-Identifier: Apache-2.0
"""Check the observer's action list and render sample reports without HA."""
import unittest
from pathlib import Path

import yaml
from jinja2 import Environment, StrictUndefined


class BlueprintLoader(yaml.SafeLoader):
    pass


INPUTS = {"observed_lock": "lock.front", "access_event": "event.front_access"}
BlueprintLoader.add_constructor("!input", lambda loader, node: INPUTS[node.value])
source = Path(__file__).resolve().parents[1] / "blueprints" / "unifi-lock-observer.yaml"
config = yaml.load(source.read_text(encoding="utf-8"), Loader=BlueprintLoader)


class ObserverTests(unittest.TestCase):
    def test_only_notification(self):
        self.assertEqual(set(config), {"blueprint", "variables", "triggers", "actions", "mode"})
        self.assertEqual(config["triggers"], [{
            "trigger": "event.received", "target": {"entity_id": "event.front_access"},
            "options": {"event_type": ["access_granted"]},
        }])
        start, wait, report = config["actions"]
        self.assertEqual(set(start), {"variables"})
        self.assertEqual(set(wait), {"wait_template", "timeout", "continue_on_timeout"})
        self.assertEqual(wait["timeout"], "00:00:05")
        self.assertEqual(set(report), {"action", "data"})
        self.assertEqual(report["action"], "persistent_notification.create")

    def test_observations(self):
        env = Environment(undefined=StrictUndefined)
        start, wait, report = config["actions"]
        observed = config["variables"]["observed"]
        self.assertEqual(observed, "lock.front")
        for first, last, phrase in [
            ("locked", "unlocked", "within five seconds of the grant"),
            ("unlocked", "unlocked", "already reported unlocked"),
            ("locked", "jammed", "reported a jam"),
            ("locked", "unavailable", "No unlock confirmed"),
            ("locked", "locked", "Last state was locked"),
        ]:
            with self.subTest(first=first, last=last):
                initial = env.from_string(start["variables"]["initial"]).render(
                    observed=observed, states=lambda entity: first)
                context = dict(observed=observed, initial=initial, states=lambda entity: last,
                               is_state=lambda entity, state: entity == observed and state == last)
                ready = env.from_string(wait["wait_template"]).render(**context)
                context["wait"] = {"completed": ready == "True"}
                rendered = {key: env.from_string(template).render(**context)
                            for key, template in report["data"].items()}
                self.assertIn(phrase, rendered["message"])
                self.assertEqual(rendered["notification_id"], "unifi_door_lab_lock_front")


if __name__ == "__main__":
    unittest.main()
