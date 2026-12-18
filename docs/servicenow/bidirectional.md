# Bidirectional Sync: ServiceNow → Netbox

The [Netbox → ServiceNow](netbox_to_servicenow.md) export covers devices
that Netbox knows. This page adds the way back: CIs that exist **only in
ServiceNow** — created by hand, by Discovery or by another tool — are
imported into the Syncer and created as devices in Netbox. Netbox then knows
them too, with a reference to the CI.

```mermaid
flowchart LR
    NB[(Netbox)] -- "1 netbox import_devices" --> S[Syncer]
    S -- "2 service_now export_hosts" --> SN[(ServiceNow)]
    SN -- "3 service_now import_hosts<br/>(master, own CIs left out)" --> S
    S -- "4 netbox export_devices<br/>(only hosts from ServiceNow)" --> NB
```

The difficulty is not the data, it is **loops**: a device created in Netbox
from a CI comes back with the next Netbox import, and must neither become a
second CI in ServiceNow nor be fought over by the two imports. The setup
below prevents that on several levels.

## Prerequisites

!!! warning "Netbox custom field `cmdbsyncer_id`"
    The Netbox device export marks every device it creates with the custom
    field `cmdbsyncer_id` (the id of the Netbox account). Its cleanup step
    sets every device of the account that it did not export in this run to
    **decommissioning**, and recognises the account's devices by that custom
    field. Without the custom field, nothing is cleaned up.

    Create the custom field **before the first** `netbox export_devices`
    run: **Customization → Custom Fields → Add**, name `cmdbsyncer_id`,
    type *Text*, object types *DCIM > Device* (and *Virtualization > Virtual
    machine* if you export VMs).

    Older cmdbsyncer versions only filter by `cf_cmdbsyncer_id` in Netbox.
    If the custom field does not exist, Netbox ignores that filter and
    returns **all devices**, and the cleanup sets every device the run did
    not export — in this setup: all devices that came from Netbox itself —
    to *decommissioning*. A cmdbsyncer version with the cleanup fix also
    checks the custom field against the account id itself and leaves those
    devices alone.

!!! warning "`ignore_host` in Netbox device rules"
    This setup relies on a Netbox device rule with `ignore_host` to keep all
    Netbox-owned devices out of the Netbox export, and requires a cmdbsyncer
    version with the fix for it. Older versions stored `ignore_host` of a
    Netbox device rule as a device field and still exported the device.
    Check it before the first run:
    `./cmdbsyncer netbox export_devices ACCOUNT --debug-rules <netbox device>`
    must show `ignore_host: True` as an outcome of its own, not inside the
    device fields. Do not run the Netbox export on a version that fails this
    check.

### Netbox Custom Fields

| Custom field | Type | Object types | Purpose |
| :----------- | :--- | :----------- | :------ |
| `cmdbsyncer_id` | Text | DCIM > Device (+ VM) | Required by the cleanup of the Netbox export, see above |
| `servicenow_sys_id` | Text | DCIM > Device | `sys_id` of the CI a device was created from; marks the device as ServiceNow-owned |

### Accounts

| Account | Type | Role | Is Master | Important fields |
| :------ | :--- | :--- | :-------- | :--------------- |
| `netbox` | Netbox | Not limited / Main source | off | used for import **and** export |
| `snow-export` | ServiceNow | Export target | off | see [Netbox → ServiceNow](netbox_to_servicenow.md) |
| `snow-import` | ServiceNow | Main source | **on** | `tables` = the classes to read back (e.g. `cmdb_ci_ip_switch`), `import_exclude_own_records = True`, `sysparm_display_value = true`, optionally a `sysparm_query` |

Both ServiceNow accounts use the same `export_correlation_prefix`
(default `cmdbsyncer:`). For the import account, `cmdb_read` is enough on the
ServiceNow side, but it can use the same integration user as the export.

## Step 1: Import from ServiceNow

```bash
./cmdbsyncer service_now import_hosts snow-import
```

```text
 -- ServiceNow: Processing table cmdb_ci_ip_switch
Process Object: sw-manual-01
 -- Imported 1 objects from cmdb_ci_ip_switch, left out 17 created by this Syncer
```

