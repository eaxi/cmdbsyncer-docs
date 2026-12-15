# Use CMDBsyncer as a Simple CMDB

CMDBsyncer can be used as a lightweight CMDB, even without a full external source system.
In this mode, you create and maintain objects and hosts directly in the UI.

## What CMDB mode does

If `CMDB_MODE` is enabled, you can manage CMDB-like data directly inside CMDBsyncer:

- Create **Objects** (for example application, network, contact, group)
- Create **Templates** and assign them to hosts/objects
- Maintain custom fields (`cmdb_fields`) with your Data

## Enable CMDB mode

In your `local_config.py`, enable CMDB mode:

```python
config = {
  "CMDB_MODE": True,
}
```
Thats default enabled with Syncer Version 3.12.4.

## Create hosts

1. Open **Hosts**.
2. Click **Create** → **One host**.
3. Fill basic data:
   - `hostname`
   - `object_type`
   - `available`
   - optional `cmdb_templates`
4. Add or update CMDB fields in the form.
5. Save.

Hosts created this way are treated as CMDB-managed entries inside the syncer.

### Add several hosts
<span class="since">Since 4.3</span>, extended in 4.5

In CMDB mode **Create** → **Several hosts (paste or upload)** in the host list
opens the dialog **Add hosts**. Paste hosts into the text field or upload CSV /
YAML files. Both open the same [import preview](#the-import-preview) before
anything is created.

!!! note "Changed in 4.5"
    Until 4.4 the host list had the buttons *Bulk add hosts* and *Import CSV*
    next to *Export CSV*. They are now one dialog under **Create**, and the CSV
    export is **Export** → **CSV**.

#### Upload files

Upload either **one CSV file** or **one or more YAML files** (`.yml`, `.yaml`)
at once. A CSV holds one host per row and needs a header row. Mixing CSV and
YAML, or several CSV files, is refused.

A YAML file can hold one or several hosts:

- a mapping of `key: value` pairs is one host,
- a list of such mappings is one host per entry,
- several documents separated by `---` are one host (or list of hosts) each.

Every key becomes a column. Nested values (lists, mappings) are kept as JSON
text.

```yaml
hostname: srv01.example.com
location: dc1
api: https://api.example.com:6443
---
hostname: srv02.example.com
location: dc2
api: https://api2.example.com:6443
```

YAML that is not strictly valid is read once more by a tolerant parser for flat
`key: value` files, which is the usual case for files carrying certificates: in a
`key: |` block every following line belongs to the block, whatever its
indentation, up to the next `key:` line at the start of a line. A PEM chain whose
lines start at column 0 therefore comes out clean:

```yaml
hostname: srv03.example.com
ca_certificate: |
  -----BEGIN CERTIFICATE-----
MIIBszCCAVmgAwIBAgIUexample
  -----END CERTIFICATE-----
```

If neither works, the error names the file and the first line that is not a
`key: value` line.

#### Paste hosts

Paste the hosts into **Hostnames, CSV, YAML or key/value list** and choose the
**Format**:

| Format | Content |
| :----- | :------ |
| Auto detect | Default. Text starting like YAML (`key: value`, `---` or `- key: value`) is read as YAML, text that looks like CSV as CSV, anything else as a host list |
| Host list | One hostname per line |
| CSV | CSV with a header row |
| YAML | As in the file import, hosts separated by `---` |
| Key/value list | One `key: value` per line, see below |

A **key/value list** is meant for data copied out of a mail, a ticket or a
spreadsheet:

- a line is `key: value`, `key=value` or `key<TAB>value`,
- it is split at the **first** separator, so `api: https://api.example.com:6443`
  keeps its port,
- an empty line or `---` starts the next host,
- `key: |` starts a block that runs to the next `key:` line; inside a block a
  line ending in `=` stays part of the value, so base64 certificate lines are
  kept.

```text
hostname: srv01.example.com
api: https://api.example.com:6443
api_token=0123456789abcdef

hostname: srv02.example.com
api: https://api2.example.com:6443
api_token=fedcba9876543210
```

Auto detect never picks the key/value list, choose it explicitly.

#### The import preview

Pasted hosts and uploaded files open the preview first. It shows:

- **First row contains column names**: for a CSV, untick it if the header is
  missing, the columns are numbered then.
- **Hostname column**: which column holds the hostname (any header works, not
  just `hostname`). It is marked in the table.
- **Columns for the Secret Store** (with the Secret Store role only): ticked
  columns do not become labels, their values are stored in the
  [Secret Store](../basics/secret_store.md), bound to the imported host, and
  rules reach them with `{{ secret('column') }}`. Columns whose name contains
  `token`, `password`, `secret`, `certificate` or `cert` are ticked for you.
- **Account**: the account every new host of this import (and with it its
  secrets) belongs to. Users [restricted to accounts](../installation/authentication.md#restricting-a-user-to-accounts)
  are only offered, and only allowed, their own accounts.
- **Move existing hosts into this account**: off by default, see
  [existing hosts](#existing-hosts).
- **Assign templates**: optional, one or more (Ctrl or Cmd click selects
  several), for every host without its own.
- **Templates by column value**: optional. Pick the column that names the
  templates, for example an area. Tick **The column holds comma separated
  values** when a cell lists several, like `area-a,area-b`. A table then lists
  every value of the column with a template to pick; a template with a similar
  name is preselected. A host gets the templates of all its values in addition
  to the ones picked above, ahead of them, so between templates of the same
  priority the one of the value wins. A host with its own templates (see below)
  keeps them. The column still becomes a label.

Up to 500 hosts the table is **editable**: change any value, add a column with
**Add column**, and give single hosts their own templates with **Templates per
host**, which shows a template column. Templates selected there replace the ones
picked above for that host, none selected keeps the ones above. Hiding the column
again drops these choices. Multi-line values such as
certificates get a text area. A bigger import shows the first rows read only.

Every column other than the hostname, `folder`, `lifecycle_state`,
`inventory_<name>` and the Secret Store columns becomes a host label (a
`label_<name>` prefix is stripped for the Export CSV round-trip);
`inventory_<name>` columns go to the inventory.

**Start import** creates or updates the hosts. The result names how many hosts
were created and updated and how many secrets were stored.

##### Existing hosts

A host that already exists keeps the templates it has, the templates of the
import are added. What else happens depends on its account:

| Existing host | Result |
| :------------ | :----- |
| In the account picked for the import | Updated with the values of the import |
| In another account | Gets only the templates. Account, labels and fields stay, so its own import keeps updating it |
| In another account, *Move existing hosts into this account* ticked | Moves into the picked account and is updated with the values of the import |

To give a list of existing hosts more templates, paste their names as a host
list, pick the templates and start the import.
 A restricted user
cannot overwrite or take over an existing host outside their scope, and only
assigns templates they are allowed to.

#### Secrets on the host overview

The overview of a host has a **Secrets** row with the Secret Store entries bound
to it: key, kind, the reference for rules (e.g. `{{ secret('api_token') }}`), the
value masked as `******` and links to the entry and, with the role to show
values, to the value itself. See [Secret Store](../basics/secret_store.md).

## Create objects

1. Open the admin UI.
2. Go to **Objects** → **All Objects**.
3. Click **Create**.
4. Fill:
   - `Object Name`
   - `Object Type`
   - `CMDB Fields` (key/value pairs)
5. Save.

Objects are stored as internal CMDB entries and can be used by rules, filters, but not host exports.


## Use Account object mode (`cmdb_object`) for external imports

You can also import objects from external sources and still treat them as CMDB-managed entries in CMDBsyncer.

In the related account, enable object mode and set `cmdb_object`:

- Enable `cmdb_object`
- If`is_object` is enabled, the data can be used in rules, but will not exportet to systems like Checkmk
- Set the matching `object_type`

## Create and use templates

Templates are special CMDB objects used to standardize fields.

1. Open **Objects** → **Templates**.
2. Create or edit a template with:
   - template name
   - Add `CMDB Fields`
   - optional conditions under **Assign by Conditions**
3. Save.

### Assign a template by conditions
<span class="since">Since 4.5</span>

Under **Assign by Conditions** a template takes condition blocks. Each block
has a condition type (all must match, any can match, or every host) and
conditions on the hostname or on attributes, like a rule. See
[Conditions](../basics/conditions.md). **Add Condition Block** adds a block.

The template matches a host when one of its blocks matches. One template can so
cover hosts that need different conditions, like `site` is `dc1` in one block,
and `os` is `linux` and `env` is `prod` in another.

A template saved before blocks existed shows its conditions as the first block
and stores them as one on the next save.

The template then goes to every host the conditions match, and comes off a host
it was given to by the conditions once that host stops matching. This happens when the template is saved and every time a
host is saved with changed labels, inventory or account, by an import, the GUI,
the API or the command line. The conditions see the account
(`SOURCE_ACCOUNT`), the labels and the inventory of the host, not the
attributes of other templates or of rules.

After saving a template, the hosts get or lose it in the background, since
matching every host can take longer than a page may load. The result is in the
**Log**, with the hosts added and removed per template.

A template assigned by hand stays on the host, also when its conditions do not
match. A template without a block is only assigned by hand or by an import
account.

To re-run the conditions of a template, for example after hosts were changed
directly in the database, select it in **Objects** → **Templates** and run
**Re-apply conditions**. Templates without conditions are skipped. This also
runs in the background, the result is in the **Log**.

On the command line the conditions of all templates are re-applied at once:

```bash
./cmdbsyncer sys update_cmdb
```

#### From the CMDB Match Rule

Up to 4.4 a template had a **CMDB Match Rule** (`label_key:label_value`). It
only added the template to matching hosts and kept every other assignment.
`./cmdbsyncer sys self_configure`, which runs on every container start, turns it
into one condition (attribute `label_key` equals `label_value`) and applies it.
Every host that carries the template keeps it, the condition only takes off
what it gives from then on. A template that already had conditions keeps them
and the pattern is dropped.

### Templates from Custom Attributes

Rules of the [Custom Attributes](../basics/custom_attributes.md) that set a
group, an owner or a site per condition can become templates. Open **Global
Custom Attributes** and click **Create Templates**, then pick the attribute.

Every enabled rule setting it is listed with its conditions, its value and the
number of hosts the conditions match. Per rule enter:

| Field               | Description                                                                                 |
| ------------------- | ------------------------------------------------------------------------------------------- |
| Template name       | Suggested from the value of the attribute.                                                  |
| Template attributes | One `name: value` per line. Suggested from all attributes the rule sets, Jinja is kept.     |

**Create templates** creates a template for every ticked rule, with the
conditions of the rule, and disables the rule. The hosts the conditions match
get the template in the background, the result is in the **Log**. The rule is
disabled so the attribute does not come twice. The rule is not deleted:
enabling it again and archiving the template goes back.

Rules given the same template name and the same attributes become one template
with the conditions of each rule as a condition block. A template that exists
with this name and these attributes gets the conditions of the rules added as
blocks, so rules can also be turned into
templates one after the other. Nothing is created when a name is empty, when
rules of the same name have other attributes, or when the name exists with
other attributes or is not a template. The page then keeps what was entered and names the problem
next to each rule. A rule whose template name has other attributes can still
be added with **Add anyway**: its conditions become a block of that template,
and the template keeps its attributes.

Differences to the rule:

- When several rules match a host, the last rule wins. Several templates on a
  host give the value of the first template providing it. The page warns when
  hosts match more than one of the listed rules.
- A label the host has itself wins over the template, while the rule overwrote
  it.
- The conditions see labels, inventory and account. A rule condition on an
  attribute set by another rule or by a template does not match on the
  template.

You need the Objects permission and no account or template restriction.

### Assign or remove a template on selected hosts

In the **Hosts** list, select the hosts and pick an action from **With selected**:

- **Set Template**: adds the ticked templates to every selected host, in the order of the list. Templates the host already carries stay. A filter field above the list narrows it by name.
- **Remove Template**: takes the ticked templates off every selected host. Its other templates stay, and hosts without them are left alone.

A template set by hand stays, also when its conditions do not match the host. A template with conditions removed by hand from a host they match comes back the next time the host is imported or saved with changed labels.

The page size of the list goes up to 500 hosts, so larger groups can be selected in one go.

### Assign or remove a template for a list of hostnames

For a list of hostnames from a ticket or a spreadsheet, open **Data Quality**
and the tab **Templates**. Paste the hostnames (one per line, or
separated by commas or spaces), pick one or more templates (Ctrl or Cmd click
selects several) and choose **Assign templates** or **Remove templates**. A host
gets the templates in the order of the list, which decides between templates of
the same priority.

Rows copied from a spreadsheet or a CSV with semicolons or tabs between the
columns work too: the hostname column is the one under a header like `hostname`,
else the first one. With `LOWERCASE_HOSTNAMES` the pasted names are lowercased
like on an import.

Pasted CSV can take the templates from another column, like the [import
preview](#the-import-preview) does: after **Show affected hosts** the page
offers **Templates by column value**. Pick the column, tick **The column holds
comma separated values** when a cell lists several, like `area-a,area-b`, and
pick a template for every value; a template with a similar name is preselected.
A host gets the templates of all its values in addition to the ones picked
above, ahead of them, so between templates of the same priority the one of the
value wins. Then **Show affected hosts** again.

**Show affected hosts** changes nothing yet. It lists which hosts get or lose
which templates, which ones already have them (or don't carry them), hosts no
template was picked for, and names that are not found. Archived hosts
and hosts outside your account or template restriction count as not found. The
button below the list applies the change; it needs the Hosts permission.

Hosts without a template are found in the host list: **Add Filter** →
**Has CMDB Template** → *Not assigned*.
To leave out the hosts of an account, for example a source whose hosts need
no template, add **Account** with *not contains*, once per account. Tick the
hosts and assign with **With selected** → **Set Template**.

More host list filters:

- **Project**: the hosts of a project, or *No project*.
- **No Autodelete**: the hosts an import never archives, or the others.
  **With selected** → **Protect from Autodelete** / **Allow Autodelete**
  sets or clears it for the ticked hosts.
- **Label missing**: enter a label key. Lists the hosts without a value
  for it: the label is missing or empty and no active template of the
  host fills it.

Most filters also have an opposite operation that lists the hosts the plain
one leaves out: *not regex* for Hostname, *not contains* for CMDB Template,
Account and the Checkmk Folder Pool, *does not match* for the Key:Value
filters and *is not* for Lifecycle State, Project and the Checkmk Site Pool.
Pick it in the operation field of the filter.

### Archived templates

If you delete a template it is archived (soft-deleted) and stops taking effect: it no longer contributes any field to the hosts that carry it, it is not assigned to new objects/hosts and it cannot be picked in a form. The existing assignments are kept, so restoring the template from **Archive** brings its fields back. In the host list such a template is shown as `(archived)`.

### Merged attributes

By default a field only fills a gap: a value the host carries itself wins,
and if several templates provide the same field one of them wins and the
others are dropped. Which one is set by the **Priority** of the template: the
higher priority wins, with the same priority the template assigned first. Give
for example a `DB-mssql` template priority 10 and keep a `windows` template at
0, then a Windows database server gets the `group` of `DB-mssql`. The host view
shows the values that are not used struck through. In **Objects** → **Templates** the
arrows in the Priority column raise or lower it by one.

For attributes that are really lists — contact groups, tags, service lists —
that is the wrong rule. List them under **Configuration** → **System Config**
→ **Merged attributes**, one attribute key per entry. Such an attribute is
then collected from every template the host carries, comma separated, and
appended to the host's own value.

Example with `contact_groups` listed as merged: a host carries the templates
`base` (`contact_groups = ops`), `db` (`contact_groups = dba`) and `net`
(`contact_groups = net`) and exports `contact_groups = ops,dba,net`. Without
the entry it exports `contact_groups = ops`.

The list is kept centrally on purpose: whether an attribute is a list is a
property of the attribute, so no template edit can change how another
template behaves. Values that are already comma-separated lists keep their
order and duplicates are dropped, so the same entry in two templates does
not show up twice. Changing the list clears the host attribute caches.

### Jinja in template values

Field values on a template can use Jinja and reference the host's labels,
inventory and `HOSTNAME`. Rendering happens when the template is merged
into the host's attributes (i.e. at sync / debug time), so the template
itself stores the raw expression.

Example field on a template:

```
description = Server {{ HOSTNAME }} for {{ environment }}
```

Applied to a host with label `environment: prod`, the resulting attribute
is `description = Server web01 for prod`. Values without `{{ ... }}` are
passed through unchanged. Missing variables render as empty strings (the
syncer's default `ignore` mode).

## Define default CMDB fields in local_config.py

You can predefine CMDB fields globally and per object type via `CMDB_MODELS`.
Use `application/config.py` as the structure reference, then override it in `local_config.py`.

### Example

```python
config = {
  "CMDB_MODE": True,
  "CMDB_MODELS": {
    "host": {
      "ipaddress": {"type": "string"},
      "environment": {"type": "string"}
    },
    "network": {
      "cidr": {"type": "string"}
    },
    "all": {
      "owner": {"type": "string"},
      "managed": {"type": "boolean"}
    }
  }
}
```

### How it works

- `all`: fields added for every object/host type
- `<object_type>` (for example `host`, `network`): fields only for that type
- supported field types in forms:
  - `string`
  - `boolean`

When you save a host/object, missing configured fields are added automatically to `cmdb_fields`.

## Approval workflow for critical labels

Operators can opt into four-eyes review for selected labels. List the
label keys you want gated in `local_config.py`:

```python
config = {
  "APPROVAL_REQUIRED_LABELS": ["criticality", "environment"],
}
```

Whenever a user without the **Skip the approval queue when editing
critical fields** role changes one of those labels, in the host form or
with **Bulk Edit Labels**, the new value is queued in **Approvals** rather
than written. Users with the **Approve or reject pending field changes**
role decide on each entry; an approve applies the change to the host, a
reject keeps the old value. Nobody can approve their own change except a
global admin, so this needs a second person with that role. The navbar shows a "N waiting" badge while the
queue is non-empty.

Empty list (default) disables the workflow — every change goes straight
to the host as before.

## Saved Searches (filter presets)

The Hosts list shows a **Saved Searches** bar above the table. Apply
your filters / search / sort, click **Save filter** next to the search box
(until 4.4 **Save current filter** in the Saved Searches bar) and pick a
name — the URL fragment is captured as a named preset that re-opens
the same view with one click. Presets are private to the operator that
created them; ticking **Share with other operators** broadcasts them
without giving away ownership (only the owner can delete a preset).

Manage all your presets from **Settings → Saved Searches**.

## Data Quality dashboard

The **Data Quality** menu item opens a page with the tabs **Overview**,
[Attribute Values](../basics/attribute_values.md),
[Checks](../basics/data_quality_checks.md),
[Filtered Hosts](../basics/filtered_hosts.md), [Cleanup](../basics/data_cleanup.md)
and **Templates**. The Overview summarises the state of
your fleet without scrolling through Hosts. It shows:

- **KPI scorecard** at the top — live, stale (with %), hosts missing
  CMDB fields (with %), duplicate clusters and silent sources, each
  colour-coded so problems stand out at a glance.
- **Per-source breakdown** — live count, stale count, archived count
  and the most recent `last_import_seen` per source account. Sources
  whose last delivery is older than 24 hours get an orange badge,
  older than 7 days a red one.
- **Per-object-type breakdown** — same totals split by `object_type`,
  including the share of hosts with empty CMDB fields per type.
- **Most-missed CMDB fields** — every configured field, sorted by how
  many hosts are missing it. Lets you fix the biggest gap first
  instead of working through a host-by-host list.
- **Lifecycle distribution** across the live fleet.
- **Configured accounts with no live hosts** — enabled, non-CMDB-store
  accounts that haven't delivered anything. Catches forgotten imports
  and silently broken auth.
- **Possible duplicate hostnames**: hostnames normalised to lowercase
  alphanumerics so `web01`, `WEB01.dc1` and `web-01` all collide. Each
  name shows the account it was imported from. The first 50 groups are
  listed, **Show all** lists every one. A click on a name opens a panel with
  its labels and inventory, the link icon next to it opens the host list.
  Tick the hosts to remove, or tick in bulk: the chip of an account ticks
  all its hosts, **All but one per group** keeps the first host of every
  group. Then click **Archive ticked hosts** (needs the Hosts permission):
  they are archived like with Delete in the host list, an import does not
  bring them back, and they can be restored from **Objects** → **Archive**.
- **Hosts with empty CMDB fields** — sample of hosts whose
  `CMDB_MODELS[<type>]` declares a field that is still blank.

Every table has a small **CSV** link that streams that section as a
CSV file, so findings can be handed off to ticketing without
copy-pasting. Apart from archiving duplicates, fixes happen on the
regular Hosts list, the Archive view, the Cleanup tab or via the
`sys mark_stale` cron. The tab
[Templates](#assign-or-remove-a-template-for-a-list-of-hostnames)
assigns a template to pasted hostnames or removes it from them.

## First-class CI types

Beyond Hosts, the syncer ships with three opinionated CI types you can
create from **Objects → All Objects**:

| Object Type | Default fields (override in `local_config.py`)            |
|-------------|-----------------------------------------------------------|
| Service     | `owner`, `criticality`, `sla`, `description`              |
| Application | `owner`, `criticality`, `repo_url`, `description`         |
| Location    | `address`, `city`, `country`, `room`                      |

Selecting one of these object types when creating an object pre-populates
`cmdb_fields` from `CMDB_MODELS[<type>]`, plus anything you put under
`CMDB_MODELS['all']`. Empty defaults are added on save so the form stays
predictable across upgrades.

The relation system above pairs naturally with these CI types — for
example a Service `runs_on` an Application, an Application `runs_on` a
Host, and the Host is `member_of` a Location.

## Host details

In CMDB mode the Overview of a host is grouped into cards. The first names
what the host is: its lifecycle state, account, last import, CMDB templates
and a lock when **No Autodelete** protects it. Below follow the labels (with
the differences of a shadow source, if there are any), the relations with a
link to the graph, the inventory and the secrets. The log and the technical
fields (import id, raw data, cache, pool folder) are folded at the end. Empty
fields are left out.

In the lists of Hosts, Objects and Templates the eye icon (View Record) opens
the record in a side panel over the right part of the list: type, account, lifecycle,
templates and last import, then the labels and the inventory, with a field
to filter them. **Open** in the panel, or Ctrl or Cmd click on the icon,
opens the full Overview. The bug icon (Debug) opens the debug page of the
host in the same panel. Drag the left edge of the panel to make it wider;
the browser keeps the width.

## Host relations (Impact Chain)

Hosts can carry typed links to other hosts. Open a host's Detail page to
see the **Relations** block with all outgoing edges plus an **Inbound
(Impact Chain)** section that lists every host pointing back at this one.
A user limited to accounts or templates only sees related hosts within them,
an archived host is marked. In the edit form the target of a relation is
found by typing part of its name; templates and the host itself can't be a
target.

Available relation types:

| Type          | Inverse label    | Use it for                              |
|---------------|------------------|-----------------------------------------|
| `depends_on`  | Required by      | Service / app dependencies              |
| `runs_on`     | Hosts            | VM/container → physical host            |
| `member_of`   | Contains         | Host group / cluster / pool membership  |
| `parent_of`   | Child of         | Logical parent / child hierarchy        |
| `connects_to` | Reachable from   | Network / replication links             |

Edges are stored on the **outgoing** side only — the inbound view is
computed at render time, so renaming a relation type stays consistent
without a second write.

Each entry tracks a `source` field (`manual` by default, plugins can set
their own value) so manual links can be told apart from imported ones.

### Relations set by imports

Since 4.5.2 some imports set relations themselves, in CMDB mode only:

| Import                    | Relation                                      | Source   |
|---------------------------|-----------------------------------------------|----------|
| Netbox Virtual Machines   | VM `runs_on` the device it is assigned to     | `netbox` |
| Netbox Devices            | Device in a device bay `member_of` its parent | `netbox` |
| VMware Inventorize (both) | VM `runs_on` its ESXi host                    | `vmware` |

The target must already exist in the Syncer as host or object, under the
name the source system uses for it. A host the hostname rewrite of its
account renamed is found by its original name. If the target is missing,
there is no relation; it appears with the first run after the target was
imported.

Every run keeps this relation current: when a VM moves to another host,
the relation moves along, and it is removed when the source names no
target anymore. Relations with another source, like manual ones, stay
untouched.

## Stale data detection per account

Each account exposes two custom fields driven by the maintenance plugin:

- **`stale_after_days`** — number of days without an import after which a
  host counts as Stale. `0` (default) disables the check.
- **`auto_archive_when_stale`** — when `True`, stale hosts are
  soft-deleted automatically; when `False` (default) they only get a
  Stale badge and a `stale_since` timestamp.

The check runs from cron (`Syncer: Mark Stale Hosts`) or manually with:

```bash
./cmdbsyncer sys mark_stale <account>
```

A fresh import on a previously stale host clears the badge automatically.

## Soft delete and Archive

Hosts that disappear from a source system are no longer hard-deleted.
Instead they are **archived**: lifecycle state moves to *Archived* and a
`deleted_at` timestamp is recorded. The same applies to the
`sys maintenance` cleanup of stale hosts.

The **Objects → Archive** menu lists every archived host with the deletion
timestamp and reason. From there you can:

- **Restore** — bring a host back to lifecycle state *Active*. Use the
  per-row <span class="since">Since 4.3</span> Restore button for a single
  host, or the bulk *Restore* action for several at once. The days until the
  host counts as stale or unseen start anew with the restore. With
  `delete_host_if_not_found_on_import`, the next import archives it again if
  the source still doesn't deliver it, unless the host has `no_autodelete` set.
- **Hard Delete** — irreversible removal; requires the *Permanently delete
  archived objects* permission. Every permanent delete, also by the purge of
  `sys maintenance`, writes a log entry with source `host_hard_delete` that
  names the hosts and who deleted them (the user, or `CLI`).

The Archive itself requires the *Hosts*, *Objects* or that permission. Users
restricted to accounts or templates only reach archived hosts within their
restriction.

Archived hosts are excluded from the regular Hosts list, exports and
sync runs, but they still show up in the API for tooling that wants to
audit removals.

## Assigning the account of a host
<span class="since">Since 4.3</span>

Every host is bound to a **source account**. You can set it in two places:

- **On the host edit form** — the *Account* field is a dropdown. Saving a
  host no longer forces it to the internal CMDB account; you pick the
  account explicitly.
- **In bulk** — select hosts in the list and use the **Set Account** action
  to reassign many at once.

Users that are [restricted to accounts](../installation/authentication.md#restricting-a-user-to-accounts)
only ever see and can pick their own accounts here.

## Lifecycle states

Every host carries a Lifecycle state independent of `available`:

- **Planned** — the host is on the roadmap but not yet built.
- **Staged** — built but not yet in production.
- **Active** — in productive use (default for new and legacy hosts).
- **Decommissioned** — taken out of service, kept for reporting.
- **Archived** — read-only record, scheduled for eventual cleanup.

The state shows as a badge in the host list, can be filtered, and can be
changed for many hosts at once via the **Lifecycle: …** bulk actions.
Lifecycle changes are stamped with a timestamp and written into the host log.

## Notes

- Keep `CMDB_MODE` enabled if you want to maintain CMDB data in the UI.
- After changing `local_config.py`, restart the application.
- Start with a small set of required fields in `CMDB_MODELS` and extend gradually.
