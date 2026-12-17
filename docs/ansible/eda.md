# Event Driven Ansible

The Syncer can send events to [Event Driven Ansible](https://www.redhat.com/en/technologies/management/ansible/event-driven-ansible) (EDA). Rules decide which hosts send which event, a cronjob sends them, and a rulebook on the EDA side decides what to run, for example a job template that registers the Checkmk agent.

The module lives under **Modules → Event Driven Ansible**.

## How it works

1. An account of the type **Event Driven Ansible** names the event stream (or `ansible.eda.webhook` source) the events go to.
2. **Event Rules** match hosts with the standard condition engine (hostname, any attribute, any inventory value). Every outcome of a matching rule is one event.
3. The command `eda send_events <account>` (cronjob **"EDA: Send Events"**) walks all hosts, evaluates the enabled rules and posts one JSON event per match.
4. Every event sent is recorded in the **Event History**. A host that still matches sends the same event again only after **Resend after hours** have passed, so a registration that failed on the Ansible side is retried, but the event stream is not flooded on every cron run.

Like the [Playbook Fire Rules](fire_rules.md), sending happens only from the dedicated command, never from an inventory or export run.

## Account

Create an account under **Accounts** with the type **Event Driven Ansible**.

| Field | Value |
| :---- | :---- |
| Address | URL of the event stream, e.g. `https://aap.example.com/eda-event-streams/api/eda/v1/external_event_stream/<uuid>/post/`, or the URL of an `ansible.eda.webhook` source, e.g. `http://eda.example.com:5000/endpoint` |
| Username / Password | With a username, the request uses Basic Auth. Without a username, the password is the token. |
| auth_header | Header the token is sent in, default `Authorization` |
| auth_prefix | Put in front of the token, default `Bearer` (what `ansible.eda.webhook` with `token:` expects). Empty sends the bare token, for an event stream credential that compares the header with the token as is. |
| repeat_threshold | From this many sends on, an event whose host still matches counts as repeating, see [Repeated Events](#repeated-events). Default `3`, `0` switches it off. |
| verify_cert, ca_cert_chain, ca_root_cert | TLS settings as for every account |

## Event Rules

| Field | Meaning |
| :---- | :------ |
| Conditions | Which hosts send the event |
| Event Name | With Extra Vars the name the rulebook matches on as `event.payload.event`. With a Payload only the name in the Event History. Jinja with the host attributes is allowed. |
| Extra Vars (or Payload) | YAML `key: value` pairs, Jinja with the host attributes is allowed. Sent as `event.payload.vars` in the format below. |
| Payload (or Extra Vars) | YAML `key: value` pairs sent as the whole event, nothing added, see [Own Payload](#own-payload). |
| Resend after hours | Send again after this many hours while the host still matches (default 24). `0` sends once and never again. |

An event takes either Extra Vars or a Payload, the form refuses both.

An event looks like this:

```json
{
  "source": "cmdbsyncer",
  "event": "register_agent_tls",
  "hostname": "srv01",
  "rule": "Register TLS",
  "vars": {"os": "linux"},
  "timestamp": "2026-10-13T09:00:00+02:00"
}
```

Extra Vars or a Payload that are no valid YAML mapping are not sent: the event shows up as failure in the Event History with the reason.

`{{ACCOUNT:name:field}}` in Extra Vars or Payload is replaced by that field of the account. The Event History and the dry run show passwords of accounts as `********`, the event itself carries them.

### Own Payload

When the rulebook expects its own format, for example the payload that worked on [Send Test Event](#send-test-event), put it into **Payload**. It is sent as it is, with the Jinja rendered for the host, so the keys end up directly under `event.payload`. Values that depend on the host come from Jinja: an expression without quotes gives `true` or `false`.

```yaml
action: deploy
checkmk_automation_user: "{{ACCOUNT:cmk:username}}"
checkmk_automation_secret: "{{ACCOUNT:cmk:password}}"
checkmk_server_url: "{{ACCOUNT:cmk:address}}"
cmk_register_hostname: "{{ HOSTNAME }}"
cmk_register_tls_site: "{{ cmk__site }}"
cmk_register_tls_server: "{{ cmk_site_address(cmk__site) }}"
cmk_register_tls: {{ 'TLS is not' in cmk_svc__check_mk_agent_output }}
cmk_register_bakery: {{ 'updater is not registered' in cmk_svc__check_mk_agent_output }}
```

`cmk__site` is the site of the host from the Checkmk inventory (`site` in the Checkmk attributes of **Inventorize from Checkmk Settings**), [`cmk_site_address()`](../advanced/jinja_functions.md#cmk_site_addressname) gives its server from Site Management.

One rule whose conditions match a host with either problem then sends one event with both switches set as needed.

The Event History keeps for every event the URL, the payload as sent (passwords as `********`) and the full answer of the event stream with its status line and headers, up to 20000 characters.

## Repeated Events

An event should make its condition go away: after the registration the agent no longer reports that it is not registered, the host no longer matches, nothing is sent anymore. When that does not happen, the event goes out again after every resend interval (or, while the event stream does not accept it, on every cron run) and nothing changes.

That is what **Modules → Event Driven Ansible → Repeated Events** shows. Every event of a rule on a host has a streak per account:

| State | Meaning |
| :---- | :------ |
| Pending | The event was sent, the host still matches, fewer sends than the threshold so far |
| Repeating | The host still matches after `repeat_threshold` sends (account field, default 3): the event goes out without effect |
| Resolved | A run of "EDA: Send Events" no longer gave the host this event: the rule no longer matches (or was disabled, or the host is gone) |

**Sends** counts every send of the streak, successful or not, **Failed sends** the ones the event stream refused. A resolved streak starts over at 0 when the host matches again. Resolved streaks are removed after the retention of the Event History (`EDA_EVENT_LOG_RETENTION_DAYS`, 90 days).

With the default resend interval of 24 hours and the threshold 3, a host shows up as repeating on the third day its event went out without effect. A dry run changes nothing.

The same numbers are available over the REST API for monitoring, for example with the Checkmk check of the Syncer: `GET /api/v1/syncer/eda`, see [Syncer Endpoints](../internal_restapi/syncer.md).

## Send Test Event

**Modules → Event Driven Ansible → Send Test Event** posts one event with your own JSON to the event stream of an account, with its address, authentication and TLS settings. Rules and hosts are not involved. The page shows the URL the event was posted to, the HTTP status and the full answer of the event stream with its headers. The event goes into the Event History under the rule name "Test Event".

Use it to check the account and the rulebook before the first rule exists. The form is prefilled with an event in the format above.

`{{ACCOUNT:name:field}}` in a value of the JSON is replaced by that field of the account before the event is sent, for example `{{ACCOUNT:awx:address}}`. Other Jinja is sent as written, so the rulebook can use its own. The page and the Event History show passwords of accounts as `********`.

**Save payload** keeps the JSON for the selected account, with the references unresolved. Next time the account is selected, the form is filled with it.

## CLI

```bash
./cmdbsyncer eda send_events ACCOUNT            # send the events
./cmdbsyncer eda send_events ACCOUNT --dry-run  # only print them
./cmdbsyncer eda send_events ACCOUNT --force    # send also what went out within Resend after hours
./cmdbsyncer eda send_events ACCOUNT --host srv01 --force  # fire the events of one host now
./cmdbsyncer eda debug_host srv01               # matching rules and the events of one host
```

`--host` evaluates only that host. The other hosts and their [Repeated Events](#repeated-events) streaks stay as they are; without `--force` the Resend after hours still applies.

The same check is in the GUI: on the **Debug** tab of a host, pick the target **Event Driven Ansible**. It lists the matching rules and the events the host would send, with masked secrets. Nothing is sent. <span class="since">Since 4.5.3</span>

## Example: register Checkmk agents that are not registered

1. Inventorize the agent state from Checkmk: under **Checkmk → Inventorize from Checkmk Settings**, add `Check_MK Agent` with the source **Service Plugin Output**, and run `./cmdbsyncer checkmk inventorize_hosts ACCOUNT` (or its cronjob). Every host then carries `cmk_svc__check_mk_agent_output` (see [Manage Checkmk Agents](cmk_agents.md)).
2. Create two Event Rules:

| Rule | Condition | Event Name |
| :--- | :-------- | :---- |
| Register TLS | `cmk_svc__check_mk_agent_output` contains `TLS is not activated on monitored host` | `register_agent_tls` |
| Register Bakery | `cmk_svc__check_mk_agent_output` contains `not registered` | `register_agent_bakery` |

   Checkmk's exact wording varies by version, check it with `./cmdbsyncer eda debug_host HOST`.

3. Put **"EDA: Send Events"** with the EDA account into a [Cronjob Group](../basics/cron.md), after the Checkmk inventory.
4. On the EDA side, a rulebook starts the matching job template, for example with the `cmk_agent_mngmt.yml` playbook and `cmk_register_tls` or `cmk_register_bakery` set:

```yaml
- name: Checkmk agent registration from the Syncer
  hosts: all
  sources:
    - ansible.eda.webhook:
        host: 0.0.0.0
        port: 5000
        token: "{{ syncer_token }}"
  rules:
    - name: Register TLS
      condition: event.payload.event == "register_agent_tls"
      action:
        run_job_template:
          name: Register Checkmk agent
          organization: Default
          job_args:
            limit: "{{ event.payload.hostname }}"
            extra_vars:
              cmk_register_tls: true
    - name: Register Bakery
      condition: event.payload.event == "register_agent_bakery"
      action:
        run_job_template:
          name: Register Checkmk agent
          organization: Default
          job_args:
            limit: "{{ event.payload.hostname }}"
            extra_vars:
              cmk_register_bakery: true
```

With an event stream in the Ansible Automation Platform, the source is the event stream instead of `ansible.eda.webhook`, the rules stay the same.
