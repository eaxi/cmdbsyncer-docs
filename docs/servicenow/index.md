# ServiceNow

The ServiceNow plugin connects the Syncer with the ServiceNow CMDB through the
[Table API](https://docs.servicenow.com/bundle/latest-application-development/page/integrate/inbound-rest/concept/c_TableAPI.html)
(`/api/now/table/<class>`). It works in both directions:

| Direction | What happens | Command |
| :-------- | :----------- | :------ |
| ServiceNow → Syncer | Configuration Items of one or more CI classes become hosts; child tables (network adapters, clusters, …) are attached to them as inventory | `service_now import_hosts`, `service_now inventorize_data` |
| Syncer → ServiceNow | Hosts become CIs. Export Rules decide the CI class and the fields; existing CIs are found and updated, missing ones created | `service_now export_hosts` |

Combined with the [Netbox plugin](../netbox/index.md) this gives a complete
Netbox ⇄ ServiceNow synchronisation: Netbox stays the source of the network
devices, ServiceNow gets them as CIs, and CIs that exist only in ServiceNow
can be written back to Netbox.

## Pages

| Page | Content |
| :--- | :------ |
| [ServiceNow Setup](servicenow_setup.md) | Everything a ServiceNow admin has to configure: integration user, roles, OAuth client credentials, checks |
| [Account](account.md) | All account fields, basic auth vs. OAuth client credentials |
| [Import](import.md) | Import CIs as hosts, own-record exclusion, master account, child tables, Query Table and Compare |
| [Export](export.md) | Export Rules, outcomes, how CIs are matched, dry run, debugging, cron |
| [Netbox → ServiceNow](netbox_to_servicenow.md) | The complete, tested rule set for network devices from Netbox |
| [Bidirectional Sync](bidirectional.md) | ServiceNow → Syncer → Netbox, loop prevention, schedule |
| [Troubleshooting](troubleshooting.md) | Error messages and silent ServiceNow behaviour, with their causes |

## Data Flow

```mermaid
flowchart LR
    NB[(Netbox)] -- "netbox import_devices" --> S[CMDBsyncer hosts]
    S -- "service_now export_hosts<br/>(Export Rules)" --> SN[(ServiceNow CMDB)]
    SN -- "service_now import_hosts<br/>(own CIs left out)" --> S
    S -- "netbox export_devices<br/>(only hosts from ServiceNow)" --> NB
```

1. **Netbox → Syncer.** The Netbox import creates one host per device, with
   the Netbox fields as labels.
2. **Syncer → ServiceNow.** The export runs the ServiceNow
   [Rewrite Attributes](../basics/rewrite_attributes.md) and
   [Export Rules](export.md#export-rules) for every host. Their outcomes give
   the CI class and the fields. The export looks the CI up — by the `sys_id`
   it stored on the host in an earlier run, else by the identifier fields,
   `serial_number` and then `correlation_id` by default — and then creates it
   (POST) or updates only the fields that differ (PATCH).
3. **ServiceNow → Syncer.** The import reads the CI classes of the account.
   CIs the export created carry a `correlation_id` starting with
   `cmdbsyncer:` and are left out, so they do not come back as duplicates.
4. **Syncer → Netbox.** Netbox device rules export only the hosts that came
   from ServiceNow, and store the CI's `sys_id` in a Netbox custom field.

Every step is a command of its own and can run as a [Cron Job](../basics/cron.md).
The recommended order is in [Bidirectional Sync](bidirectional.md#schedule).

## Who Owns What

- A CI created by the export has `correlation_id = cmdbsyncer:<account>:<hostname>`
  and is updated on every run with the values the rules produce; after a
  rename, its `name` and `correlation_id` follow the new hostname. Fields the
  rules do not set are never touched, so ServiceNow users and other tools can
  maintain them.
- A CI that already existed (Discovery, SCCM, manual) and is found by an
  identifier field — e.g. its serial number, when the account opts in with
  `serial_number,correlation_id` — is updated with the
  fields of the rules, but keeps its own `correlation_id` if it has one.
- A host that was imported **from** ServiceNow is never exported **to**
  ServiceNow.

## Limitations

The plugin deliberately keeps to a small, predictable feature set:

- **Table API only.** CIs are written directly with the Table API, not with
  the Identification and Reconciliation Engine (IRE / `identifyreconcile`).
  ServiceNow does not deduplicate Table API writes; the export finds existing
  CIs itself (see [Matching](export.md#how-the-export-finds-an-existing-ci)).
  IRE identification rules, reconciliation rules and data source precedence
  do not apply.
- **No relationships.** The export creates no `cmdb_rel_ci` records. The
  import can *read* relations to attach child records
  (see [Import](import.md#network-adapters-and-databases-of-a-server)).
- **No retire or delete.** A host that disappears from the Syncer, or is
  ignored by a rule, leaves its CI untouched in ServiceNow. Retire CIs in
  ServiceNow, or map a status to `install_status = 7` (Retired) with a rule
  while the host still exists.
- **Renames need serial matching.** A device renamed in Netbox is a new host
  in the Syncer. With `export_identifier_fields = serial_number,correlation_id`,
  a serial number and rules that send `serial_number`, the export finds its
  CI by the serial and renames it — no second CI. With the default, or
  without a serial, only the `correlation_id`, which contains the hostname,
  is left: the rename creates a new CI and the old one stays (see
  [Troubleshooting](troubleshooting.md#a-renamed-device-gets-a-second-ci)).
- **No reference lookups.** Reference fields (`manufacturer`, `location`,
  `model_id`, …) are sent as text. ServiceNow resolves an existing name to its
  record, but stores an unknown name as a broken reference without an error.
  Map values to names that exist in ServiceNow, see
  [Netbox → ServiceNow](netbox_to_servicenow.md#reference-fields-manufacturer-and-location).
- **Authentication:** basic auth or OAuth 2.0 client credentials.
