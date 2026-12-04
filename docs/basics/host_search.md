# Host and Object Search Syntax

The quick-search box at the top of the Host and Object lists accepts a
small expression language so that you can combine conditions without
opening the full filter sidebar. Every search produces a MongoDB query
under the hood.

## Quick reference

| You type                       | Matches                                                                                                                                                       |
| ------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `prod`                         | Hosts whose `hostname` contains `prod`, or who carry a label / inventory entry **named exactly** `prod`, or whose label / inventory **value** contains `prod` |
| `prod web`                     | Both terms must match (implicit `AND`)                                                                                                                        |
| `prod AND web`                 | Same as above, explicit                                                                                                                                       |
| `prod OR stage`                | Either term matches                                                                                                                                           |
| `NOT archived` / `!archived`   | Hosts where no field contains `archived`                                                                                                                      |
| `(prod OR stage) AND NOT test` | Parentheses group sub-expressions                                                                                                                             |
| `hostname:web`                 | Match only against the `hostname` column                                                                                                                      |
| `env:prod`                     | Look for the value in `labels.env` **or** `inventory.env`                                                                                                     |
| `labels.env:prod`              | Look only in `labels.env`                                                                                                                                     |
| `inventory.cpu:8`              | Look only in `inventory.cpu`                                                                                                                                  |
| `hostname:web*`                | Wildcard — `*` matches anything, `?` matches one character                                                                                                    |
| `h:web*`                       | Short form of `hostname:`                                                                                                                                     |
| `l.env:prod` / `i.cpu:8`       | Short forms of `labels.env:` / `inventory.cpu:`                                                                                                               |
| `h:/^web[0-9]+$/`              | Value between slashes is used as a regular expression                                                                                                         |
| `hostname:"web 01"`            | Quoted value preserves spaces and disables wildcards                                                                                                          |
| `created:today`                | Hosts created today, on your own clock (also `created:yesterday`)                                                                                             |
| `created:2026-09-22`           | Hosts created on that day                                                                                                                                     |
| `created:>=2026-09-01`         | Hosts created on or after that day (`>`, `<=`, `<` work too)                                                                                                  |
| `source_account:servicenow`    | Hosts imported by the account `servicenow` (wildcards work)                                                                                                   |

## Operators

- `AND`, `OR`, `NOT` — keywords, case-insensitive (`and`, `or`, `not` work
  the same)
- `!` — short form of `NOT`
- `( ... )` — grouping, can be nested
- No operator between two terms means implicit `AND`

Operator precedence is the usual one: `NOT` binds tightest, then `AND`,
then `OR`. Use parentheses if you are unsure.

## Field prefixes

A bare term searches in five places: the `hostname` column (as a
substring), every key in the `labels` and `inventory` dictionaries
(matched **exactly** — `basti_test` does *not* find a label called
`basti_test2`), and every value in those two dictionaries (substring).
Matching against keys is what makes expressions like `NOT basti_test`
return all hosts that do **not** carry a label named `basti_test`. Use
`basti_test*` if you want a prefix match against the key. To restrict
the search, prefix the value with `field:`:

- `hostname:` — only the host name column
- `<key>:` — both `labels.<key>` and `inventory.<key>` (whichever
  contains the key wins)
- `labels.<key>:` — only `labels.<key>`
- `inventory.<key>:` — only `inventory.<key>`

Field names may contain letters, digits, `_`, `-` and `.`.

Values stored as numbers or booleans are matched like text: `vlan:5`
finds a label holding the number `5`, `vlan:/^5/` every value starting
with `5`, and `monitoring:true` a label holding the boolean `true`. The
same applies to the Key:Value filters of the list, see below.

### Short forms

The three common prefixes have a short spelling, so a quick search does
not need the full field name:

- `h:` — same as `hostname:` (`host:` works too)
- `l.<key>:` — same as `labels.<key>:`
- `i.<key>:` — same as `inventory.<key>:`

The short form itself is case-insensitive (`H:web` works), the key after
it is not — `l.Env:` looks at the label `Env`, not `env`. Only the exact
short forms are replaced, so a label named `hoster` or `light` is still
searched as usual.

## Wildcards, regex and quotes

- `*` matches any sequence (including the empty one)
- `?` matches exactly one character
- A value enclosed in double quotes is treated literally: `*`, `?`,
  spaces and other regex characters lose their special meaning. Use
  quotes whenever your value contains spaces.

If a value happens to be invalid as a regular expression, the parser
falls back to a literal match instead of raising an error.

### Regular expressions

When globbing is not enough — a numeric range, an alternation, a
back-reference — put the value between slashes. It is then used as the
regular expression you typed, with no `*` / `?` translation:

```text
h:/^web[0-9]{2}$/          only web01 … web99
h:/^(web|db)-prod/         either prefix
NOT h:/^tmp-/              everything not starting with tmp-
/^web[0-9]+$/              without a field: hostname, label and inventory
```

Searches are always case-insensitive. A slash inside the expression is
written as `\/`, and an expression that does not compile is reported as
an error instead of falling back to a literal match — an explicit regex
with a typo should not silently return the wrong hosts. A term that only
happens to contain a slash (`srv/data`) stays an ordinary term; the
regex form needs the value to both start and end with a slash.

## Creation date

`created:` is the one field that is not matched as a pattern — it takes a
date and returns the hosts (or objects) that were created on that day:

```text
created:today                              created today
created:yesterday                          created the day before
created:2026-09-22                         created on that day
created:>=2026-09-01                       created on or after that day
created:>=2026-09-01 created:<=2026-09-07  created within that week
h:web* created:today                       combines with every other term
```

The date is written as `YYYY-MM-DD` and may be prefixed with `>=`, `>`,
`<=` or `<`. Two terms combine into a range, like every other pair of
terms. `create_time:` and `created_at:` are accepted spellings of the
same field. Anything that is not a date (`created:tomorrow`,
`created:web*`) is reported as an error rather than silently returning
nothing.

The day is the one on **your own clock**: the browser tells the syncer
which timezone it is in, and `created:today` means today where you are,
not in UTC. The timestamps themselves stay stored in UTC — that is what
keeps the cleanup jobs and two servers in different countries agreeing
with each other — so the day boundaries are converted for the query.
Daylight saving time is included: a date in January is read with
January's offset.

The very first page a browser loads still counts in UTC, because that is
the page that tells the server the timezone. Everything after it uses
your own.

!!! note "Hosts that were created before this existed"

    Every host the syncer creates records its creation time — an
    import, the host form, a copy, the CSV import and the API alike.
    Hosts that were already in the database before the syncer wrote
    that timestamp carry none. For those the search falls back to the
    moment their database entry was written, which is the same event —
    so the search answers for the whole database, but for such a host
    the date is the day the syncer first stored it, not a date it
    learned from a source system.

## Key:Value filters

Besides the quick search, the filter menu of the Hosts list offers three
Key:Value filters. Each takes `key:value`, where the value is a
case-insensitive regex and numbers or booleans are matched as text;
`key:none` lists the hosts carrying the key with an empty value.

- **Label Key:Value** — the labels stored on the host
- **Inventory Key:Value** — the inventory of the host
- **Checkmk Attribute Key:Value** — the attributes of the host's last
  Checkmk sync: labels and inventory after the Checkmk rewrite rules,
  plus what CMDB templates add. These are the green badges in the
  Labels column. A host edited since its last sync has none of them
  until the next sync, so it is not found by this filter in between.

## Errors

Malformed expressions (unbalanced parentheses, a dangling operator, a
field name without a value, an unterminated quote) display an inline
error message above the host list and return an empty result. The
expression itself stays in the search box so you can correct it.
