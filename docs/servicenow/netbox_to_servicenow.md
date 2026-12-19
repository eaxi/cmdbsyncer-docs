# Netbox → ServiceNow

This page is a complete, worked example: Netbox network devices — switches,
routers and firewalls — are exported as CIs into ServiceNow. The rule set was
tested end to end against Netbox 4.5 and 4.7 with a ServiceNow instance; it is a good
starting point to adapt to your own roles, statuses and fields.

What it does:

- Only devices with a network role are exported; servers and VMs stay out
  (in most CMDBs, Discovery or SCCM own them).
- The CI class follows the Netbox role: `cmdb_ci_ip_switch`,
  `cmdb_ci_ip_router`, `cmdb_ci_ip_firewall`.
- Serial, asset tag, model, manufacturer, primary IPv4, description,
  software version and a back link to Netbox are written to the CI.
- The Netbox status is mapped to `install_status` and `operational_status`.
- Devices that came **from** ServiceNow (see [Bidirectional Sync](bidirectional.md))
  are never sent back.

The examples use a Netbox account named `netbox` and a ServiceNow account
named `snow-export`.

## Prerequisites

- ServiceNow prepared as in [ServiceNow Setup](servicenow_setup.md),
  optionally with the `NetBox` choice for `discovery_source`.
- Netbox devices imported: `./cmdbsyncer netbox import_devices netbox`
  (the Netbox account needs a v1 token, see [Netbox Setup](../netbox/index.md)).
