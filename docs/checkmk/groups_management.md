# Groups Management

The Groups Management feature creates Contact-, Host-, and Service-Groups in Checkmk based on attributes from your hosts.

Go to: _Modules → Checkmk → Manage Host-/Contact-/Service-Groups_

!!! note "Including CMDB objects in the group calculation"
    <span class="since">Since 4.2</span>
    By default the group export only looks at hosts. If you also want CMDB objects /
    shadow hosts to contribute their group values, set an **object filter** on the account
    (or child account) for *Checkmk: Export Groups*. Without a filter the export stays
    host-only as before.

## Object Cache

The Syncer maintains a local cache of all groups it has created (_Rules → Checkmk → Object Cache_). This allows it to safely remove groups from Checkmk when they are no longer needed — without deleting groups that were created manually by a user.

If you delete a cache entry, the Syncer will only re-take ownership of that group when it is provided again by the source data.

!!! note
    Checkmk does not allow two groups of different types to share the same name. You cannot have a Contact Group and a Host Group with identical names. Use the Rewrite feature to add a prefix if needed.

## Rule Parameters

| Option          | Description                                                                                                                         |
| :-------------- | :---------------------------------------------------------------------------------------------------------------------------------- |
| Group Name      | Type of group to create: Contact Group, Host Group, or Service Group                                                                |
| Foreach         | One or more sources, each with a Foreach Type and the names it reads                                                                |
| Foreach Type    | Iterate by attribute name, by attribute values, by objects, or by the rows of a Lookup Table                                        |
| Foreach (names) | Attribute name, value or Lookup Table to iterate. Use `*` at the end as a wildcard (e.g. `dhcp*`). Several names separated by comma |
| Rewrite         | Jinja template for the group ID. `{{name}}` refers to the found value                                                               |
| Rewrite Title   | Jinja template for the group display title                                                                                          |

The Rewrite fields support all custom [Syncer Jinja Functions](../advanced/jinja_functions.md).

## Example

Your hosts have an attribute `application` that indicates their role. You want to create a Checkmk Contact Group for each unique application value, prefixed with `cg_`.

1. Set **Group Name** to _Contact Groups_
2. In **Foreach**, set **Foreach Type** to _Foreach Attribute_
3. Set the name to `application`
4. Set **Rewrite** to `cg_{{name|lower}}`
5. Set **Rewrite Title** to `{{name}}`

After committing changes, run:

```bash
./cmdbsyncer checkmk export_groups ACCOUNTNAME
```

## Wildcard Values

If your attribute values follow a naming pattern — for example `contact_1`, `contact_2`, `contact_3` — you can use `contact_*` as the Foreach value to match all values starting with that string. The wildcard only works at the end of the string.

## Several Sources in one Rule

<span class="since">Since 4.5</span>
**Foreach** is a list: one rule reads as many sources as needed, each with its own **Foreach Type**, for example the attributes `application` and `department` and a Lookup Table. Every source takes several names, separated by comma, and the wildcard works for every name. For _Foreach Object from Account_ the names are accounts. All sources go through the same Rewrite fields, each found value is `{{name}}`.

A group name that several sources or rules produce is created only once. The first source wins, in the order of the list. Put the source whose title should count first.

Rules created before 4.5 show their single Foreach as the first entry of the list.

## Groups from a Lookup Table

<span class="since">Since 4.5</span>
With **Foreach Type** _Foreach Row of a Lookup Table_ the groups come from a [Lookup Table](../basics/lookup_tables.md) instead of the hosts: one group per row. The name of the entry is the table, or several tables separated by comma.

The first column of the row is `{{name}}`. Every column is available in the Rewrite fields by its name, and `{{row}}` holds the whole row. Rows with an empty first column are skipped.

A table `contact_groups` with the columns `team` and `alias`:

```text
team;alias
ops;Operations
net;Network
```

with **Rewrite** `cg_{{name}}` and **Rewrite Title** `{{alias}}` creates the contact groups `cg_ops` (Operations) and `cg_net` (Network).
