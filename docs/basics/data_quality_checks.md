# Data Quality Checks
<span class="since">Since 4.5</span>

An import can succeed and still deliver too few hosts, or hosts without the
labels your Checkmk rules depend on. Data Quality Checks count the hosts in the
Syncer and stop the export before such data reaches Checkmk.

Go to: _Objects → Data Quality Checks_. Users need the right `Data Quality`.

## Create a check

| Field                  | Description                                                                                           |
| ---------------------- | ----------------------------------------------------------------------------------------------------- |
| Name                   | Shown in the log, the API and the Checkmk service.                                                    |
| Enabled                | Only enabled checks run.                                                                              |
| Search                 | Selects the hosts, same syntax as the [host search](host_search.md). Empty selects all hosts.         |
| Count                  | Hosts, Objects, or both. Templates are never counted.                                                 |
| Include archived hosts | Off by default, archived hosts are left out.                                                          |
| Value                  | **Number of hosts**, or **Sum of the entries of an attribute**.                                       |
| Attribute              | For the sum: the label or inventory attribute whose entries are added up.                             |
| Minimum                | The check fails below this value.                                                                     |
| Maximum                | The check fails above this value.                                                                     |
| Max change in percent  | The check fails when the value differs by more than this from the last run in which the check passed. |

Every limit is optional. For the sum, a list counts each of its entries, a text
holding a JSON list (`["Group A","Group B"]`) as well. Any other value counts 1.

The change limit compares with the last value that passed, not with the last
value. When a source breaks and the check fails, the next run still compares
with the good value from before, so the gate stays closed until the data is
back or you change the check.

The play icon in the list (**Check now**) computes a check and shows the result
without storing it. Use it to find the right limits.

### Examples

| Purpose                                 | Search                      | Value                                        |
| --------------------------------------- | --------------------------- | -------------------------------------------- |
| All hosts, no objects, nothing archived | empty                       | Number of hosts                              |
| Hosts from Hungary                      | `l.country:HU`              | Number of hosts                              |
| Hosts of one import account             | `source_account:servicenow` | Number of hosts                              |
| Hosts with a ServiceNow group label     | `i.snow_mon_dcg__groups:*`  | Number of hosts                              |
| All group entries on these hosts        | `i.snow_mon_dcg__groups:*`  | Sum of the entries of `snow_mon_dcg__groups` |

## The gate

The gate runs every enabled check, stores the values and writes one log entry
with the source `Data Quality Gate`. A check fails when its value is outside a
limit. A check that can't be computed, for example because of a broken search,
fails as well: a broken check must not let an export through.

### In a cron group

Add the task **Syncer: Data Quality Gate** to the cron group between the
import and the export. When a check fails, the task fails and the group stops,
so the export does not run. See [Cronjobs](cron.md).

### From the command line

```bash
./cmdbsyncer data_quality gate
./cmdbsyncer data_quality gate --check "Hosts from Hungary"
```

The command prints one line per check and exits with code 1 when a check
failed, and with code 2 when a check given with `--check` does not exist. A
script that runs the jobs itself, for example with `docker exec` from the
crontab of the host, stops before the export like this:

```bash
docker exec CONTAINER /srv/cmdbsyncer data_quality gate \
  && docker exec CONTAINER /srv/cmdbsyncer checkmk export_hosts ACCOUNT
```

## Monitor the checks in Checkmk

`/api/v1/syncer/data_quality` returns every enabled check with the value, the
limits, the state (`ok`, `failed` or `error`) and the time of the last gate
run. With `?refresh=1` the values are computed now; nothing is stored then and
the gate is not affected. Users limited to accounts or templates get a 403,
since the checks count all hosts.

The [CMDB Syncer Monitoring](monitoring.md) special agent turns every check
into a Checkmk service with the value as a metric.
