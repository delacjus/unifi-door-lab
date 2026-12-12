# UniFi Door Lab project plan

## Goal

Evaluate UniFi Access readers, doorbells, and intercoms with smart locks
in Home Assistant. We started with G6 Entry and G6 Pro Entry. The aim is
to cover all UniFi Access reader models over time. Each model needs its own
evidence for each supported entry method.

Track the Access decision, the lock's reported state, and eventually the
door contact's position separately. These three observations can disagree.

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
Their [unlock requirements](https://help.ui.com/hc/en-us/articles/17459303874327-Configuring-Door-Unlock-Methods-in-UniFi-Access)
also specify Protect adoption and a direct connection to an Access Control
Hub. Check the requirements for each additional reader separately.

The [Access API reference](https://assets.identity.ui.com/unifi-access/api_reference.pdf)
(sections 7 and 8) documents creating door groups and managing existing doors. We found no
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
| 0.2 • Reader coverage | Accept arbitrary reader labels in offline replays | Identical reader labels on separate doors preserve separate outcomes. Both original G6 scenarios still run. |
| Next • Validate observations | Separate reports for each reader model and each access method tested | On an authorized test setup, record software versions, event availability, and timing using only anonymized data. Verify a denial and a disconnected lock never produce a confirmed unlock. |
| Later • Door position | Optional synthetic contact sensor and separate position timeline | A lock report alone never marks a door open. Show a missing contact report as unknown. |

## Evidence still needed

Add a column for a new reader when a reproducible scenario is available.
Record simulation and physical results separately. Reader names only label
the timeline. The observer needs a working per-door Access event entity.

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
