# SPDX-License-Identifier: Apache-2.0
"""Replay a synthetic Home Assistant door timeline entirely offline."""

import argparse
import json
import re
from pathlib import Path

WINDOW = 5
LOCK_STATES = ("locked", "unlocked", "jammed", "unknown", "unavailable")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def unique_object(pairs):
    result = dict(pairs)
    check(len(result) == len(pairs), "duplicate JSON field")
    return result


def invalid_number(_):
    raise ValueError("invalid JSON number")


def map_entities(doors):
    check(isinstance(doors, dict) and doors, "expected at least one door")
    entities = {}
    for name, config in doors.items():
        check(re.fullmatch(r"[a-z0-9_-]+", name), "invalid door name")
        check(isinstance(config, dict) and set(config) == {"reader", "access", "lock"},
              "each door needs reader, access and lock")
        label = config["reader"]
        check(isinstance(label, str) and 1 <= len(label) <= 80
              and label.isprintable() and label == label.strip(),
              "reader must be a printable label of 1 to 80 characters")
        for field, domain in (("access", "event"), ("lock", "lock")):
            key = config[field]
            check(isinstance(key, str) and re.fullmatch(domain + r"\.[a-z0-9_]+", key),
                  f"invalid {field} entity")
            check(key not in entities, "an entity cannot belong to multiple doors")
            entities[key] = (name, field)
    return entities


def validate_event(event, previous, index):
    error = f"invalid event at index {index}"
    required = {"at", "entity_id", "state"}
    check(isinstance(event, dict) and required <= event.keys()
          <= required | {"age", "attributes"}, error)
    at = event["at"]
    age = event.get("age", 0)
    check(type(at) is int and at >= previous and type(age) is int and age >= 0, error)
    check(isinstance(event["entity_id"], str) and event["entity_id"].strip(), error)
    check(isinstance(event["state"], str) and event["state"].strip(), error)
    attrs = event.get("attributes", {})
    check(isinstance(attrs, dict) and type(attrs.get("restored", False)) is bool, error)


def replay(document):
    """Return chronological observations, with a five-second drain at EOF."""
    check(isinstance(document, dict) and set(document) == {"doors", "events"},
          "expected doors and events")
    doors = document["doors"]
    entities = map_entities(doors)
    events = document["events"]
    check(isinstance(events, list), "events must be an array")
    seen = set()
    pending = {}
    rows = []

    def emit(at, door, outcome):
        rows.append({"at": at, "door": door,
                     "reader": doors[door]["reader"] if door else None,
                     "outcome": outcome})

    def expire(before):
        # A new grant is always inserted last, keeping deadlines in time order.
        while pending:
            door = next(iter(pending))
            deadline = pending[door] + WINDOW
            if deadline >= before:
                break
            emit(deadline, door, "timeout")
            del pending[door]

    at = 0
    for index, event in enumerate(events):
        validate_event(event, at, index)
        at = event["at"]
        expire(at)
        entity, state = event["entity_id"], event["state"]
        attrs = event.get("attributes", {})
        age = event.get("age", 0)
        door, field = entities.get(entity, (None, None))
        if door is None or attrs.get("restored"):
            emit(at, door, "ignored")
            continue

        if field == "access":
            if state in ("unknown", "unavailable"):
                emit(at, door, "ignored")
                continue
            kind = attrs.get("event_type")
            check(kind in ("access_granted", "access_denied"),
                  f"invalid access event at index {index}")
            identity = (entity, state)
            if identity in seen:
                emit(at, door, "duplicate")
                continue
            seen.add(identity)
            if age > WINDOW:
                emit(at, door, "stale")
            elif kind == "access_denied":
                emit(at, door, "denied")
            else:
                if door in pending:
                    emit(at, door, "superseded")
                    del pending[door]
                pending[door] = at
                emit(at, door, "granted")
        else:
            check(state in LOCK_STATES, f"invalid lock state at index {index}")
            if age > WINDOW or (door in pending and at - age < pending[door]):
                emit(at, door, "stale")
            elif door in pending and state in ("unlocked", "jammed"):
                del pending[door]
                emit(at, door, "confirmed" if state == "unlocked" else "jammed")
            else:
                emit(at, door, state)
    expire(at + WINDOW + 1)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, help="JSON scenario file")
    parser.add_argument("--json", action="store_true", help="emit JSON observations")
    args = parser.parse_args()
    try:
        document = json.loads(args.path.read_text(encoding="utf-8"),
                              object_pairs_hook=unique_object, parse_constant=invalid_number)
        rows = replay(document)
    except OSError:
        parser.error("cannot read scenario")
    except (UnicodeError, json.JSONDecodeError, RecursionError):
        parser.error("invalid UTF-8 JSON scenario")
    except ValueError as exc:
        parser.error(str(exc))

    if args.json:
        print(json.dumps(rows, indent=2))
    else:
        for row in rows:
            print(f"{row['at']:>5}s  {row['door'] or '-':<12} "
                  f"{row['reader'] or '-':<13} {row['outcome']}")


if __name__ == "__main__":
    main()
