# Netbox Account Settings

The Following Extra Configuration is possible for Netbox Accounts

| Field              | Description                                                                                                                                            |
| :----------------- | :----------------------------------------------------------------------------------------------------------------------------------------------------- |
| `rewrite_hostname` | Imported Hostnames are rewritten with Jinja                                                                                                            |
| `verify_cert`      | `True` for Certificate validation, else `False'                                                                                                        |
| `import_filter`    | Comma separated key:value pairs which will be passed as filters for vm, device or interface import. Note: Custom Field Names need to start with cf_    |
| `import_as_hosts`  | `true` makes the interface import create one host per interface (so they can be exported again) instead of storing them on the parent host's inventory |

## Import Filter

`import_filter` limits which devices, VMs or interfaces are imported. The pairs
are sent as query parameters to the Netbox API, so Netbox filters on the server
and only the matching objects are transferred.

- Every key the Netbox API offers as filter for the object type can be used,
  including lookups like `name__isw` (starts with) or `name__ic` (contains).
- Custom fields start with `cf_`, e.g. `cf_monitoring:true`.
- Different keys must all match (AND).
- The same key given more than once matches any of its values (OR).
- A value may contain a colon, only the first colon separates key and value.

Examples:

```text
tag:cmdbsyncer
site:dc1,status:active
role:router,role:firewall
name__isw:srv
cf_monitoring:true
```

Netbox ignores filter keys it does not know. A misspelled key therefore
imports all objects of that type. Check a new filter with the API first, e.g.
`/api/dcim/devices/?tag=cmdbsyncer`.
