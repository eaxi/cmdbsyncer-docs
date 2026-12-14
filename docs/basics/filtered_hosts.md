# Filtered Hosts
<span class="since">Since 4.5.1</span>

Lists the hosts a module leaves out of its export because one of its Filter
rules has the outcome **Ignore Host(s)**. Use it to check what a Filter rule
catches before you wonder why a host is missing in the target system.

Go to: _Objects → Data Quality_, tab **Filtered Hosts**. Pick a module and
press **Show filtered hosts**.

The modules are those with Filter rules: Checkmk, Jira Cloud and every
Ansible project, each with its own rules. The rewrites of the module run
first, as in the export. The list shows hosts and objects, not templates and
not archived hosts, up to 1000. Hosts outside your account or template
restriction are not listed.

A click on a hostname opens a panel on the right with the attributes the
filter saw: labels, inventory, custom attributes and the rewrites of the
module. The field above the list filters them by name or value. Account
passwords in rule outcomes show as a placeholder. Esc closes the panel.

**Export CSV** downloads the shown hosts with one column per attribute the filter
saw, ready for Excel.

To delete hosts the module filters, tick them (or **Tick all shown**) and press
**Delete**. They go to the Archive and can be restored there. Hosts need the
`Hosts` right, objects the `Objects` right.

Showing the hosts changes nothing and asks no target system. The account settings of
an export, like the object filter of a Checkmk account, are not part of it.