The 17 switches the export created carry `correlation_id = cmdbsyncer:…` and
are left out (see [Import](import.md#cis-the-syncer-exported-itself)). The
manual CI becomes a host of `snow-import`, with all CI fields as labels —
among them `sys_id`, `serial_number`, `model_number`, `manufacturer` (display
value) and `ip_address`.

This host is **never exported to ServiceNow**: the export skips hosts of
ServiceNow accounts (`--debug` shows `Skip sw-manual-01: imported from ServiceNow`).

## Step 2: Netbox Device Rules

**Modules → Netbox → DCIM: Devices**:

| # | Rule | Condition | Outcomes |
| :-- | :--- | :-------- | :------- |
| 10 | only hosts from ServiceNow | `SOURCE_ACCOUNT` **not** equal `snow-import` | `ignore_host` |
| 20 | ServiceNow CI as device | `SOURCE_ACCOUNT` equal `snow-import` | see below |

Outcomes of rule 20:

| Outcome | Value |
| :------ | :---- |
| Device Type: Model | `{{ model_number }}` |
| Device Type: Manufacturer | `{{ manufacturer }}` |
| Role | e.g. `Access Switch` |
| Site | e.g. `HQ` |
| Serial Number | `{{ serial_number }}` |
| Set a Custom Field | `servicenow_sys_id:{{ sys_id }}` |

ServiceNow has no Netbox site or role, so the example sets defaults; derive
them from CI fields (`location`, `sys_class_name`, …) if your CIs carry that
information. The Netbox export creates missing device types, manufacturers,
roles and sites itself (see [DCIM Devices](../netbox/devices.md)).

Rule 10 is essential: without it, **every** host — including all devices that
came from Netbox — would be written back to Netbox. It requires a cmdbsyncer
version with the `ignore_host` fix for Netbox device rules (see
[Prerequisites](#prerequisites)).

## Step 3: Export to Netbox

```bash
./cmdbsyncer netbox export_devices netbox --debug-rules sw-manual-01   # check first
./cmdbsyncer netbox export_devices netbox
```

```text
 * Create Device sw-manual-01
```

The new device has the serial, device type and manufacturer of the CI, the
default site and role, `servicenow_sys_id` set to the CI's `sys_id`, and
`cmdbsyncer_id` set by the export. No other device is touched; a second run
reports `Already up to date sw-manual-01`.

## Loop Prevention

After step 3 the next Netbox import also delivers `sw-manual-01`. Three
mechanisms keep that from turning into a loop:

| Guard | Where | Protects against |
| :---- | :---- | :--------------- |
| **Is Master** on `snow-import` | account | The Netbox import taking the host over: `Host sw-manual-01 not saved: owned by master snow-import`. The host stays a ServiceNow host, so the ServiceNow export keeps skipping it and the Netbox export keeps exporting it |
| **Hosts from ServiceNow are never exported** to ServiceNow | export plugin, built in | A second CI for a CI that came from ServiceNow |
| **`nb_origin` + `ignore_host`** (rule 20 of the [ServiceNow export](netbox_to_servicenow.md#step-2-export-rules)) | ServiceNow export rule | A Netbox device with `servicenow_sys_id` being exported as a new CI, even if a Netbox import took the host over |
| **`import_exclude_own_records`** | ServiceNow import account | CIs the export created coming back as hosts |

What happens **without** the master flag (tested): the Netbox import takes
`sw-manual-01` over (source `netbox`). The ServiceNow export no longer sees a
ServiceNow host and would create a **duplicate CI** (only the `nb_origin`
rule stops it), and the next Netbox export ignores the device — its cleanup
then sets it to *decommissioning*. Keep the master flag on.

## Schedule

Run the jobs in this order, e.g. as one [cron group](../basics/cron.md):

1. `netbox import_devices netbox` — Netbox state into the Syncer
2. `service_now export_hosts snow-export` — Netbox devices to ServiceNow
3. `service_now import_hosts snow-import` — CIs only ServiceNow knows
4. `netbox export_devices netbox` — those CIs to Netbox

Running the ServiceNow export before the ServiceNow import means a device
deleted from the Syncer can never be mistaken for a ServiceNow-only CI: the
import leaves out everything the export created anyway. Run as cron jobs, a
failed step is recorded in its log entry; watch the log entries. Run from a
script, `service_now export_hosts` exits with 1 when it failed or a host had
an error (see [Export](export.md#output-and-errors)).

## Things to Know

- **Deleting.** Nothing is deleted in either direction. A CI deleted in
  ServiceNow disappears from the next ServiceNow import; its Netbox device
  stays until the Netbox export's cleanup sets it to *decommissioning*
  (because it is no longer exported).
- **Changes in Netbox to a ServiceNow-owned device** are overwritten by the
  next Netbox export with the values from the CI, for the fields rule 20 sets.
- **Renames.** A CI renamed in ServiceNow becomes a new host and a new Netbox
  device; the old device is set to *decommissioning* by the cleanup.
- **Scope.** Restrict `snow-import` to the classes (`tables`) and records
  (`sysparm_query`) you really want in Netbox.
