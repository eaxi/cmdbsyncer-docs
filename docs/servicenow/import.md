# Import from ServiceNow

The import reads Configuration Items with the ServiceNow
[Table API](https://docs.servicenow.com/bundle/latest-application-development/page/integrate/inbound-rest/concept/c_TableAPI.html)
and turns every record into a host of the Syncer. A typical source is the
`cmdb_ci_server` table, but any table works — `cmdb_ci_linux_server`,
`cmdb_ci_win_server`, `cmdb_ci_ip_switch`, `cmdb_ci` or a custom table.

## How to Set it Up

1. In ServiceNow, create an API user that can read the CMDB tables you want
   to import (`cmdb_read` is enough for an import-only account). The
   complete setup, including OAuth, is described in
   [ServiceNow Setup](servicenow_setup.md).
2. Create an [Account](../basics/accounts.md) of type **ServiceNow** and fill
   in the fields described in [Account](account.md): at least `address`,
   the credentials and `tables`.
3. Check the account with **Modules → ServiceNow → Query Table**
   (see [Query a Table](#query-a-table)) before the first import.
4. Import the data using a [Cron Job](../basics/cron.md)
   (*ServiceNow: Import hosts*) or from the command line:

   ```
   ./cmdbsyncer service_now import_hosts ACCOUNTNAME
   ```

   `--debug` shows every request and stops at the first error.

The plugin pages through each table with `sysparm_offset` / `sysparm_limit`,
so tables of any size are imported completely. With an empty `sysparm_limit`
neither parameter is sent and each table is read in one request. Every record
becomes a host whose labels are the record's fields; reference fields are
folded down to their display value (with `sysparm_display_value=true`, the
default). The record's `sys_id` is always among the labels, which is what the
[reverse path to Netbox](bidirectional.md) stores in Netbox.

A record whose `hostname_field` is empty is skipped and counted in the log
entry of the run (`skipped_without_hostname`).

## CIs the Syncer Exported Itself

When the same Syncer also [exports](export.md) to ServiceNow, the import would
read the CIs of its own export again and create a second host for each of
them. To prevent that, the import leaves out every record whose
`correlation_id` starts with `<export_correlation_prefix><account>:` of one
of the ServiceNow accounts of this Syncer (default prefix `cmdbsyncer:`, e.g.
`cmdbsyncer:snow-export:`) — the start every CI created by the export of that
account carries. A CI someone else marks with the prefix alone, e.g.
`cmdbsyncer:netbox:42`, is imported.

- The check is on by default: `import_exclude_own_records = True`. Set it to
  `False` to import every record.
- It needs the `correlation_id` field. If the account limits the fields with
  `sysparm_fields`, the import asks for `correlation_id` in addition and drops
  it from the labels again afterwards.
- The import prints how many records it left out, e.g.
  `Imported 1 objects from cmdb_ci_ip_switch, left out 17 created by this Syncer`,
  and the log entry of the run carries `skipped_own_records`.
- **Query Table** shows such a record without a hostname, as the import
  would not create it.
- Use the **same `export_correlation_prefix` on all ServiceNow accounts** of a
  Syncer. The import account combines its own prefix with the names of all
  ServiceNow accounts, not with the prefix of the export account.
- Renaming an exporting account (or deleting it) makes its CIs foreign: the
  import reads them again, and the export no longer finds them by
  `correlation_id`.

!!! note
    The export only stamps its `correlation_id` on a CI it creates, or on an
    existing CI whose `correlation_id` is still empty (see
    [Matching](export.md#how-the-export-finds-an-existing-ci)). Such a matched
    CI, e.g. one created by Discovery and found by its serial number, is from
    then on treated as an own record and no longer imported. With
    `serial_number` among the `export_identifier_fields` this happens to
    every existing CI without a `correlation_id` that the export finds by its
    serial number. The default `correlation_id` finds no foreign CIs.

## Master Account and Ownership

A host belongs to the account that imported it last: if a second import
delivers a host with the same name, it takes the host over. Only an account
with **Is Master** (see [Accounts](../basics/accounts.md)) owns its hosts
exclusively — an import of another, non-master account leaves them alone.

For a ServiceNow import that runs next to a Netbox import, decide which system
owns which hosts:

- Import CIs that exist **only in ServiceNow** (created by hand, by Discovery,
  by another tool) with an account that has **Is Master** set and the role
  **Main source**. A later Netbox import of the same device — e.g. after the
  [reverse export to Netbox](bidirectional.md) created it there — is then
  refused with `Host … not saved: owned by master <account>`.
- Hosts imported by a ServiceNow account are **never exported back to
  ServiceNow**, see [Export](export.md#hosts-from-servicenow-are-never-exported).
  This guard only works while the ServiceNow account owns the host, which is
  why the master flag matters.

## Behind an API Gateway

Not every installation talks to the instance directly — an API gateway in
front of it publishes the same tables under its own context path, for
example `https://gateway.example.com/servicenow/table/cmdb_ci_unix_server`
instead of `https://instance.service-now.com/api/now/table/cmdb_ci_unix_server`.

If the gateway also wants a key or tenant header of its own, put it into the account's `custom_headers` field.

Put the part in front of `/table/<name>` into `api_path`: `/servicenow` for
the example above, or an empty value if the gateway offers the tables
straight behind the address. The account keeps working as before when the
field is not set at all — then `/api/now` of a plain instance is used.

## Network Adapters and Databases of a Server

Tables like `cmdb_ci_network_adapter` or `cmdb_ci_db_instance` do not hold servers — their records belong *to* a server. Importing them as hosts of their own would fill the Syncer with objects that are not hosts. Put them into `inventorize_tables` instead, together with the field that names the server they belong to:

```
inventorize_key            = snow
inventorize_tables         = cmdb_ci_network_adapter:cmdb_ci, cmdb_ci_cluster:rel
inventorize_relation_types = Contains::Contained by
```

Every entry is one table and the way its records find their host, and the list grows the same way for every further table you want to read.

### The two matchers

`table:<field>` — the named field of the record holds the name of the host. `cmdb_ci_network_adapter` carries a `cmdb_ci` reference to its server that way. **Query Table** shows every field of a record, so you can see which one holds the server name; with `sysparm_display_value=true` it contains the name itself, not the sys_id.

`table:rel` — the host is looked up in ServiceNow's relationship table `cmdb_rel_ci`. Use it for the many CI classes that carry no reference of their own — a cluster, an application or a database is linked to its server there, not through a field. Both directions are searched, so it does not matter whether your host stands in `parent` or in `child`.

Reading the whole relationship table would be slow, so narrow it to the types you care about:

```
inventorize_relation_types = Contains::Contained by
```

Several types are separated by commas, an empty value reads them all. The types are the ones ServiceNow shows on the relationship, e.g. `Contains::Contained by`, `Runs on::Runs`, `Owns::Owned by`. The table is read once per run, however many tables use `rel`.

Then run:

```
./cmdbsyncer service_now inventorize_data ACCOUNTNAME
```

### Finding the host

A relation and a reference field name the CI — `ldom-s02` — while the import may have created the host under another name, with the domain appended: `ldom-s02.example.com`. The name ServiceNow uses is on the host as a label, so `inventorize_host_label` (default `name`) says which label identifies it. The account's hosts are read once per run and looked up from memory. A CI no host carries falls back to `inventorize_rewrite_parent`, and is otherwise reported as an unknown host.

### One key, several tables

All tables share the single `inventorize_key`; the table name is appended to it, so `snow` becomes `snow_cmdb_ci_cluster` and `snow_cmdb_ci_network_adapter`. Each table therefore owns its own attributes and only ever replaces its own on the next run — reading more tables never overwrites what another one delivered.

Every record becomes a numbered group of inventory attributes under `<inventorize_key>_<table>`, so a server with three network cards keeps all three:

```
snow_cmdb_ci_network_adapter__0_name        eth0
snow_cmdb_ci_network_adapter__0_ip_address  10.0.0.1
snow_cmdb_ci_network_adapter__1_name        eth1
snow_cmdb_ci_network_adapter__1_ip_address  10.0.0.2
```

A record that is related to several servers lands on each of them. Records that find no host are counted in the job log and skipped. Hosts are never created here; a record referencing a server the Syncer does not know is reported and ignored.

If the import writes the hosts under a different name than the child records reference — the import appends a domain, the reference names the short server — `inventorize_rewrite_parent` adapts the referenced name the same way, e.g. `{{HOSTNAME}}.example.com`.

## Query a Table

**Modules → ServiceNow → Query Table** queries a table read only, exactly
the way the import reads it. Pick the account and its settings — tables,
API path, query, field list, display values and hostname field — are filled
in and can be changed for the single query without touching the account.

Several tables, comma separated, are read one after the other and shown
together, each record marked with its table. *Max. results* then applies
per table. This is how several CI classes are checked at once: every class
is a table of its own.

The result shows the request that was sent and, for every record, all the
fields it really has plus the name it would be imported under, or that it
would be skipped because the hostname field is empty. Use it to check a new
account before the first import: a wrong login, a wrong path or the wrong
hostname field are visible right away. Nothing is written, neither in
ServiceNow nor in the Syncer, unless you save the query into the account.

**All fields** next to the field list asks for every field of the records
and keeps the list for the next query.

**Relations** in the header of a record shows the relations of that CI in
a panel on the right, the same table as in the panel of
[Compare with the Syncer](#compare-with-the-syncer). A click on the other
CI of a relation opens its fields and relations in the panel.
The `sys_id` of every record is asked for even when the field list leaves
it out; it is then not shown among the fields.

### Edit query and fields as a list

**Edit as list** under the query shows it one condition per line, and the
values of an `IN` list each on an indented line of their own:

```text
sys_class_nameINcmdb_ci_linux_server
    cmdb_ci_win_server
    cmdb_ci_esx_server
operational_status=1
```

A line starts a condition (`^` in the query), an indented line adds one
more value to the list above it (`,`). `OR` or `NQ` at the start of a line
keep their meaning. **Edit as list** under the fields shows one field per
line. Every change goes straight into the form.

### Save into the account

Once a query shows what you want, **Save into account** writes table, API
path, hostname field, query and fields into the account, so the next
import does the same; with **All fields** the account gets no field list.
A single table replaces the account's table if it has one, and is added if
it reads several. Several tables in the form become the account's list. Saving needs the right to edit accounts.

### Compare with the Syncer

**Compare with Syncer** reads every record of the tables with the query of
the form, all tables together, and compares the names with the hosts an export of the Syncer
would send (no objects, no archived hosts). The arrow next to the button
opens a list of the accounts hosts come from: hosts of the ticked accounts
are left out, e.g. the ones a CSV import created. **Save into account**
keeps that choice in the account field `compare_exclude_accounts`, so it is
preselected next time. The button next to the account reads the settings of
the account again without reloading the page, e.g. after it was changed in
another window. Upper and lower case do not
count. It shows how many records were read, how many have no hostname, how
many names are found in both, how many Syncer hosts are missing in
ServiceNow and how many ServiceNow names have no Syncer host. A click on a
count or its title opens the list of its names in a new window, with a
filter field; a Syncer host links to its debug page. The lists show the
class (`sys_class_name`) of every ServiceNow name, sorted by class, and a
note:

| Note | Meaning |
| ---- | ------- |
| Other domain in ServiceNow | ServiceNow has the Syncer host under another domain, e.g. `srv01.example.org` for `srv01.example.com` |
| Other domain in the Syncer | The Syncer has the ServiceNow name under another domain |
| Outside the query | ServiceNow has the host, but the query of the form leaves it out. The note shows the values of the fields the query tests, e.g. `monitor=false` |

A click on a name in a list opens a panel on the right with every field
of its ServiceNow records, read when it is clicked. The panel lies over
the page below the navigation, the list can still be scrolled, Esc closes
the panel. The filter for fields and
values stays set from one name to the next, so the same field can be
checked host after host. In *Found in both* every attribute of the Syncer
host stands next to the ServiceNow fields that match it, whatever they are
called:

| Mark | Meaning |
| ---- | ------- |
| same | The value is the same, upper and lower case aside |
| similar | One value holds the other, e.g. `DL380 Gen10` and `ProLiant DL380 Gen10` |
| differs | The field has the name of the attribute, the value is another |

Values shorter than three characters and values like `true`, `false` or
`none` are only matched by name. Shown are the matched attributes and the
ServiceNow fields of the class, the hostname field, the query and the field
list of the form; **All fields** adds the others. On the page of the Syncer hosts missing in ServiceNow,
**Look up outside the query** looks the hosts without a note up in
ServiceNow once more without the query, by the start of the hostname
field, 40 hosts per request, and fills in the note *Outside the query*.
The button is there when the form has a query.

Below the fields the panel lists the relations of the record, read from
`cmdb_rel_ci` with its `sys_id` as parent or child. Every relation is shown
with its type, whether the other CI is the parent or the child, and the
name, class and `sys_id` of the other CI. All relation types are listed;
a type that is not in `inventorize_relation_types` of the account is marked
*not inventorized*. A click on the other CI opens its fields and relations
in the panel. If the user of the account may not read `cmdb_rel_ci`, the
panel shows the error instead of the relations and the fields stay.

The list **ServiceNow names by class**, open below the counts, shows every class with its name and
its id (e.g. *Linux Server* and `cmdb_ci_linux_server`), how many names it
has and how many of them have a Syncer host, the classes with the most names
first. A click on a class opens its names in a new window: only the records
of that class are read, with the query of the form on top, and the names
are listed with a filter field, the ones with a Syncer host first and
linked to their debug page. For the class id the comparison asks
with `sysparm_display_value=all`; the hostnames are still taken the way the
account reads them. A class marked *partly in the Syncer* has both: its
records are imported in part, so a filter of the query or a hostname rule
may drop records that should come in.

To compare several CI classes at once, enter their tables comma separated,
e.g. `cmdb_ci_linux_server, cmdb_ci_win_server`, or query their base table
and filter the classes, e.g. table `cmdb_ci` with
`sys_class_nameINcmdb_ci_linux_server,cmdb_ci_win_server`. Without a
`rewrite_hostname` only the hostname field, the class and the `sys_id` are
read, so even a large table is compared quickly. With a rewrite the fields
of the form are read, plus the class and the `sys_id`. **Max. results** does not apply here.

The page needs the `servicenow` role (or a global admin).