- A ServiceNow account `snow-export` (see [Account](account.md)), e.g.:

  ```text
  auth_type                  basic  (or oauth_client_credentials)
  export_default_class       cmdb_ci_netgear
  export_identifier_fields   serial_number,correlation_id
  export_correlation_prefix  cmdbsyncer:
  ```

  With these identifier fields (the default is `correlation_id` only) a
  device is found by its serial number first, so a renamed device keeps its
  CI, and CIs that already exist with the same serial (Discovery, manual) are
  adopted. See
  [Choosing identifier fields](export.md#how-the-export-finds-an-existing-ci).
- On the Netbox account, `delete_host_if_not_found_on_import` (e.g.
  `source_account_name:netbox`, see
  [Global Options](../basics/accounts.md#global-options)), so the old host of
  a renamed device disappears from the Syncer with the next Netbox import.

## Step 1: Flatten the Netbox Labels

With the default `NETBOX_IMPORT_NESTED = False`, the Netbox import stores
nested objects — `role`, `status`, `site`, `device_type`, `primary_ip4`, … —
as lists of `[key, value]` pairs, and `custom_fields` as a dict. Jinja's
`dict()` turns such a list back into a mapping: `{{ dict(role).slug }}`.

Rather than repeating that in every rule, one rewrite rule creates plain
attributes once. **Modules → ServiceNow → Rewrite Attributes → Create**:

- Name: `flatten Netbox labels`
- Condition: `SOURCE_ACCOUNT` equal `netbox`
- One outcome per new attribute: *Old Attribute Name* = the new name (it does
  not exist yet, so it is created), operation for the name **Don't Use**,
  operation for the value **With Jinja Template**, *New Value* = the template.

| Attribute | Template |
| :-------- | :------- |
| `nb_role` | `{{ dict(role).slug if role else 'none' }}` |
| `nb_status` | `{{ dict(status).value }}` |
| `nb_site` | `{{ dict(site).name }}` |
| `nb_location` | `{{ dict(location).name }}` |
| `nb_manufacturer` | `{{ dict(device_type).manufacturer.name }}` |
| `nb_model` | `{{ dict(device_type).model }}` |
| `nb_platform` | `{{ dict(platform).name }}` |
| `nb_ip4` | `{{ dict(primary_ip4).address.split('/')[0] }}` |
| `nb_origin` | `{{ 'servicenow' if custom_fields.servicenow_sys_id else 'netbox' }}` |

`nb_origin` needs the Netbox custom field `servicenow_sys_id` of the
[reverse path](bidirectional.md#netbox-custom-fields); leave it out if you
only export. Rewrite attributes are only used by the ServiceNow export; they
change nothing on the host itself.

## Step 2: Export Rules

**Modules → ServiceNow → Export Rules.** Every rule has the condition
`SOURCE_ACCOUNT` equal `netbox` (match type *all*) plus the conditions below,
and the sort order of the first column.

| # | Rule | Condition | Outcomes |
| :-- | :--- | :-------- | :------- |
| 10 | only network devices | `nb_role` **not** in list `access-switch,core-switch,router,firewall` | `ignore_host` |
| 20 | not devices from ServiceNow | `nb_origin` equal `servicenow` | `ignore_host` |
| 30 | class switch | `nb_role` in list `access-switch,core-switch` | `snow_class` = `cmdb_ci_ip_switch`, `snow_field` = `device_type:switch` |
| 40 | class router | `nb_role` equal `router` | `snow_class` = `cmdb_ci_ip_router`, `snow_field` = `device_type:router` |
| 50 | class firewall | `nb_role` equal `firewall` | `snow_class` = `cmdb_ci_ip_firewall`, `snow_field` = `device_type:firewall` |
| 60 | core fields | – | see [below](#core-fields) |
| 70–130 | status *X* | `nb_status` equal *X* | see [Status Mapping](#status-mapping) |

Every network role maps to a class, so `export_default_class` is only a
fallback for roles you add later.

### Core Fields

Rule 60, one `snow_field` outcome per line:

```jinja
serial_number:{{ serial or '' }}
asset_tag:{{ asset_tag or '' }}
model_number:{{ nb_model }}
{% set m = {'Aruba (HPE)': 'Hewlett-Packard', 'Cisco': 'Cisco', 'Dell': 'Dell Inc.'}.get(nb_manufacturer) %}{% if m %}manufacturer:{{ m }}{% endif %}
ip_address:{{ nb_ip4 }}
short_description:{{ description or '' }}
firmware_version:{{ custom_fields.sw_version or '' }}
discovery_source:NetBox
comments:NetBox device {{ id }} | site {{ nb_site | default('-') }}{% if nb_location is defined %} / {{ nb_location }}{% endif %} | role {{ nb_role }} | platform {{ nb_platform | default('-') }} | {{ display_url }}
```

| ServiceNow field | From Netbox | Notes |
| :--------------- | :---------- | :---- |
| `name` | device name | set automatically |
| `correlation_id` | – | set automatically: `cmdbsyncer:snow-export:<device name>` |
| `serial_number` | `serial` | `or ''` keeps the text `None` out; first identifier field, finds the CI after a rename |
| `asset_tag` | `asset_tag` | |
| `model_number` | device type model | free text — `model_id` would be a reference to `cmdb_model` |
| `manufacturer` | device type manufacturer | mapped to existing `core_company` names, see below |
| `ip_address` | primary IPv4 | without prefix length |
| `short_description` | `description` | |
| `firmware_version` | custom field `sw_version` | the netgear classes have no `os_version` |
| `discovery_source` | – | needs the [`NetBox` choice](servicenow_setup.md#5-optional-discovery-source-netbox); else use `Other Automated` |
| `comments` | id, site, location, role, platform, URL | the way back to the Netbox device |
| `device_type` | role | set by the class rules |

Netbox custom fields are under `custom_fields`, e.g.
`{{ custom_fields.sw_version }}`. Any other custom field works the same way.
Since Netbox 4.7 a selection custom field comes as value and label, e.g.
`{'value': 'done', 'label': 'Done'}`: use `{{ custom_fields.ztp_state.value }}`
(before 4.7: `{{ custom_fields.ztp_state }}`).

!!! tip "Empty Netbox values"
    `serial_number:{{ serial or '' }}` sends an empty string when the device
    has no serial, which clears the field in ServiceNow — Netbox is the
    source. If ServiceNow should keep its value in that case, write
    `{% if serial %}serial_number:{{ serial }}{% endif %}` instead. Either
    way, a device without a serial is matched by its `correlation_id` only,
    and a rename creates a new CI for it.

### Status Mapping

One rule per Netbox status, condition `nb_status` equal the status, two
`snow_field` outcomes with the integer values:

| Netbox status | `install_status` | `operational_status` | Outcomes |
| :------------ | :--------------- | :------------------- | :------- |
| active | 1 Installed | 1 Operational | `install_status:1`, `operational_status:1` |
| offline | 1 Installed | 2 Non-Operational | `install_status:1`, `operational_status:2` |
| planned | 2 On Order | 2 Non-Operational | `install_status:2`, `operational_status:2` |
| staged | 4 Pending Install | 5 Ready | `install_status:4`, `operational_status:5` |
| failed | 5 Pending Repair | 2 Non-Operational | `install_status:5`, `operational_status:2` |
| inventory | 6 In Stock | 5 Ready | `install_status:6`, `operational_status:5` |
| decommissioning | 7 Retired | 6 Retired | `install_status:7`, `operational_status:6` |

Send the integer values: ServiceNow also accepts the labels, but only with
the exact case, and ignores a wrong value **without an error**. The choice
lists of your instance may differ — check them with
`GET /api/now/table/sys_choice?sysparm_query=name=cmdb^ORname=cmdb_ci^elementINinstall_status,operational_status^language=en&sysparm_fields=element,value,label`.

The mapping is a proposal; `offline` could just as well be `3 In Maintenance`.
Mapping `decommissioning` to *Retired* is the only way the export retires a
CI: it does not retire CIs of hosts that disappear.

## Reference Fields: Manufacturer and Location

Reference fields point to records of other tables. ServiceNow resolves a name
sent by the Table API to the matching record — `manufacturer:Cisco` becomes
the `sys_id` of the company *Cisco*. An **unknown name is stored as plain
text in the reference column**: the CI shows an empty manufacturer, the API
answers 201 as if all was fine, and no company is created.

**Manufacturer.** The template maps the Netbox manufacturer names to
`core_company` names that exist in ServiceNow, and sets no manufacturer for
the others (in the test, Fortinet had no company record). Extend the map, or
create the missing companies in ServiceNow first.

**Location is not sent.** Netbox sites and locations rarely exist with the
same names in `cmn_location`, and every unknown name would be a broken
reference. The example writes site and location into `comments` instead.
To fill `location`, map the sites to existing locations the same way:

```jinja
{% set l = {'DC1': 'Data Center 1', 'HQ': 'Headquarters'}.get(nb_site) %}{% if l %}location:{{ l }}{% endif %}
```

`company` cannot be set by the integration user at all: its write ACL allows
only admins by default, and ServiceNow drops the value silently.

## Step 3: Check, Dry Run, Export

```bash
# rules and CI of one device
./cmdbsyncer service_now debug_host sw-core-01

# what would happen, nothing is written
./cmdbsyncer service_now export_hosts snow-export --dry-run

# export
./cmdbsyncer service_now export_hosts snow-export
```

Result of the test run with 26 Netbox devices (24 network devices, 2 servers)
and 3 VMs:

| Run | Summary |
| :-- | :------ |
| Dry run | `created: 24, updated: 0, unchanged: 0, errors: 0` — nothing written |
| First export | `created: 24` — 17 IP switches, 4 IP routers, 3 IP firewalls, no broken references |
| Second export | `unchanged: 24` — nothing written |
| One description changed in Netbox, Netbox import, export | `updated: 1, unchanged: 23` — one PATCH with `short_description` only |
| Same with OAuth client credentials | `unchanged: 24` |

A created CI, as ServiceNow shows it:

| Field | Value |
| :---- | :---- |
| Class | IP Switch |
| Name | `sw-acc-04` |
| Serial number | `SN0000000004` |
| Model number | `CX 6300M` |
| Manufacturer | Hewlett-Packard |
| IP Address | `10.0.1.16` |
| Install Status / Operational status | On Order / Non-Operational (Netbox: planned) |
| Device type | Switch |
| Firmware version | `10.99.0001` |
| Discovery source | NetBox |
| Correlation ID | `cmdbsyncer:snow-export:sw-acc-04` |

and in *Comments*:

```text
NetBox device 6 | site HQ / Building B | role access-switch | platform ArubaOS-CX | https://netbox.example.com/dcim/devices/6/
```

Then schedule the Netbox import and the ServiceNow export as cron jobs, in
this order (see [Schedule](bidirectional.md#schedule)).

## Variations

- **Only own CIs.** The identifier fields of this example,
  `serial_number,correlation_id`, adopt CIs that already exist with the same
  serial number (Discovery, manual): they are updated with the fields of the
  rules, including `name`, and keep their own `correlation_id` if they have
  one. To touch only CIs this account created, leave
  `export_identifier_fields` at its default `correlation_id`. A renamed
  device then gets a new CI, unless a stable
  `snow_correlation_id` = `cmdbsyncer:snow-export:nb-{{ id }}` is added to
  rule 60 before the first export (see
  [Renames](export.md#renames)).
- **More classes.** Servers or VMs need their own classes
  (`cmdb_ci_linux_server`, `cmdb_ci_vmware_instance`, …), conditions and
  fields (`os`, `os_version`, `cpu_count`, `ram`, …) — and a clear
  decision about which tool owns those CIs.
