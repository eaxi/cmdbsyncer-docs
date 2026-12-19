# ServiceNow Setup

This page lists everything a ServiceNow administrator has to prepare before
the Syncer can import and export CIs. It was worked out and tested on a
ServiceNow Personal Developer Instance (releases *Brazil* and *Australia*;
the CI classes, fields, choices and the OAuth setup are the same in both). Menu paths are the
standard navigator paths of the Next Experience UI (**All** menu); every step
also has its REST equivalent, which is handy for scripted or repeated setups.

`https://<instance>.service-now.com` stands for the base URL of your instance.

## Checklist

| # | Step | Needed for |
| :-- | :--- | :--------- |
| 1 | [Integration user](#1-create-the-integration-user) with *Web service access only* | always (required for basic auth under the [Basic Auth Restriction](#basic-auth-restriction)) |
| 2 | [Roles](#2-assign-roles) `sn_cmdb_editor` + `inventory_user` (import only: `cmdb_read`) | always |
| 3 | [Role `snc_platform_rest_api_access`](#3-optional-rest-api-access-role) | instances with an active *Table API* REST ACL |
| 4 | [System property for client credentials](#41-enable-the-client-credentials-grant) | OAuth only |
| 5 | [OAuth application](#42-create-the-oauth-application) with *OAuth Application User* | OAuth only |
| 6 | [Choice `NetBox`](#5-optional-discovery-source-netbox) for `discovery_source` | optional |
| 7 | [Check the CI classes](#6-check-the-ci-classes-and-fields) the rules write to | export |
| 8 | [Verify with curl](#7-verify-the-setup) | always |

## 1. Create the Integration User

**All → User Administration → Users → New**

| Field | Value |
| :---- | :---- |
| User ID | e.g. `svc_cmdbsyncer` |
| First name / Last name | e.g. `cmdbsyncer` / `Integration` |
| Web service access only | ✓ — the user cannot log in to the UI. Required for basic auth on instances with an enforced [Basic Auth Restriction](#basic-auth-restriction) |
| Internal Integration User | ✓ (where available) |
| Identity type | `Machine` (where available) |
| Active | ✓ |

Save, then set a long random password with the **Set Password** UI action.
For OAuth the password is not used by the Syncer, but the user is still
needed: the OAuth token acts as this user.

REST equivalent (the password is only stored correctly together with
`sysparm_input_display_value=true`):

```bash
curl -u admin:'<admin-password>' -H 'Content-Type: application/json' \
  -X POST 'https://<instance>.service-now.com/api/now/table/sys_user?sysparm_input_display_value=true' \
  -d '{"user_name":"svc_cmdbsyncer","first_name":"cmdbsyncer","last_name":"Integration",
       "web_service_access_only":"true","internal_integration_user":"true",
       "identity_type":"machine","active":"true","password_needs_reset":"false",
       "user_password":"<random password>"}'
```

## 2. Assign Roles

Open the user, related list **Roles → Edit…**, add the roles and save.
Inherited roles are added automatically.

| Use | Roles | Why |
| :-- | :---- | :-- |
| Export (and import) — **recommended** | `sn_cmdb_editor` + `inventory_user` | `sn_cmdb_editor` creates, reads and updates CIs in all CMDB classes and reads `cmdb_rel_ci`. `inventory_user` adds read access to `core_company` (manufacturers) |
| Export, minimal | `sn_cmdb_editor` | Enough to create and update CIs. Reference names like `manufacturer: Cisco` are still resolved by ServiceNow, but the user cannot read `core_company` itself |
| Import only | `cmdb_read` (or `sn_cmdb_user`) | Read access to the CI tables and `cmdb_rel_ci`, no write access |

What fails without them (tested with the integration user and basic auth):

| Role set | Read CI tables | Read `core_company` | Create / update CI |
| :------- | :------------- | :------------------ | :----------------- |
| none | 403 `User Not Authorized – User is unauthorized to access table: cmdb_ci_ip_switch` | 403 | 403 `Operation Failed – ACL Exception Insert Failed due to security constraints` |
| `cmdb_read` or `sn_cmdb_user` | 200 | 403 | 403 (ACL Exception Insert Failed) |
| `sn_cmdb_editor` | 200 | **403** | 201 / 200 |
| `sn_cmdb_editor` + `inventory_user` | 200 | 200 | 201 / 200 |
| `itil` or `asset` | 200 | 200 | 201 / 200 |

`itil` and `asset` work as well, but grant far more than a CMDB integration
needs (`itil` alone brings write access to incidents, changes and problems).
`cmn_location`, `cmdb_model` and `sys_choice` can be read without any role.
Some of these roles may be subscription roles — check licensing.

!!! warning "Every CI write role can also delete"
    There is no out-of-the-box role that allows creating and updating CIs but
    not deleting them: `sn_cmdb_editor`, `itil` and `asset` all can delete
    CIs. The Syncer never sends a DELETE, but treat the credentials of the
    integration user accordingly. If your security policy requires it, create
    a custom role with write ACLs and without delete ACLs.

REST equivalent:

```bash
# sys_id of the user and of each role
GET  /api/now/table/sys_user?sysparm_query=user_name=svc_cmdbsyncer&sysparm_fields=sys_id
GET  /api/now/table/sys_user_role?sysparm_query=name=sn_cmdb_editor&sysparm_fields=sys_id
# one record per role
POST /api/now/table/sys_user_has_role   {"user":"<user sys_id>","role":"<role sys_id>"}
```

## 3. Optional: REST API Access Role

ServiceNow ships a `REST_Endpoint` ACL named **Table API** that requires the
role `snc_platform_rest_api_access`. It is **inactive** by default, so the
role is not needed on a standard instance. Hardened instances often activate
it; then every Table API call of a user without the role fails with 403.

The role grants no data access by itself. Assigning it to the integration
user does no harm and avoids surprises when the ACL is activated later:
**recommended**.

To check the ACL: **All → System Security → Access Control (ACL)**, filter
type `REST_Endpoint`, name `Table API`. Changing ACLs needs the elevated
`security_admin` role. Also check **All → System Web Services → API Access
Policies → REST API Access Policies**: an active policy for the Table API may
restrict the allowed authentication methods.

## 4. Optional: OAuth 2.0 Client Credentials

With `auth_type = oauth_client_credentials` the Syncer gets a bearer token
from `/oauth_token.do` with the client credentials grant and uses it for all
Table API calls. No user password is stored in the Syncer, only the client id
and the client secret.

### 4.1 Enable the Client Credentials Grant

The client credentials grant is switched off by a system property that
**does not exist by default** — you have to create it:

Type `sys_properties.list` in the navigator → **New**:

| Field | Value |
| :---- | :---- |
| Name | `glide.oauth.inbound.client.credential.grant_type.enabled` |
| Type | `true \| false` |
| Value | `true` |

```bash
curl -u admin:'<admin-password>' -H 'Content-Type: application/json' \
  -X POST 'https://<instance>.service-now.com/api/now/table/sys_properties' \
  -d '{"name":"glide.oauth.inbound.client.credential.grant_type.enabled","value":"true","type":"boolean"}'
```

Without it (or with `false`), the token endpoint answers
`401 {"error":"server_error","error_description":"access_denied"}` — exactly
the same answer as for a wrong client secret.

### 4.2 Create the OAuth Application

**All → System OAuth → Application Registry → New**. On current releases
choose **New Inbound Integration Experience → OAuth – Client credentials
grant**; the classic choice **Create an OAuth API endpoint for external
clients** creates the same kind of record (`oauth_entity`, type *client*).

| Field | Value |
| :---- | :---- |
| Name | e.g. `cmdbsyncer` |
| Client ID | generated — goes into the account field `oauth_client_id` |
| Client Secret | generated or entered — goes into the **password** field of the account |
| Default Grant type | `Client Credentials` (the default would be `Password`) |
| **OAuth Application User** | the integration user, e.g. `svc_cmdbsyncer` |
| Access Token Lifespan | `1800` seconds (default) |
| Scope Restriction | `Broadly scoped` (default), see [4.3](#43-scope-restriction) |
| Active | ✓ |

The token acts as the **OAuth Application User**, with exactly that user's
roles: records the Syncer creates show `sys_created_by = svc_cmdbsyncer`.
Setting the application user (and the default grant type) is required.

REST equivalent (`client_secret` is a password field and needs
`sysparm_input_display_value=true`):

```bash
curl -u admin:'<admin-password>' -H 'Content-Type: application/json' \
  -X POST 'https://<instance>.service-now.com/api/now/table/oauth_entity?sysparm_input_display_value=true' \
  -d '{"name":"cmdbsyncer","type":"client","active":"true",
       "client_id":"<random 32 hex>","client_secret":"<random secret>",
       "inbound_grant_type":"client_credential","default_grant_type":"client_credentials",
       "user":"<sys_id of svc_cmdbsyncer>","access_token_lifespan":"1800","public_client":"false"}'
```

**Token lifetime.** The token is valid for the access token lifespan
(1800 s, `expires_in: 1799`); no refresh token is issued with this grant. The
Syncer fetches one token per run and fetches a new one once if ServiceNow
answers 401 during the run, so runs longer than the lifespan keep working.

### 4.3 Scope Restriction

| Scope Restriction | Auth scope mapped | Table API |
| :---------------- | :---------------- | :-------- |
| Broadly scoped (default) | – | 200 |
| Securely scoped or Useraccount scoped | none | 403 `User Not Authorized – Access to unscoped api is not allowed` |
| Securely scoped or Useraccount scoped | `useraccount` | 200 |

To use *Securely scoped*, add the auth scope **`useraccount`** in the related
list **Auth Scopes** of the application. The token then gets
`scope=useraccount` automatically; the Syncer does not send a `scope`
parameter.

## 5. Optional: Discovery Source NetBox

`discovery_source` is a choice field: values that are not in its choice list
are dropped silently (HTTP 200/201, empty or old value). Out of the box,
`Other Automated` or `ServiceNow` work. To mark CIs as coming from Netbox, add
a choice:

Open any CI form → right-click the **Discovery source** label → **Show
Choice List → New** (or **All → System Definition → Choice Lists**):

| Field | Value |
| :---- | :---- |
| Table | `cmdb_ci` |
| Element | `discovery_source` |
| Label / Value | `NetBox` / `NetBox` |
| Language | `en` |

```bash
POST /api/now/table/sys_choice
{"name":"cmdb_ci","element":"discovery_source","value":"NetBox","label":"NetBox","language":"en","inactive":"false"}
```

## 6. Check the CI Classes and Fields

Every CI class is a table. Make sure the classes your rules use exist and
have the fields you want to write:

```bash
GET /api/now/table/sys_db_object?sysparm_query=nameINcmdb_ci_ip_switch,cmdb_ci_ip_router,cmdb_ci_ip_firewall,cmdb_ci_netgear&sysparm_fields=name,label,super_class.name
```

The network classes `cmdb_ci_ip_switch`, `cmdb_ci_ip_router` and
`cmdb_ci_ip_firewall` all extend `cmdb_ci_netgear` → `cmdb_ci_hardware` →
`cmdb_ci`. Fields worth knowing on these classes:

| Field | Type | Notes |
| :---- | :--- | :---- |
| `name`, `serial_number`, `asset_tag`, `model_number` | string | Neither `name` nor `serial_number` is unique: the Table API accepts duplicates |
| `correlation_id` | string (512) | Key of the export. By default the export looks a CI up by `correlation_id` only (opt-in: `serial_number` first), see [Export](export.md#how-the-export-finds-an-existing-ci) |
| `manufacturer` | reference → `core_company` | Resolved by name |
| `model_id` | reference → `cmdb_model` | Resolved by display name, e.g. `Cisco Catalyst 6500` |
| `location` | reference → `cmn_location` | Resolved by name |
| `ip_address` | IP | Plain address without prefix length |
| `install_status`, `operational_status` | integer choice | Values see [status mapping](netbox_to_servicenow.md#status-mapping) |
| `device_type` | choice on `cmdb_ci_netgear` | `switch`, `router`, `firewall`, `layer_3_switch`, … |
| `firmware_version` | string (40) | on `cmdb_ci_netgear`. The netgear classes have **no `os` / `os_version`** — these exist on `cmdb_ci_computer` only |
| `discovery_source` | choice | see [above](#5-optional-discovery-source-netbox) |
| `assignment_group` | reference → `sys_user_group` | labelled **Change group** in the form |
| `company` | reference → `core_company` | write ACL `cmdb.company` allows **admin only** by default: silently dropped for the integration user |

The field list of a class: **All → System Definition → Tables**, or
`GET /api/now/table/sys_dictionary?sysparm_query=name=cmdb_ci_netgear&sysparm_fields=element,column_label,internal_type,reference`.
Fields are inherited, so also look at the parent classes. The choice values of
a field: `GET /api/now/table/sys_choice?sysparm_query=name=cmdb_ci^element=operational_status^language=en&sysparm_fields=value,label`.

## 7. Verify the Setup

Run these as the integration user before you create the account in the
Syncer. Do not leave passwords in your shell history — e.g. read them with
`read -s`.

```bash
SN=https://<instance>.service-now.com

# Basic auth: read a CI table (expect 200)
curl -s -o /dev/null -w '%{http_code}\n' -u "svc_cmdbsyncer:$SN_PASSWORD" \
  "$SN/api/now/table/cmdb_ci_ip_switch?sysparm_limit=1"

# OAuth: get a token (expect 200 with access_token and expires_in)
curl -s -X POST "$SN/oauth_token.do" \
  -d grant_type=client_credentials \
  --data-urlencode "client_id=$SN_CLIENT_ID" \
  --data-urlencode "client_secret=$SN_CLIENT_SECRET"

# OAuth: who is the token? (expect user_name = svc_cmdbsyncer)
curl -s -H "Authorization: Bearer $TOKEN" "$SN/api/now/ui/user/current_user"

# Write test: create and delete a CI (expect 201, then 204)
curl -s -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -X POST "$SN/api/now/table/cmdb_ci_ip_switch?sysparm_fields=sys_id" \
  -d '{"name":"cmdbsyncer-setup-test-delete-me"}'
curl -s -o /dev/null -w '%{http_code}\n' -H "Authorization: Bearer $TOKEN" \
  -X DELETE "$SN/api/now/table/cmdb_ci_ip_switch/<sys_id>"
```

In the Syncer, **Modules → ServiceNow → Query Table** with the new account is
the quickest end-to-end check: a wrong login, path or role shows up right
away. For the export, a [dry run](export.md#dry-run) reads ServiceNow with
the account and writes nothing.

## Basic Auth Restriction

Newer releases can restrict HTTP basic auth for inbound REST calls
(**All → System Security → Basic Auth Restriction**, available in
*Australia* and *Brazil*; *Brazil* also marks basic auth as prepared for
future deprecation). Once enforcement is on, basic auth only works for
users that

- have *Web service access only* set, or
- have the role `snc_basic_auth_api_access`, or
- are external (`snc_external`) users.

Everybody else gets `401 User is not authenticated` on every API call, even
with the right password. Tested on an *Australia* instance with enforcement
on: the same user with the same password got 401 without *Web service access
only* and 200 with it.

Check the state on your instance in **All → System Properties → All
Properties**, filter `glide.authenticate.basic_auth.restriction`:

| Property | Meaning |
| :------- | :------ |
| `…restriction.active` | `true`: the feature is on (tracking) |
| `…restriction.enforce` | `true`: basic auth is blocked for users outside the list above |
| `…restriction.enforcement_date` | when enforcement started or will start |

REST equivalent:
`GET /api/now/table/sys_properties?sysparm_query=nameSTARTSWITHglide.authenticate.basic_auth.restriction&sysparm_fields=name,value`

What this means for the Syncer:

- An integration user created as in [step 1](#1-create-the-integration-user)
  is not affected.
- OAuth client credentials (`auth_type = oauth_client_credentials`) is not
  affected at all and is the long-term choice.
- Do not grant `snc_basic_auth_api_access` to a user that can log in to the
  UI just to make the Syncer work; set *Web service access only* or switch to
  OAuth instead. Administrators that run the REST examples on this page with
  basic auth need the role, or use the UI.

## Upgraded Instances: CMDB Roles

Since *Australia*, `sn_cmdb_editor` and `sn_cmdb_admin` have create, update
and delete access to CMDB tables that used to require `itil` or `admin`.
Instances upgraded **directly from Xanadu or Yokohama** to Australia only get
this after the on-demand scheduled job **Remove CMDB Roles from ITIL roles
and Add CUD access to sn_cmdb_admin/sn_cmdb_editor roles** has run
(**All → System Definition → Scheduled Jobs**).

To check whether you are affected:

- **All → System Diagnostics → Upgrade History** shows the release the
  instance came from.
- The write test in [step 7](#7-verify-the-setup) with a user that has only
  `sn_cmdb_editor` (+ `inventory_user`): 201 means the roles are fine; 403
  `ACL Exception Insert Failed` means the job has not run yet. Running it
  needs `admin` and changes role assignments instance-wide, so agree on it
  with the ServiceNow platform owner.

## Rate Limits

No out-of-the-box rate limit rule targets the Table API or the client
credentials token endpoint (**All → System Web Services → REST → Rate Limit
Rules**). If your instance has its own rules, the Syncer repeats a request
answered with 429 after its `Retry-After`, see
[Export](export.md#retries-and-rate-limits).

## Security Notes

- Use a dedicated integration user with *Web service access only*, and give
  it the CMDB roles above, not `admin` or `itil`.
- All CI write roles can delete CIs (see the warning above).
- Prefer OAuth client credentials: the secret can be rotated in the
  Application Registry without touching the user, and the token lives
  30 minutes.
- The Syncer stores the password or client secret encrypted in the account.
  The client id and the instance URL are not secret and appear in error
  messages and logs.
