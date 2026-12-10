# Data Cleanup
<span class="since">Since 4.5</span>

Old imports leave labels without a value, attributes that no source delivers
anymore, or hostnames in upper case. The Cleanup tab removes them from all
hosts at once.

Go to: _Objects → Data Quality_, tab **Cleanup**. Users need the right
`Data Quality` to see the tab and the right `Hosts` to apply a cleanup.

Data Cleanup changes the hosts in the Syncer only. To clean up a Checkmk
site, see [Checkmk Cleanups](../checkmk/cleanups.md).

Every cleanup first lists the affected hosts with **Show affected hosts**.
Nothing changes until you press **Apply** and confirm. Templates are never
changed. An import that still delivers a removed attribute brings it back with
its next run, so fix the source or the import as well.

## Lowercase hostnames

Renames every host with upper case letters in its name, archived hosts
included. A host is skipped when its lowercase name already exists; merge
these by hand. Inventory and open approvals move to the new name.

## Remove empty labels

Removes labels without a value: an empty text, no value at all, or an empty
list.

## Remove labels the template provides

Only with CMDB mode. Removes a host label when an assigned CMDB template has
the same label with the same value. The attributes of the host stay the same.
A template value with Jinja never counts as the same.

## Remove an attribute

Pick **Labels** or **Inventory**, then **is exactly** or **starts with**, and
enter the name. Upper and lower case do not matter. `starts with` and
`cmdb_old_` removes every attribute whose name begins with it.

## Delete all hosts of an account

Pick the account. Every host and object the account imported goes to the
Archive, where it can be restored. Use it when a source is replaced and
delivers the same hosts under other names, for example as FQDN instead of
short names. Hosts with **No Autodelete** and templates stay; the summary
names how many. A user limited to accounts only reaches the hosts within
them.

## Command line

The same cleanups run from the command line, as a dry run without `--apply`:

```bash
./cmdbsyncer sys lowercase_hostnames --apply
./cmdbsyncer sys delete_empty_labels --apply
./cmdbsyncer sys delete_template_labels --apply
./cmdbsyncer sys delete_inventory PREFIX
```
