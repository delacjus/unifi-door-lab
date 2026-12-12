# UniFi Door Lab

Does the right smart lock report **unlocked** after UniFi Access grants entry?
UniFi Door Lab lets you rehearse that question offline, then observe one door in
Home Assistant if you already have UniFi Access set up. The replay tool
accepts any reader model label. G6 Entry and G6 Pro Entry are the first examples.

**v0.2.0 · experimental** — The simulator runs locally with no dependencies.
The optional Home Assistant blueprint only posts a notification. Neither tool
issues lock commands, creates a door in Access, or replaces a physical hub.

## Try two doors in 30 seconds

Use Python 3.11 or newer. No account, hardware, or configuration is needed.

```sh
git clone https://github.com/delacjus/unifi-door-lab.git
cd unifi-door-lab
python3 doorlab.py examples/two-doors.json
```

The [sample](examples/two-doors.json) pairs a G6 Entry with the front lock and
a G6 Pro Entry with the side lock. At one second the **wrong lock** reports
unlocked. Watch what happens to the front grant.

```text
    0s  front        G6 Entry      granted
    1s  side         G6 Pro Entry  unlocked
    2s  front        G6 Entry      confirmed
    3s  front        G6 Entry      duplicate
    4s  side         G6 Pro Entry  locked
    5s  side         G6 Pro Entry  denied
    6s  side         G6 Pro Entry  granted
    7s  front        G6 Entry      stale
   11s  side         G6 Pro Entry  timeout
```

Only the front lock's report at two seconds confirms the front grant.
The side grant at six seconds expires at eleven seconds. A confirmation means
two observations lined up in time. It cannot establish what moved the bolt or
whether the door opened.

## Make a scenario

Copy the example to `demo.local.json` and edit it. The file is a synthetic
timeline, not a raw Home Assistant export. Keep real event histories, names,
credentials, and device identifiers out of the repository.

- Each door has a unique key and a pair of distinct Access and lock entities.
  Use a printable model label of 1–80 characters without leading or trailing
  spaces for `reader`. Try changing both labels to `G3 Reader Flex`. The
  entity mapping still keeps the two doors separate. A model label alone
  provides no evidence that its hardware works with this project.
- `at` is a whole number of seconds from the start. Events at the same second
  run in file order. Optional `age` is the delay in seconds before receipt.
- For an Access event, give `state` a unique string such as a synthetic event
  timestamp. Put `access_granted` or `access_denied` in `attributes.event_type`.
  Repeating a state on the same Access entity counts as a duplicate.
- For a lock, use `locked`, `unlocked`, `jammed`, `unknown`, or `unavailable`.
  Only a subsequent matching unlock report can confirm a grant. A jam ends
  the wait. A new grant for the same door supersedes its previous grant.
- The lab waits five seconds from receipt, including the final second, and
  drains pending waits at the end of the file. Reports older than five seconds
  or lock reports predating a pending grant are stale. Restored events with
  `attributes.restored` set to `true` are ignored.

Use `python3 doorlab.py demo.local.json --json` for a machine-readable report.
A valid replay exits 0 even when a grant times out. Invalid input exits 2.
These timing rules are lab defaults, not vendor guarantees.

## Observe one real door in Home Assistant

This optional [automation blueprint](blueprints/unifi-lock-observer.yaml) needs
an existing [UniFi Access event entity](https://www.home-assistant.io/integrations/unifi_access/)
and a working Home Assistant lock entity. It uses the `event.received` trigger.
A SwitchBot lock exposed as a `lock.*` entity is a candidate. No reader or
lock model has been verified on physical hardware with this blueprint.

**Upgrading from G6 Door Lab v0.1.0?** The blueprint filename changed. If
you import the new blueprint, disable the previous automation before enabling
the new one to avoid duplicate notifications. Existing scenario files still work.

1. In Home Assistant, open **Settings → Automations & scenes → Blueprints →
   Import blueprint**. Paste this URL and review the file before importing.

   ```text
   https://github.com/delacjus/unifi-door-lab/blob/v0.2.0/blueprints/unifi-lock-observer.yaml
   ```

2. Create an automation from the blueprint. Select one door's **Access**
   event and its corresponding **lock**. Save one automation per door.
3. After a normal access grant, check Home Assistant notifications. Each
   lock has one notification that updates on the next observation. Disable
   or delete the automation to stop observing.

The observer checks the current lock state and waits up to five seconds for
an unlock or jam. A new grant restarts the observation. A lock already
reporting unlocked at the first check gets its own message. The observer
does not replay history or apply the CLI's duplicate and age filters.
It cannot observe Access grants from a Protect doorbell alone.

## Development

Run `python3 -m unittest -v` for the offline suite. The optional blueprint
checks use PyYAML and Jinja2 in an isolated environment.

```sh
uv run --no-project --with PyYAML==6.0.4 --with Jinja2==3.1.6 python checks/blueprint.py
```

See the [project plan and upstream assessment](PLAN.md) for scope, open
questions, and evidence needed to claim support. This independent project is
unaffiliated with Ubiquiti, Home Assistant, or SwitchBot.

## License

Original code and documentation are available under the [Apache License 2.0](LICENSE).
