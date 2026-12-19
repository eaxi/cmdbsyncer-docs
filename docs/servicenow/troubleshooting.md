# Troubleshooting

Messages of the ServiceNow module, what causes them and how to fix them. In
an export, an error of a single host is printed as
` Error in process: <message>` and stored in the log entry of the run
(**Log → Entries**, detail `export_error <host>`); the run goes on with the
next host. A refused login stops the run.

`./cmdbsyncer service_now export_hosts ACCOUNT` exits with **1** when the
export failed or was aborted (e.g. login refused) or any host had an error,
and with **0** otherwise. The cron job *ServiceNow: Export hosts* records
errors in the log entry as before.

To see the full traceback of the first error, run the command with
`--debug`: the run then stops at the first failing host.

## Login and Permissions

### `401 … invalid login for ServiceNow`

```text
ServiceNow export failed: 401 from https://<instance>.service-now.com/api/now/table/cmdb_ci_ip_switch?…:
invalid login for ServiceNow — check the credentials of the account (basic) and the roles of the user.
Answer: {"error":{"message":"User Not Authenticated","detail":"Required to provide Auth information"}…
```

- Wrong user name or password, a locked or inactive user, or *Password needs
  reset* set on the user.
- Basic auth with a user without *Web service access only* on an instance
  that enforces the
  [Basic Auth Restriction](servicenow_setup.md#basic-auth-restriction): the
  password is right, but ServiceNow answers `User is not authenticated` for
  every API call. Set *Web service access only* on the integration user or
  switch the account to OAuth.
- A gateway in front of the instance that answers 401 while throttling: then
  the message also lists rate limit headers.

The export stops at the first 401 (`(ABORTED, login refused)` in the
summary); nothing after it is tried.

### `no OAuth token for client …`

```text
ServiceNow export failed: 401 from https://<instance>.service-now.com/oauth_token.do: no OAuth token for client <client id>
— check client id and secret, the OAuth Application User of the client and the system property
glide.oauth.inbound.client.credential.grant_type.enabled.
Answer: {"error_description":"access_denied","error":"server_error"}
```

ServiceNow answers `access_denied` for **every** reason, so check in this
order:

1. The system property
   `glide.oauth.inbound.client.credential.grant_type.enabled` exists and is
   `true` — it **does not exist on a new instance**
   ([Setup 4.1](servicenow_setup.md#41-enable-the-client-credentials-grant)).
2. Client id in `oauth_client_id`, client secret in the **password** field of
   the account.
3. The OAuth application is active, has *Default Grant type* = *Client
   Credentials* and an **OAuth Application User**.
4. `oauth_token_path` is right (default `/oauth_token.do`; behind a gateway it
   may differ).

The token is fetched even in a dry run, so a dry run tests the OAuth setup.

### `auth_type oauth_client_credentials needs oauth_client_id and the client secret …`

The account has `auth_type = oauth_client_credentials`, but `oauth_client_id`
or the password field is empty. `Unknown auth_type '…'` means a typo: only
`basic` and `oauth_client_credentials` exist.

### `403 … User Not Authorized – User is unauthorized to access table: …`

The user has no read role for the table. Assign `sn_cmdb_editor` (export) or
`cmdb_read` (import), see [Roles](servicenow_setup.md#2-assign-roles).

### `403 … Operation Failed – ACL Exception Insert Failed due to security constraints`

The user can read but not create CIs — typically only `cmdb_read` or
`sn_cmdb_user`. Assign `sn_cmdb_editor`. If the user already has `sn_cmdb_editor`
and the instance was upgraded from Xanadu or Yokohama, see
[Upgraded Instances](servicenow_setup.md#upgraded-instances-cmdb-roles). The same message with *Update*
means the update ACL of the class refuses the write.

### `403 … User Not Authorized – Access to unscoped api is not allowed`

OAuth only: the OAuth application is *Securely scoped* or *Useraccount
scoped* without an auth scope. Add the auth scope `useraccount` to the
application, or set it to *Broadly scoped*
([Setup 4.3](servicenow_setup.md#43-scope-restriction)).

### 403 on every call, although the roles are right

The `REST_Endpoint` ACL *Table API* is active on the instance and requires
`snc_platform_rest_api_access`; or a REST API Access Policy restricts the
authentication method. See
[Setup 3](servicenow_setup.md#3-optional-rest-api-access-role).

## Address and Network

### `… the answer is no JSON, so nothing answers the Table API under this path`

The request reached something that is not the Table API: a wrong address,
the API path doubled (address already ends in `/api/now`), a login page of a
proxy, or a gateway with its own context path. A plain instance uses address
`https://<instance>.service-now.com` and `api_path` `/api/now`.

### `Could not reach ServiceNow: …`

DNS, proxy, firewall or TLS. For a private CA, fill `ca_cert_chain` /
`ca_root_cert` instead of switching `verify_cert` off.

### `429 … ServiceNow is rate limiting this account`

A REST rate limit rule matched. The Syncer has already waited and retried
three times (using `Retry-After`, at most 30 s per wait). Wait for the reset,
lower `sysparm_limit`, or raise the limit of the rule (**System Web
Services → REST → Rate Limit Rules**). Out of the box, no rule limits the
Table API. See [Retries](export.md#retries-and-rate-limits).

## Export

### `No CI class: set export_default_class or a snow_class rule`

No `snow_class` rule matched the host and the account has no
`export_default_class`.

### `More than one cmdb_ci_ip_switch has serial_number=…, nothing written`

An identifier field matched two CIs; the Syncer does not pick one. Merge or
delete the duplicates in ServiceNow, or use an identifier that is unique
(`correlation_id` first). Duplicates typically come from earlier imports or
from POSTs by other tools — the Table API does not deduplicate.

### `CI <sys_id> is of class cmdb_ci_netgear, the rules ask for cmdb_ci_ip_switch`

The host was exported before with another class (the `sys_id` is stored on
the host), and now a `snow_class` rule asks for a different one. The Table
API cannot change the class of a CI. Either fix the rule, or reclassify the
CI in ServiceNow (**Configuration → CI Class Manager** or the
`sys_class_name` field as admin), then run the export again.

### `CI <sys_id> with serial_number=… is of class …, the rules ask for …`

No CI of the class the rules ask for has this serial number (or other
identifier value), but a CI of another class has — e.g. Discovery created the
device as `cmdb_ci_netgear` and the rules ask for `cmdb_ci_ip_switch`. The
export does not create a duplicate in the wrong class. Reclassify the CI in
ServiceNow as above, or change the `snow_class` rule to the class the CI has.

### `CI <sys_id> was already written for <host> in this run, nothing written…`

Two hosts found the same CI in one run; the second one is not written.
Typical causes:

- An old host left over after a rename: the old host still has the stored
  `sys_id`, the new one finds the CI by its serial. Set
  `delete_host_if_not_found_on_import` on the import account (e.g. Netbox),
  or archive the old host.
- Two devices with the same serial number in Netbox: fix the serial numbers
  in Netbox.

### A CI was created twice

- The CI existed already but did not have the `correlation_id` the Syncer
  looks for, and the serial number did not find it either: the device has no
  serial, the rules do not send `serial_number`, or `export_identifier_fields`
  was set to `correlation_id` only.
- The host was renamed, see below.
- Two Syncer accounts export the same host: the default correlation id
  contains the account name.
- A CI that came from ServiceNow was taken over by another import (no master
  account) and exported as a Netbox host, see
  [Loop Prevention](bidirectional.md#loop-prevention).

### A renamed device gets a second CI

A renamed device is a new host in the Syncer without a stored `sys_id`, and
the default correlation id `<prefix><account>:<hostname>` no longer matches.
With `serial_number` among the identifier fields, the export finds the CI by
its serial number instead, renames it and, for a CI this account created,
changes its `correlation_id` too. A second CI is created when that does not
work:

- `export_identifier_fields` (or a `snow_identifier_fields` rule) does not
  contain `serial_number` — the default is `correlation_id` only, set
  `serial_number,correlation_id`,
- the device has no serial number in Netbox,
- the rules do not send `serial_number` (check with `debug_host`).

Retire or delete the second CI in ServiceNow by hand. For devices without a
serial, a stable `snow_correlation_id` avoids it, set **before** the first
export (see [Renames](export.md#renames)).
### Broken reference fields

The CI shows an empty *Manufacturer* or *Location*, but the API returned
201/200. ServiceNow stored the name you sent as raw text because no record
with that name exists (or the name is ambiguous). Find such CIs:

```text
GET /api/now/table/cmdb_ci_ip_switch?sysparm_display_value=all
    &sysparm_fields=name,manufacturer,location
```

A broken reference has a `value` but an empty `display_value`. Only send names
that exist — map them in the rule as in
[Netbox → ServiceNow](netbox_to_servicenow.md#reference-fields-manufacturer-and-location)
— or create the missing records first.

### A field is not written, no error

ServiceNow ignores a value without an error when:

- a choice field (`install_status`, `operational_status`, `discovery_source`,
  …) gets a value that is not in its choice list, or a label with the wrong
  case (`installed` instead of `Installed`). On create the default is used, on
  update the old value stays. Send the integer values.
- the user may not write the field — `company` needs admin by default.
- the field does not exist on the class (e.g. `os_version` on
  `cmdb_ci_ip_switch`; use `firmware_version`). On update the Syncer skips
  fields the record does not have.

`debug_host` shows what the rules produce; compare it with the CI in
ServiceNow.

### Every run updates the same fields

The value the rule produces differs from both the stored value and the
display value of the field: for example the label `Installed` for a choice
field is compared fine, but a reference name that doesn't resolve, or a value
ServiceNow normalises (trailing spaces, date formats), is written on every
run. Check the field in `--dry-run` output and send exactly what ServiceNow
stores.

### A host is not exported

- `ignore_host` matched or no rule produced outcomes: check with
  `./cmdbsyncer service_now debug_host <host>`.
- The host comes from a ServiceNow account: these are never exported
  (`--debug` shows `Skip <host>: imported from ServiceNow`).
- The setting *ServiceNow: Export hosts* in the object filter of the account
  excludes it.

### Secrets in the log of a dry run

A dry run logs the body of every request it would send. In some versions this
included the OAuth token request, with the client secret in clear text. Check
the log of a dry run with OAuth once and, if the secret shows, use dry runs
with basic auth or update.

## Import

### The import leaves CIs out

`left out N created by this Syncer` counts CIs whose `correlation_id` starts
with `export_correlation_prefix`. To import them anyway, set
`import_exclude_own_records` to `False`.

### `Managed by different master` / `Host … not saved: owned by master …`

Another account with *Is Master* owns the host. That is intended in a
[round trip](bidirectional.md); otherwise check which account should own
it.

### Netbox devices set to *decommissioning* after a Netbox export

The cleanup of the Netbox export sets the devices and VMs of its own account
that it did not export in this run to *decommissioning*. It recognises them by
the Netbox custom field `cmdbsyncer_id`, which must hold the id of the Netbox
account:

- **Older cmdbsyncer versions** without the cleanup fix filter only in Netbox.
  If the custom field `cmdbsyncer_id` does not exist, Netbox ignores the
  filter and the cleanup decommissions **all** devices the run did not
  export. Create the custom field before the first Netbox export.
- **Versions with the fix** also check `cmdbsyncer_id` against the account id
  themselves; a missing custom field no longer decommissions anything. A
  device set to *decommissioning* then really carries the account's
  `cmdbsyncer_id` and was not exported: an `ignore_host` rule matched it, or
  its host is gone from the Syncer.

See the [prerequisites](bidirectional.md#prerequisites).
