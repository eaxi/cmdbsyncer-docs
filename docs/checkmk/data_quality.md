# Data Quality Check
<span class="since">Since 4.3</span>

Someone hands you a list of hostnames — an export from an asset system, a
spreadsheet from a colleague, the servers named in a ticket — and the question
is always the same: are these actually monitored? Does their agent work? Who is
allowed to see them? And what do we do with the ones that are missing?

The Data Quality Check answers that in one page. You give it the list, it asks a
Checkmk account, and it shows you a row per host. From the result you can create
the missing hosts in the Syncer's own CMDB and give the existing ones a CMDB
template.

Go to: _Modules → Checkmk → Data Quality → Compare Host List_. The account-wide
checks below have their own entries in the same menu.

!!! note
    Running a check never changes anything in Checkmk. The two actions below the
    report write to the Syncer's CMDB only.

## Permissions

The Data Quality pages have their own permission, `Checkmk: Data Quality Check (this area only)`.
Give it to a user and they get these pages and nothing else from the Checkmk
section — useful for a service desk that should look up hosts without being able
to touch rules or exports. Users with the full `Checkmk` right have it anyway.

Account and template restrictions apply here too: an account-restricted user only
sees their own accounts in the dropdowns, and a template-restricted user only
sees, picks and edits hosts carrying one of their templates.

## Check a list of hostnames

Pick a Checkmk account, then provide the hostnames in one of two ways:

- **Paste them** into the text box — one per line, or separated by commas,
  semicolons or spaces.
- **Upload a CSV**. A header cell named `hostname`, `host_name`, `host` or
  `name` picks the column; without such a header the first column is used.

If both are filled the pasted text wins. Duplicates are dropped, order is kept.

**Run check** fetches the account's monitored hosts and their `Check_MK` service
in two API calls and joins your list against them:

| Column | What it shows |
| :----- | :------------ |
| Host | The name as you provided it. |
| Status | `Present`, `Different name` or `Not found` — see below. |
| Name in Checkmk | For `Different name`, the name(s) the host actually has there. |
| Host state | `UP`, `DOWN` or `UNREACHABLE` from the monitoring. |
| Agent | State of the host's `Check_MK` service. `No agent` means the host is monitored but has no such service. Hover for the plugin output. |
| CMDB template | Whether the name is known in the Syncer's CMDB and which templates it carries there. |
| Contact groups | The groups allowed to see the host. |

The three status values:

| Status | Meaning |
| :----- | :------ |
| `Present` | The name exists in Checkmk exactly as given. |
| `Different name` | No exact match, but a host with the same short name — the part before the first dot — is monitored. This catches "created with a different domain" and "given without a domain but monitored with one". |
| `Not found` | Neither an exact nor a short-name match. |

**Copy result** puts the table on the clipboard, **Download CSV** saves it.

## Account-wide checks

These need no host list, they scan everything the chosen account monitors.
Each is an entry of its own under _Modules → Checkmk → Data Quality_: pick the
account and click **Scan**.

- **Uppercase Hostnames** lists every monitored host whose name contains
  uppercase letters, together with the lowercase spelling it should have.
  Checkmk tells `SRV1` and `srv1` apart, so mixed-case names are a recurring
  source of duplicates.
- **Hosts without FQDN** lists every monitored host whose name carries no
  dot.
- **Hosts not in the Syncer** lists every monitored host the Syncer has
  no host for. Tick the hosts to take over,
  optionally pick CMDB templates, and **Take over** creates them in the Syncer
  under their Checkmk name (source `cmdb`). From then on the Checkmk export
  manages them like every other host, so their folder, attributes and labels
  come from your rules. A host the Syncer knows under another domain (same
  part before the first dot) is shown with its Syncer name and can't be
  ticked, taking it over would create it twice. A host in the Archive of
  the Syncer is marked **in Archive**: tick it and **Restore** brings it back
  with its data instead of creating it again (needs the Hosts permission).
  The **Show** field narrows the list to the hosts not in the Syncer, those
  in the Archive or those under another domain. A template with the same
  name as a Checkmk host does not count as that host, an object does: an
  export can send objects too.
  The option **Only hosts the Syncer exported from this account** limits the
  list to hosts whose `cmdb_syncer` label holds the ID of this account. The
  Syncer exported them, yet has no host for them any more, for example after
  they were deleted in the Syncer while Checkmk kept them.
  Every host shows its labels from Checkmk, including the built-in ones such
  as `cmk/site`. The filter field narrows the list to hosts with matching
  labels: each word has to be part of one `key:value` pair, so `os:linux
  env:prod` finds the Linux hosts in production. **Group by** sorts the list
  by the value of one label, hosts without that label come last. Toggle all
  only ticks the hosts the filter shows.
