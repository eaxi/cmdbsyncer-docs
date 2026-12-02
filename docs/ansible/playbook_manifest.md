# Playbook Manifest

The Syncer surfaces playbooks in the [Run Playbook page](run_from_ui.md) and in the [Fire Rule dropdown](fire_rules.md) from a manifest file. Files not listed in the manifest stay invisible — that gives admins explicit control over what shows up in the UI.

Two files are read, in this order, and merged:

| File                          | Purpose                                                                   | Tracked in git      |
| :---------------------------- | :------------------------------------------------------------------------ | :-----------------: |
| `ansible/playbooks.yml`       | Bundled catalog. Ships with the Syncer and seeds the reference playbooks. | yes                 |
| `ansible/playbooks.local.yml` | Site-local additions and overrides of bundled playbooks.                  | **no** (gitignored) |

Your own playbooks need no manifest, see [Own Playbooks](#own-playbooks).

Local entries are merged on top of the bundled manifest. An entry with the same `file` overrides the bundled one — that is how you rename a shipped playbook for your users without diverging from the upstream catalog.

## Schema

```yaml
playbooks:
  - file: cmk_agent_mngmt.yml          # required, must exist in ansible/
    name: "Checkmk: Manage Host Agent" # required, shown in the UI
    description: "Install/update the Checkmk agent and register TLS / bakery."
```

| Key | Required | Notes |
| :-- | :------: | :---- |
| `file` | yes | Filename relative to the `ansible/` directory (or to `CMDBSYNCER_ANSIBLE_DIR`). Must exist on disk; missing files are dropped at load time with a warning. |
| `name` | yes | Friendly label shown in the Run Playbook list and as the SelectField label in Fire Rules. |
| `description` | no | Reserved for future detail rendering. |

## Own Playbooks

Your own playbooks go into a directory of their own, `ansible_custom/`, next
to the bundled `ansible/` directory. An update of the Syncer never touches
it. `cmdbsyncer sys self_configure` creates it with the example playbook
`example_ping.yml`. On a pip install without the bundled playbooks it is
created next to the venv, in the directory of the installation.

Set another location with `ANSIBLE_CUSTOM_DIR` in `local_config.py` or the
`CMDBSYNCER_ANSIBLE_CUSTOM_DIR` environment variable. In a container, put
the directory on a volume (for example `/srv/ansible_custom`), otherwise it
is lost with the next image.

Every playbook directly in this directory shows up under **Own Playbooks**
on the Run Playbook page and in the [Automatic Runs](fire_rules.md), as
`custom/<file>`. No manifest and no restart needed. The name shown is the
`name` of the first play, else the file name:

```yaml
# ansible_custom/restart_haproxy.yml
- name: "HAProxy: Rolling Restart"
  hosts: all
  tasks:
    - name: "Restart haproxy"
      ansible.builtin.service:
        name: haproxy
        state: restarted
```

- Only files ending in `.yml` or `.yaml` that hold a list of plays count.
  Vars files and other YAML next to them stay out of the list.
- Roles go into `ansible_custom/roles/`. An `ansible.cfg` there applies to
  these playbooks, the runs start in this directory.
- An own playbook has no default inventory. Choose it in the start dialog,
  the dialog remembers it per playbook in the browser.
- The prefix `custom/` keeps your playbooks apart from bundled ones, a file
  may have the same name as a bundled playbook.

## Renaming a bundled playbook

Override by `file` in the local manifest:

```yaml
# ansible/playbooks.local.yml
playbooks:
  - file: cmk_agent_mngmt.yml
    name: "Onboard Linux Host (Checkmk Agent)"
```

The bundled "Checkmk: Manage Host Agent" entry is replaced by the local one for everyone using this Syncer instance.
