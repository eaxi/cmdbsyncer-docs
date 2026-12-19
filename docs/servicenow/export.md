# Export to ServiceNow

The export writes hosts of the Syncer as Configuration Items into the
ServiceNow CMDB with the Table API. Rules decide which hosts are exported,
into which CI class, and with which fields. Existing CIs are found and
updated; only fields that differ are written.

## How to Set it Up

1. Prepare ServiceNow: integration user with `sn_cmdb_editor` (+
   `inventory_user`), optionally OAuth — see [ServiceNow Setup](servicenow_setup.md).
2. Create an [account](account.md) of type **ServiceNow**, role **Export
   target**. Set `export_default_class`, and check `export_identifier_fields`
   and `export_correlation_prefix`. The account name becomes part of the
   `correlation_id` and must not contain `:`.
3. Optional: flatten the attributes you need with **Modules → ServiceNow →
   Rewrite Attributes** (see [Rewrite Attributes](../basics/rewrite_attributes.md)).
4. Create **Modules → ServiceNow → Export Rules** for class and fields.
5. Check single hosts with the [debug output](#debugging), then run a
   [dry run](#dry-run).
6. Export:

   ```
   ./cmdbsyncer service_now export_hosts ACCOUNTNAME
   ```

7. Schedule the job *ServiceNow: Export hosts* in a [Cron Job](../basics/cron.md).

A complete, tested rule set for network devices from Netbox is in
[Netbox → ServiceNow](netbox_to_servicenow.md).

## Export Rules

**Modules → ServiceNow → Export Rules.** Like every rule of the Syncer, an
export rule has [conditions](../basics/conditions.md) and outcomes; all
matching rules are applied in their sort order. Every parameter is a Jinja
template with all host attributes (after the ServiceNow rewrite rules) and
`HOSTNAME`.

| Outcome | Parameter | Effect |
| :------ | :-------- | :----- |
| `snow_class` | e.g. `cmdb_ci_ip_switch` | CI class (table) of the host. A later rule replaces it. Without one, `export_default_class` of the account applies |
| `snow_field` | `field:value` or a dict `{'field': 'value', …}` | Sets one or more fields. Fields of later rules are added; the same field set again is replaced |
| `snow_identifier_fields` | e.g. `correlation_id` or `asset_tag,correlation_id` | Replaces `export_identifier_fields` of the account for the matching hosts |
| `snow_correlation_id` | e.g. `cmdbsyncer:snow-export:nb-{{ id }}` | `correlation_id` of a CI created for the host, instead of `<prefix><account>:<hostname>` |
| `ignore_host` | – | The host is not exported |

### `snow_field` in detail

```text
serial_number:{{ serial or '' }}
{'model_number': '{{ nb_model }}', 'device_type': 'switch'}
```

- Only the first colon separates field and value, the value may contain
  colons (`comments:see http://…`).
- A dict is read as a Python literal **before** rendering: the field names
  are literal, each value is a template of its own. An attribute value with
  a quote in it therefore stays inside its field and cannot add fields.
  Inside a dict value write strings in a template with double quotes,
  `{'location': '{{ site | default("-") }}'}`.
- `name` is always set to the hostname, and `correlation_id` to the
  correlation id; a `snow_field` for either replaces that value.
- All values are sent as strings.
- **Empty value:** `serial_number:` (nothing after the colon) sends an empty
  string and therefore **clears** the field in ServiceNow. To leave a field
  alone when the attribute is empty, make the whole outcome render empty:
  `{% if serial %}serial_number:{{ serial }}{% endif %}`. An outcome that
  renders to nothing sets no field.
- **Undefined attributes:** if a template uses an attribute the host does
  not have, the whole outcome sets no field — for a dict, none of its
  fields. Guard optional attributes with `{{ x | default('-') }}` or
  `{% if x is defined %}`.
- **`None`:** a label with the value `None` renders as the text `None`.
  Write `{{ serial or '' }}`.
- **Choice fields** (`install_status`, `operational_status`, `device_type`,
  …) accept the value or the exact label; send the value. Wrong values are
  ignored by ServiceNow **without an error**.
- **Reference fields** (`manufacturer`, `location`, `model_id`, …) accept a
  `sys_id` or the display name of an existing record. An unknown name is
  stored as a broken reference without an error, see
  [Troubleshooting](troubleshooting.md#broken-reference-fields).
- A field that does not exist on the class is dropped by ServiceNow on
  create and skipped by the export on update.

### From a pasted list

An export rule can take a pasted list as its input instead of the hosts: set
**Rule source** to **From a pasted list**. Every row is one more CI, named by
its `hostname` (or `name`) column; a row without one is reported and skipped.
See [Rules from a Pasted List](../basics/list_source.md). A row has no host
to store the `sys_id` on, so its CI is found by the identifier fields on
every run.

## How the Export Finds an Existing CI

The Table API does not deduplicate: a POST always creates a new CI, even if
one with the same name exists. The export therefore looks up the CI of every
host before it writes:

1. **Stored `sys_id`.** After a successful create or update the export stores
   the CI's `sys_id` on the host, as inventory attribute
   `<account>_servicenow_sys_id`. The next run reads exactly this CI in the
   class the rules ask for.
     - If the `sys_id` exists, but in another class, the host fails with
       `CI <sys_id> is of class …, the rules ask for …`. The export never
       reclassifies a CI: change the class in ServiceNow or fix the rule.
     - If the CI was deleted in ServiceNow meanwhile, the export goes on
       with step 2 and creates it again if nothing is found.
2. **Identifier fields**, in the order of `export_identifier_fields`
   (default `correlation_id`) or `snow_identifier_fields`. A
   field without a value for the host is skipped; for each other field the
   export searches the class for `field=value`.
     - One hit: that is the CI.
     - More than one hit: the host fails with `More than one … has …,
       nothing written`. Clean up the duplicates or use other identifier
       fields.
     - No hit in the class, but a CI with that value in another class
       (looked up in `cmdb_ci`): the host fails with `CI <sys_id> with
       serial_number=… is of class …, the rules ask for …`, instead of
       creating a duplicate in the wrong class. Reclassify the CI in
       ServiceNow or fix the rule.
     - No hit at all: the next field is tried.
3. **Nothing found:** the CI is created (POST) with all fields of the
   payload, including `name` and `correlation_id`.

With the default `correlation_id`, the export only finds CIs this account
created. With `serial_number,correlation_id`, a device with a serial number
is matched by its serial first; a device without one falls back to the
`correlation_id`.

When a CI is found, the export compares every field of the payload with the
CI and PATCHes only the fields that differ. A field counts as unchanged when
the wanted value equals the stored raw value **or** its display value — so a
`manufacturer:Cisco` or `install_status:Installed` does not cause an update
on every run. A run without changes writes nothing.

A CI is written for one host per run only. If a second host finds a CI that
was already written in the same run, it fails with `CI … was already written
for <host> in this run, nothing written…`. Typical causes: an old host left
over after a rename (see [Renames](#renames)), or two Netbox devices with the
same serial number.

!!! note "correlation_id of a foreign CI is never overwritten"
    The `correlation_id` of a CI found is only written when it is empty, or
    when the CI was created by this account (its `correlation_id` starts with
    `<export_correlation_prefix><account>:`). A CI found by serial number or
    name may belong to Discovery, SCCM or another integration, which use
    `correlation_id` themselves. Such a CI is updated with the other fields,
    but keeps its `correlation_id`.

**Choosing identifier fields.** The default `correlation_id` only ever
touches CIs this account created; a rename creates a new CI (see below).
`serial_number,correlation_id` finds a device by its serial number first.
That keeps the CI across a rename, but it also **adopts** CIs that already
exist in ServiceNow with the same serial — created by Discovery, SCCM or by
hand: they are updated with the fields of your rules, including `name`, and
keep their own `correlation_id`. Opt in only if that is wanted, make sure the
serial numbers are unique in the class and that the rules send
`serial_number`. `name` can be added as a further identifier, but is no help
with renames.

### Renames

A renamed host is a new host in the Syncer, without a stored `sys_id`. The
default correlation id contains the hostname
(`<export_correlation_prefix><account>:<hostname>`, e.g.
`cmdbsyncer:snow-export:sw-core-01`), so it no longer matches. What happens
depends on the identifier fields and the serial number:

- **With `serial_number,correlation_id` and a serial** sent by the rules:
  the export finds the CI by its serial and updates `name`. If this account
  created the CI, its `correlation_id` is changed to the new hostname as
  well; a foreign CI keeps its `correlation_id`, an empty one is set. No
  second CI is created.
- **With the default `correlation_id`, or without a serial:** only the
  `correlation_id` is left, it finds nothing, and a new CI is created; the
  old one stays and is no longer updated. A
  `snow_correlation_id` built from a stable value avoids that, e.g.
  `cmdbsyncer:snow-export:nb-{{ id }}` for the Netbox device id. Starting it
  with `<export_correlation_prefix><account>:` is required: the import only
  leaves out CIs with that start (see
  [Import](import.md#cis-the-syncer-exported-itself)), and only then the
  export may still change the `correlation_id` later. With any other text
  after the prefix (e.g. `cmdbsyncer:netbox:{{ id }}`) the CI comes back as
  a host with the next ServiceNow import — decide on the scheme before the
  first export.

The old host stays in the Syncer until an import removes it. Set
`delete_host_if_not_found_on_import` on the import account (e.g. Netbox, see
[Global Options](../basics/accounts.md#global-options)), so the old host
disappears with the next import. Otherwise both hosts have the same serial
and hit the same CI: one of them fails with `… was already written for …
in this run`, and the CI carries the name of whichever host comes first.

## Hosts from ServiceNow are Never Exported

A host whose source account is a ServiceNow account — i.e. it was imported
from ServiceNow — is skipped by the export, whatever the rules say. Exported,
it would come back as a second CI. With `--debug` the export prints
`* Skip <host>: imported from ServiceNow`.

The guard looks at the **current** owner of the host. If another import
(e.g. Netbox) takes the host over, the guard no longer applies — see
[Loop Prevention](bidirectional.md#loop-prevention).

## Dry Run

```
./cmdbsyncer service_now export_hosts ACCOUNTNAME --dry-run
```

A dry run logs in and **reads** ServiceNow — the OAuth token request and all
lookups are real — but sends no POST or PATCH and stores no `sys_id`. It
prints every planned create with all its fields and every planned update
with the changed fields:

```text
 * Create cmdb_ci_ip_switch sw-acc-04
     asset_tag: 'AT-00006'
     correlation_id: 'cmdbsyncer:snow-export:sw-acc-04'
     device_type: 'switch'
     install_status: '2'
     manufacturer: 'Hewlett-Packard'
     model_number: 'CX 6300M'
     name: 'sw-acc-04'
     operational_status: '2'
     serial_number: 'SN0000000004'
 * Update cmdb_ci_ip_switch sw-acc-01: short_description
     short_description: 'Access switch, floor 2'
 * Already up to date cmdb_ci_ip_router rtr-01
 -- ServiceNow export (dry run, nothing written): created: 1, updated: 1, unchanged: 1, errors: 0
```

The dry run log writes request bodies at INFO level, with secrets masked:
the OAuth token request shows `client_secret` as `***REDACTED***`.

## Output and Errors

Every run ends with one summary line, which also goes into the log entry:

```text
 -- ServiceNow export: created: 24, updated: 0, unchanged: 0, errors: 0
```

- A host that fails — no class, ambiguous match, class mismatch, a CI
  already written for another host, an error answer of ServiceNow — is
  counted in `errors`, printed as `Error in process: …` and recorded as
  `export_error <host>` in the log entry; the export goes on with the next host. With `--debug` it stops at
  the first error with a traceback.
- A refused login (401, or no OAuth token) stops the whole run at once:
  `ServiceNow export (ABORTED, login refused)`, followed by
  `ServiceNow export failed: <reason>`.

**Exit code.** `./cmdbsyncer service_now export_hosts ACCOUNT` exits with
**1** when the export failed or was aborted (e.g. login refused) or any host
had an error, and with **0** otherwise — a script or pipeline can check it
directly. A dry run follows the same rule. The cron job *ServiceNow: Export
hosts* is not affected: it records the error in the log entry as before.

The messages and their causes are listed in [Troubleshooting](troubleshooting.md).

## Retries and Rate Limits

| Answer | Repeated for | How |
| :----- | :----------- | :-- |
| 429 Too Many Requests | every method (the request was refused, repeating is safe) | up to 3 times, after `Retry-After`, else after 1, 2, 4 s |
| 503 Service Unavailable | **reads only** (GET) — a write may already be done | same |
| 401 with OAuth | every method | once, with a new token |

A `Retry-After` longer than 30 seconds is not waited for: the request fails
with the error. Each retry is printed as
`ServiceNow answered 429, try 1 of 3 again in 2s`.

## Debugging

The rules of a single host, with the resulting CI class, fields and
identifier fields:

```
./cmdbsyncer service_now debug_host HOSTNAME
./cmdbsyncer service_now export_hosts ACCOUNTNAME --debug-rules HOSTNAME
```

In the web interface, open the host's **Debug** page and pick the target
**ServiceNow CI**, or the **Host Flow** with target *ServiceNow*. The debug
output runs without an account, so `<export_default_class>` and
`debugmode` stand where the account's values would be.

The output shows `THIS HOST IS IGNORED BY local RULE` for a host an
`ignore_host` rule matches. `--debug` on `export_hosts` shows every request
and answer (credentials masked) and stops at the first error. See also
[Debugging](../basics/debug_rules.md).

## Command Line

| Command | Purpose |
| :------ | :------ |
| `./cmdbsyncer service_now export_hosts ACCOUNT` | Export |
| `… export_hosts ACCOUNT --dry-run` | Read ServiceNow, write nothing, print the planned changes |
| `… export_hosts ACCOUNT --debug` | Show requests, stop at the first error |
| `… export_hosts ACCOUNT --debug-rules HOST` | Only show the rule outcomes of one host |
| `./cmdbsyncer service_now debug_host HOST` | Same as `--debug-rules` |
| `./cmdbsyncer service_now import_hosts ACCOUNT` | [Import](import.md) |
| `./cmdbsyncer service_now inventorize_data ACCOUNT` | [Attach child tables](import.md#network-adapters-and-databases-of-a-server) |

Cron jobs: *ServiceNow: Export hosts*, *ServiceNow: Import hosts*,
*ServiceNow: Inventorize data*.

The pages of the module (Query Table, Rewrite Attributes, Export Rules) need
the user role `servicenow`. The rules can be exported and imported with
[Rule Import/Export](../basics/rule_import_export.md), rule types
`servicenow_rules` and `servicenow_rewrite`.