- **Filtered Hosts in Checkmk** (since 4.5.2) lists the hosts of the Syncer
  the Checkmk Filter rules leave out of the export (Ignore Matching Hosts)
  that Checkmk still has. The name is compared without case. Every host
  shows its Checkmk folder, its labels in Checkmk and its CMDB templates.
  Two actions work on the ticked hosts:
    - **Write attribute** stores a value in the inventory of each host, by
      default the Checkmk folder (`{{ folder }}`, `{{ hostname }}` also
      works). With the name `folder` the attribute is `cmk_dq__folder`. An
      import does not replace the inventory, and rules can use it, for
      example to move the host to the folder it has in Checkmk today. An
      empty value removes the attribute.
    - **Assign the picked template** gives each host the template chosen in
      its row. The row comes with a suggestion: the template most hosts
      with a similar name carry. Digits in the name count as equal, so
      `web-ber07` is compared with `web-ber01` and `web-ber02`; without a
      match the comparison shortens the name part by part, down to the
      first two parts. The suggestion says on how many hosts it is based;
      the host itself never counts.
- **Hosts not in Checkmk** (since 4.5.2) lists the hosts and objects of
  the Syncer the Checkmk account has no host for, the name compared
  without case, with their labels and CMDB templates. Hosts the Checkmk
  Filter rules leave out are only listed with the option **Also hosts the
  Checkmk Filter rules leave out**, marked `filtered`. The list shows at
  most 1000 hosts. The same two actions as above work on the ticked hosts:
  **Write attribute** (by default `cmk_dq__tag` with the value `review`) to
  mark them for rules or for a later look, and **Assign the picked
  template** with a suggestion from hosts with a similar name.

## Create the missing hosts in the CMDB

When the report contains `Not found` rows, a card below it offers to create
them. Nothing is preselected: tick the hosts to create, the button shows how
many are ticked.

The hosts are created as regular Syncer-managed hosts with the source `cmdb` —
not as CMDB objects — so they show up in the normal host list and the ordinary
Checkmk export rolls them out. Hosts that already exist in the Syncer are never
overwritten; they are reported as skipped. Created hosts are marked as protected
from automatic deletion.

| Option | Description |
| :----- | :---------- |
| CMDB templates | Any number of them, picked from a filterable list. The new hosts carry all of the ones you tick and inherit their labels and attributes at export time. None means no template. |
| Domain name | Appended to every selected host that has no domain part. Hosts already given as an FQDN stay unchanged. |
| Create the names in lowercase | Lowercases the names before they are created, the appended domain included. <span class="since">Since 4.3.1</span> |

The lowercase toggle is what closes the loop with the uppercase scan above: a
name Checkmk reports as mixed-case can be carried into the Syncer in the
spelling it should have had, instead of importing the problem along with the
host.

!!! note
    A template-restricted user has to pick one of their own templates here.
    Without one the new hosts would be invisible to the person who just created
    them.

## Give an existing host a CMDB template

The last card lists the hosts from the report that are already in the CMDB.
Only the hosts you tick get the template, the button shows how many are ticked;
**Toggle all** ticks all of them. The chosen template is **added** to
what a host already has — nothing is replaced or removed, and a host that
already carries it stays untouched.

Templates and what they do are described under
[Use as CMDB](../cmdb/index.md).

## Configuration Checks

The [Configuration Checks](config_checks.md) next to this page look at the
setup of a Checkmk site instead of a host list, e.g. for HTTP checks that check
the same URL twice.
