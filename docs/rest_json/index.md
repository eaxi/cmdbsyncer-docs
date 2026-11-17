# Rest and Json

The Syncer allows you to directly import Json Files or Simple Rest APIs, which return plain Json and don't have special Authentication.


## Rest API
Everything is configured using an [Account](../basics/accounts.md). The Following Options are available:

| Option             | Description                                                     |
| ------------------ | --------------------------------------------------------------- |
| `auth_type`        | Empty if you want a Header based auth, else `Basic` or `Digest` |
| `cert`             | Path to a Certificate for Certificat Based auth                 |
| `request_headers`  | Send Custom Headers like for Auth or Content Type               |
| `data_key`         | Empty or key where the Data will be found.                      |
| `hostname_field`   | In which field can the Hostname be found                        |
| `rewrite_hostname` | Jinja if you want to rewrite the hostname                       |
| `method`           | The request can be changed from GET to POST.                    |
| `post_body`        | If POST mode, specify the JSON Body here, Jinja is supported    |

## POST Body with Jinja
<span class="since">Since 4.5</span>

`post_body` is rendered with Jinja before the request is sent. All
[Jinja functions](../advanced/jinja_functions.md) work there, including
`{{ACCOUNT:name:field}}`, `secret_value()` and the
[Lookup Tables](../basics/lookup_tables.md). There are no host attributes,
the body is built once per import.

To send one entry per line of a lookup table, loop over `lookup_rows()`.
Use the `tojson` filter for the values, it adds the quotes and escapes
whatever would break the JSON:

```jinja
{"filter": [{% for row in lookup_rows('sites') %}{"name": {{ row.location | tojson }}, "dc": {{ row.datacenter | tojson }}}{% if not loop.last %},{% endif %}{% endfor %}]}
```

If the columns of the table already match the fields the API expects, the
whole table can be sent as a list:

```jinja
{"items": {{ lookup_rows('sites') | tojson }}}
```

An undefined variable or a syntax error stops the import with an error
instead of sending a broken body.



## JSON File
Like for Rest API, everthing is configured in an Account.
Here, you just need to set the Path to the File. 
Fields like hostname_field are described above in the description of Rest API

## When Using the  data_key
The data_key can be confusing. Here two examples to see what it's for.

In this Example, data_key needs to be 'results'
```json
{'results': [{data},{data}]}
```

In this case, the data key needs to be empty
``` json
[{data},{data}]
```
