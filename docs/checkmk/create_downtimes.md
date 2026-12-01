# Downtimes

Using Syncer rules and host attributes, you can create flexible scheduled downtimes in Checkmk — managed in your CMDB and applied automatically.

Go to: _Modules → Checkmk → Manage Downtimes_

## Configuration

The form only shows the fields of the chosen **Kind** and **Repeat**.
Start and end time sit in one row, with the resulting window below
(for example `Start 22:00, end 02:00 the next day`). New outcomes start
with Day `Today` and Repeat `Only once`.

| Field                    | Description                                                                                                                                                   |
| :----------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Kind                     | Scheduled: on a day and at a time. Instant: starts when the downtime export runs, set once per host <span class="since">Since 4.5</span>                      |
| Days, Hours              | Instant only: length of the downtime                                                                                                                          |
| Repeat                   | Only once, Every day, Every workday (Mon to Fri), Every week, or Monthly on the 1st to 5th of the weekday                                                     |
| Day                      | Today or a weekday. Only once needs Today. Every week and Monthly use the weekday                                                                             |
| Move by days             | Monthly only: moves the weekday, see below                                                                                                                    |
| Start hour, Start minute | Start of the downtime, 24h format                                                                                                                             |
| End hour, End minute     | End of the downtime. An end hour before the start hour ends the next day                                                                                      |
| Comment                  | Comment of the downtime in Checkmk                                                                                                                            |
| Flexible, minutes        | Optional. Empty: the downtime runs from start to end. A number: it starts only when the host goes down between start and end and then lasts that many minutes |

### Move by days

Only used with Repeat Monthly. It moves the weekday by the chosen days and
then takes the same occurrence of the new weekday: Repeat `Monthly, 2nd of
the weekday`, Day `Tuesday`, `2 days later` gives the 2nd Thursday of the
month.

### Templates

The button **Show templates: values from host attributes** opens three more
fields. They take Jinja with the host attributes, for example
`{{ patch_day }}`. The button is open when one of them has a value or a
list says `From template`.

| Field                 | Used when               | Result                                     |
| :-------------------- | :---------------------- | :----------------------------------------- |
| Day template          | Day is From template    | today, mon, tue, wed, thu, fri, sat or sun |
| Repeat template       | Repeat is From template | once, day, workday, week, or 1. to 5.      |
| Move by days template | it has a value          | a number of days, replaces Move by days    |

Hour, minute, length and comment fields take Jinja as well.

## One-Time Downtime for Today

To set a downtime for the current day whenever a condition is met for a host:

- Set **Day** to `Today`
- Set **Repeat** to `Only once`

This is useful for triggering downtimes based on a CMDB flag or maintenance window attribute.

## Downtime for New Hosts

<span class="since">Since 4.5</span>
When the host export creates a host in Checkmk, it writes the time into the
inventory attribute `checkmk__created`. The time stays when the host is
deleted in Checkmk and created again. Hosts that already were in Checkmk
have no such attribute.

A downtime rule for hosts created within the last day:

- Condition: Match for Attribute, attribute `checkmk__created`, value
  condition **Newer Than** `1d` (see [Conditions](../basics/conditions.md))
- Set **Kind** to `Instant` and **Days** and **Hours**, for example
  Hours `4`: the downtime starts when the downtime export runs and lasts
  four hours

Checkmk only takes a downtime for a host that is in the monitoring. So in
the cron group the downtime export has to run after the host export and
after Activate Changes.

## Only Once

<span class="since">Since 4.5</span>
An instant downtime and a downtime with **Repeat** `Only once` are set once per
host while the rule matches the host. Later runs do not set them again,
also not after they have ended in Checkmk. When the rule stops matching
the host and matches again later, the downtime is set again. A rule from
a pasted list has no such memory: an instant downtime is not set while
one with the same comment is running.

## Timezones

Downtimes in Checkmk are timezone-aware. The times you enter in the UI use the timezone of the server or Docker container where the Syncer is installed. To override this for the exported downtimes, set the timezone in `local_config.py`:

```python
import datetime

config = {
    'TIMEZONE': datetime.timezone.utc,
}
```

## From a pasted list

A downtime rule can take a pasted list as its input instead of the hosts:
set **Rule source** to **From a pasted list**. Every row sets the downtimes
of the outcomes on the Checkmk host named in its `hostname` (or `name`)
column, with the columns as variables for the template fields. See [Rules from a Pasted List](../basics/list_source.md) for the
list itself.

## Command Line

```bash
./cmdbsyncer checkmk export_downtimes ACCOUNTNAME
```

The run ends with a status line <span class="since">Since 4.2</span> showing how many
downtimes were created, how many already existed in Checkmk and how many failed — so a run
where everything already exists no longer finishes silently. The same counts are recorded in
the run's log entry.

!!! tip "Performance on large inventories"
    <span class="since">Since 4.2</span>
    The export reads all existing Checkmk downtimes in a single query instead of one request
    per host, so large inventories that previously appeared to hang now finish quickly. If a
    Checkmk/livestatus timeout occurs while reading downtimes, the real error is surfaced
    (and re-raised with `--debug`) instead of a generic failure.
