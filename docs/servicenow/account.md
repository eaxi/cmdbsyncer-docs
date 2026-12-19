# ServiceNow Account

Create an [Account](../basics/accounts.md) of type **ServiceNow**. After the
first save, the account shows the plugin's custom fields with their defaults;
the line under each field in the form explains it as well.

## Basic Fields

| Field | Value |
| :---- | :---- |
| Address | Base URL of the instance, e.g. `https://<instance>.service-now.com` — without `/api/now` |
| Username | `basic`: the integration user, e.g. `svc_cmdbsyncer`. `oauth_client_credentials`: **empty** |
| Password | `basic`: the user's password. `oauth_client_credentials`: the **client secret** of the OAuth application. Stored encrypted |
| Role | Export account: **Export target**. Import account: **Main source** (see [Import](import.md#master-account-and-ownership)) |
| Is Master | On for an import account whose CIs must not be taken over by another import, see [Bidirectional Sync](bidirectional.md#loop-prevention) |

## Authentication

| Field | Default | Description |
| :---- | :------ | :---------- |
| `auth_type` | `basic` | `basic`: username and password (HTTP Basic); the user needs *Web service access only* on instances with an enforced [Basic Auth Restriction](servicenow_setup.md#basic-auth-restriction). `oauth_client_credentials`: OAuth 2.0 client credentials grant. Any other value stops the run with `Unknown auth_type` |
| `oauth_client_id` | *(empty)* | Client ID of the OAuth application (**System OAuth → Application Registry**), only for `oauth_client_credentials` |
| `oauth_token_path` | `/oauth_token.do` | Path of the token endpoint behind the address. Change it only if a gateway publishes the token endpoint elsewhere |

=== "Basic auth"

    ```text
    Address           https://<instance>.service-now.com
    Username          svc_cmdbsyncer
    Password          <password of svc_cmdbsyncer>
    auth_type         basic
    oauth_client_id   (empty)
    ```

=== "OAuth client credentials"

    ```text
    Address           https://<instance>.service-now.com
    Username          (empty)
    Password          <client secret of the OAuth application>
    auth_type         oauth_client_credentials
    oauth_client_id   <client id of the OAuth application>
    oauth_token_path  /oauth_token.do
    ```

With OAuth the Syncer requests a token once per run from
`<address><oauth_token_path>` (`grant_type=client_credentials`, client id and
secret in the form body) and sends it as `Authorization: Bearer …`. If
ServiceNow answers 401 during the run, it fetches a new token once and
repeats the request; a second 401 stops the run. The token request is also
made in a dry run, as it changes nothing in ServiceNow. The ServiceNow side
of both methods is described in [ServiceNow Setup](servicenow_setup.md).

## Connection

| Field | Default | Description |
| :---- | :------ | :---------- |
| `api_path` | `/api/now` | Path between the address and `/table/<name>`. `/api/now` for a plain instance. Behind an API gateway, its own context path — or empty if the gateway publishes the tables directly under the address, see [Behind an API Gateway](import.md#behind-an-api-gateway) |
| `verify_cert` | `True` | Certificate check, see [SSL Certificate Verification](../basics/accounts.md#ssl-certificate-verification) |
| `ca_cert_chain`, `ca_root_cert` | *(empty)* | Paths of your own CA files, same page |
| `custom_headers` | *(empty)* | Extra headers for every request, as `Name: value` pairs separated by a pipe, see [Custom Request Headers](../basics/accounts.md#custom-request-headers) |
| `http_proxy` | *(empty)* | Proxy for every request, e.g. `http://proxy.example.com:3128`, see [HTTP Proxy](../basics/accounts.md#http-proxy) |
| `request_timeout` | *(global)* | Timeout per request in seconds, see [Request Timeout](../basics/accounts.md#request-timeout) |

## Import

| Field | Default | Description |
| :---- | :------ | :---------- |
| `tables` | `cmdb_ci_server` | Comma-separated tables imported as hosts. Every CI class is a table of its own, so several classes are several tables, e.g. `cmdb_ci_linux_server, cmdb_ci_win_server`. Each one is read on its own, the hosts of all of them are imported together |
| `hostname_field` | `name` | Record field used as the hostname. A record with nothing in it is skipped |
| `rewrite_hostname` | *(empty)* | Jinja template for the hostname, with `HOSTNAME` and every field of the record, e.g. `{{ HOSTNAME }}{% if fqdn %}.{{ fqdn }}{% endif %}` |
| `sysparm_query` | *(empty)* | [Encoded query](https://docs.servicenow.com/bundle/latest-platform-user-interface/page/use/using-lists/concept/c_EncodedQueryStrings.html) limiting the records, e.g. `operational_status=1` |
| `sysparm_fields` | *(empty)* | Comma-separated field list. Empty reads every field |
| `sysparm_display_value` | `true` | `true`: readable values (a reference shows its name), `false`: raw values and sys_ids, `all`: both |
| `sysparm_limit` | `1000` | Records per request while paging. Empty sends no limit and reads a table in one request |
| `import_exclude_own_records` | `True` | Leave out the CIs the exports of this Syncer created (`correlation_id` starting with `<export_correlation_prefix><account>:` of one of its ServiceNow accounts), see [Import](import.md#cis-the-syncer-exported-itself) |
| `compare_exclude_accounts` | *(empty)* | Accounts whose hosts **Compare with Syncer** leaves out, set from Query Table |

### Child tables (inventorize)

| Field | Default | Description |
| :---- | :------ | :---------- |
| `inventorize_key` | *(empty)* | Prefix of the inventory attributes, e.g. `snow`; the table name is appended |
| `inventorize_tables` | *(empty)* | Tables attached to existing hosts, as `table:matcher` pairs, e.g. `cmdb_ci_network_adapter:cmdb_ci, cmdb_ci_cluster:rel` |
| `inventorize_query` | *(empty)* | Encoded query for the inventorized tables. Empty narrows the read to records referencing one of this account's hosts |
| `inventorize_fields` | *(empty)* | Fields read from the inventorized tables; the matcher field has to be among them |
| `inventorize_relation_types` | *(empty)* | Relation types the `rel` matcher follows, e.g. `Contains::Contained by`. Empty reads all |
| `inventorize_host_label` | `name` | Host label holding the ServiceNow name of a host |
| `inventorize_rewrite_parent` | *(empty)* | Jinja template adapting a referenced name no host carries |

Details: [Network Adapters and Databases of a Server](import.md#network-adapters-and-databases-of-a-server).

## Export

| Field | Default | Description |
| :---- | :------ | :---------- |
| `export_default_class` | `cmdb_ci_server` | CI class (table) of a host no `snow_class` rule sets one for, e.g. `cmdb_ci_netgear`. Empty, and no rule sets a class: the host fails with `No CI class` |
| `export_identifier_fields` | `correlation_id` | Fields an existing CI is looked up by when the host has no stored `sys_id`, comma separated, tried in order. Fields without a value for the host are skipped. The default only ever finds CIs this account created. With `serial_number,correlation_id` a device is found by its serial number first, so a renamed device keeps its CI — but a CI of another source (Discovery, SCCM) with the same serial is written too. The `correlation_id` of a CI found this way is only set when it is empty or was created by this account. See [Matching](export.md#how-the-export-finds-an-existing-ci) |
| `export_correlation_prefix` | `cmdbsyncer:` | Start of the `correlation_id` of a created CI: `<prefix><account>:<hostname>`. Use the same prefix on **all** ServiceNow accounts of this Syncer; the import's own-record check matches on `<prefix><account>:` of every ServiceNow account. The name of an exporting account must not contain `:`, the export refuses to run otherwise |

The export also honours the account's **Object Filter** for the job
*ServiceNow: Export hosts* (see
[Extra Plugin Options](../basics/accounts.md#extra-plugin-options)).

## One Account or Two?

One account can import and export. For a [bidirectional setup](bidirectional.md)
two accounts are clearer and safer:

| Account | Role | Is Master | Purpose |
| :------ | :--- | :-------- | :------ |
| e.g. `snow-export` | Export target | off | `service_now export_hosts` — Netbox devices to ServiceNow |
| e.g. `snow-import` | Main source | **on** | `service_now import_hosts` — CIs that exist only in ServiceNow, `import_exclude_own_records = True` |

Both use the same integration user (or OAuth application) and the same
`export_correlation_prefix`.
