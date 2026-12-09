# Cleanups
<span class="since">Since 4.5</span>

Cleanups put a Checkmk account back into a clean state, so the next Checkmk
export can set things up the way its rules ask for. Every cleanup first lists
what it would change, nothing is changed before you confirm.

Go to: _Modules → Checkmk → Cleanups_.

These cleanups change Checkmk. To clean the host data in the Syncer itself
(hostnames, labels, attributes), see [Data Cleanup](../basics/data_cleanup.md).

The cleanups change Checkmk and need the Checkmk permission. Users limited to
accounts only see their own accounts.

## Folder Permissions

Lists every folder of the chosen account, the main folder included, that has
its own contact groups, with the groups it has. The folders are ticked;
untick the ones that keep their permissions.

**Remove permissions of selected folders** removes the contact groups of the
ticked folders. They then inherit the permissions of their parent folder
again. The next Checkmk export sets the contact groups its rules give in the
folder options (see
[Contact Groups and WATO Permissions](export_rules.md#contact-groups-and-wato-permissions)).

The removal runs in the background, the page returns right away. The result,
with every changed, skipped and failed folder, appears in the _Log_ under the
source `Checkmk Cleanup`.

Activate the changes in Checkmk after the cleanup and after the export. Between
the two, the folders have no permissions of their own.

The export itself removes contact groups it set before when no rule sets them
any more (see
[Options no rule sets any more](export_rules.md#options-no-rule-sets-any-more)).
Use this cleanup for permissions set by hand or by an older version.
