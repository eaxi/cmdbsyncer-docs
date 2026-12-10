# Assets

Requires the [Enterprise Edition](index.md) with the license feature
`assets`.

## What it does

Assets hold what was bought: software, licenses, contracts and hardware.
Each asset is assigned to the hosts it is used on. Assets live apart from
the hosts: rules, exports, the host list, Data Quality and the cleanups
never see them.

Go to: _Objects → Assets_. The page needs the role **Assets**.

## Fields

| Field                     | Meaning                                                                                  |
| :------------------------ | :--------------------------------------------------------------------------------------- |
| Name                      | Unique name of the asset                                                                 |
| Type                      | License, Software, Contract or Hardware                                                  |
| Vendor, Product, Version  | What it is                                                                               |
| Seats                     | Number of licenses; empty means no limit                                                 |
| Order number, Cost        | Purchase data                                                                            |
| Purchase date, Expires    | The list marks an asset expiring within 30 days and an expired one                       |
| Owner, Notes              | Who is responsible                                                                       |
| License key               | Key of a [Secret Store](../basics/secret_store.md) entry, the key itself is never stored |
| Custom fields             | Any further key and value                                                                |
| Hosts                     | The hosts the asset is assigned to; type part of a name to find a host                   |
| Software in the inventory | Package names the compare looks for, comma separated, `*` as wildcard                    |
| Inventory sources         | The sources the compare reads; empty means all                                           |

The column **Hosts / Seats** of the list shows how many hosts are assigned
against the seats, red when there are more hosts than seats. The details
of a host list the assets it is assigned to.

## Compare with the inventory

The scales icon next to the name of an asset opens the compare. It reads
the software every inventory source found on the hosts and matches the
package names against **Software in the inventory**, e.g. `nessus*` or
`Microsoft Visio*`. Upper and lower case do not matter. The hosts fall
into four lists:

- **Found, not assigned**: the software is installed, the host is not
  assigned. Tick the hosts and **Assign ticked hosts** adds them.
- **Assigned, not found**: the host is assigned, its inventory has no
  matching software.
- **Assigned and found**: assignment and inventory agree.
- **Assigned, no inventory**: no source has inventory data of the host.

A warning shows when the software is found on more hosts than the asset
has seats. A user limited to accounts or templates only sees and assigns
hosts within them.

### Sources

The first source is the **Checkmk HW/SW Inventory**: the table
`software.packages` that [Inventorize](../checkmk/inventorize.md) stores
per host. Run the Checkmk inventorize with HW/SW inventory first.

Further sources plug in through
`application.helpers.asset_sources.register_asset_source(key, title, fetch)`:
`fetch()` returns the packages per host as
`{hostname: [{'name': ..., 'version': ...}]}`.
