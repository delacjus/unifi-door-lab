# Project plan

## Goal

Evaluate whether a G6 Entry or G6 Pro Entry can provide a useful access
decision for an existing Home Assistant smart lock. Track three separate
facts for each door. These are the Access decision, the lock's reported state, and
eventually the door contact's position. Each can disagree with the others.

## What we learned from upstream

We reviewed the Python modules, tests, and roadmap at
[andy83-projects/unifi-access-proxy, e9b610c](https://github.com/andy83-projects/unifi-access-proxy/tree/e9b610c85d2e59bba46d2741f79a51c747678576).
The server handles discovery and health reporting. The three protocol tests
exercise message handling. They do not demonstrate successful adoption, a
paired reader, or Home Assistant integration. The [roadmap](https://github.com/andy83-projects/unifi-access-proxy/blob/e9b610c85d2e59bba46d2741f79a51c747678576/docs/ARCHITECTURE.md)
lists adoption and Home Assistant support as future phases. We found no
published license at that revision. This repository contains original work
and shares no source code with that project.

## Native hub replacement remains an open question

Ubiquiti lists an Access Hub, UniFi Protect, and UniFi Access as requirements
for native NFC and Face ID on both the [G6 Entry](https://store.ui.com/us/en/products/uvc-g6-entry)
and [G6 Pro Entry](https://store.ui.com/us/en/products/uvc-g6-pro-entry).
The [Access API reference](https://assets.identity.ui.com/unifi-access/api_reference.pdf)
documents creating door groups and managing existing doors. We found no
documented way to register a software hub. A group cannot stand in for a door.

Revisit native support if Ubiquiti publishes a supported virtual device or
third-party registration interface. Record the supported firmware, permission
model and rollback procedure before planning a hardware trial. Passing a
simulation does not establish controller compatibility.

## Milestones

| Stage | Deliverable | Acceptance test |
| --- | --- | --- |
| 0.1 • Offline replay | Two synthetic doors, text and JSON results | An unlock on the other door cannot confirm a grant. Denials, late reports, duplicates, jams, and missing feedback are covered. |
| 0.1 • Observer preview | Read-only Home Assistant blueprint | Static checks restrict actions to local notifications. Template tests cover five example outcomes. Hardware validation is pending. |
| 0.2 • Validate observations | Separate reports for each reader model and each access method tested | On an authorized test setup, record software versions, event availability, and timing using only anonymized data. Verify a denial and a disconnected lock never produce a confirmed unlock. |
| 0.3 • Door position | Optional synthetic contact sensor and separate position timeline | A lock report alone never marks a door open. Show a missing contact report as unknown. |

## Evidence still needed

| Observation | G6 Entry | G6 Pro Entry |
| --- | --- | --- |
| Synthetic grant and lock feedback | Covered | Covered |
| Blueprint imported and run on Home Assistant | Untested | Untested |
| Grant observed for each supported entry method | Untested | Untested |
| SwitchBot state and latency measured | Untested | Untested |
| Native hub-free adoption | Unverified | Unverified |

Keep examples fictional. Never put site names, actor names, camera images,
tokens, addresses, or raw access logs in issues or commits. The current scope
excludes operating locks, provisioning credentials, and impersonating hardware.
