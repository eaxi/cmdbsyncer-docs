# Attribute Values
<span class="since">Since 4.5</span>

Which values does an attribute have across all hosts, and how often? Typos and
spelling variants like `Linux` and `linux` break rules that expect one value.
The Attribute Values page lists every value of an attribute with the number of
hosts that carry it, so such variants show up at once.

Go to: _Objects → Data Quality → Attribute Values_. Without CMDB mode the menu
item _Objects → Data Quality_ opens this page directly; with CMDB mode it opens
the Data Quality dashboard, which links to it.

The page only reads. It counts the live hosts: no objects, nothing archived.
Users need the right `Data Quality`.

## Show the values

1. Pick **Labels** or **Inventory**.
2. Choose whether the name **starts with** or **is exactly** what you enter.
   Upper and lower case do not matter.
3. Enter the name, e.g. `os_type`, or `cmdb_` for all attributes beginning with
   it, and press **Show**.

For every matching attribute the page shows on how many hosts it is set, on how
many it is missing and how many different values it has. Below follows each
value with its number of hosts, the most frequent one first. A click on the
number opens the host list filtered on this value. That filter ignores upper and
lower case, so the list can show more hosts than the count when variants exist.

Values that differ only in upper and lower case, in white space or in their
type (the number `5` and the text `"5"`, an empty text and no value) are marked
**variant**. Those are usually the same thing spelled twice: fix them in the
source or align them with a rewrite rule.

Up to 500 values per attribute are listed, the page says how many more there
are. **CSV** downloads all values of the matching attributes as `attribute`,
`value`, `hosts`.

## All attributes

Leave the name empty and press **Show** to list every attribute with the number
of hosts carrying it and the number of its values. An attribute with as many
values as hosts holds something unique per host, like an IP address; an
attribute with a handful of values is something to group by. A click on a name
shows its values.
