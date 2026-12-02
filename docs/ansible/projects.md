# Ansible Inventory Projects

Ansible rules — Host Attributes (filter), Rewrite, Variables and Automatic Runs (playbook fire rules) — used to live in one global pool. Every inventory render walked every enabled rule, and there was no way to say "for this playbook, only use these rules". **Projects** add that dimension.

A project is a named group of rules. Each enabled project automatically becomes its own [inventory provider](inventory_providers.md), so the same selection mechanism that picks between `ansible` and `cmk_sites` now also picks between `prod-linux`, `dev-windows`, or whatever rule sources you define.

## What changes for existing installs

**Nothing breaks.** On first start the Syncer auto-creates a project called `Default` and migrates every existing project-less rule into it. The bare `ansible` provider — what bundled playbooks reference today via `inventory: ansible` — now serves the Default project's rules. The migration is idempotent; running again is a no-op.

Newly created rules also default to the Default project so the project-grouped UI never has orphans.

## When to use a project

| Situation | Recommendation |
| :-------- | :------------- |
| One Ansible target system, all hosts feed the same rules | Stay project-less. Use the default `ansible` provider. |
| Two distinct rule worlds (prod vs. dev, Linux vs. Windows, customer-A vs. customer-B) that must not bleed into each other | Create one project per world; assign rules accordingly; pick the matching provider per playbook. |
| One shared rule set with a few project-specific overrides | Today: duplicate the shared rule into both projects. (Cascade is on the wishlist; no project = global is the only built-in cascade.) |

## The project workspace

**Modules → Ansible → Inventory Projects** is the entry point. Click **Open** next to a project's name to open its detail page — that's the project-scoped workspace with the hosts of the inventory and all four rule types of the project:

- Hosts in this inventory, see [below](#which-hosts-are-in-the-inventory)
- Variables (custom variables of the hosts)
- Host Attributes (filter rules): which host attributes are passed to playbooks as variables; without a rule none are
- Rewrite Attributes
- [Automatic Runs](fire_rules.md) (playbook fire rules): start a playbook once per matching host, from the cron job

Each section has a **+ New** button that opens the matching rule editor with the project pre-selected, and lands you back on the project page after save. The flat list views under the same Ansible menu remain available for cross-project work — they're sorted by project and inject a banner row at every transition so you can scan many projects at once.

## Creating a project

**Modules → Ansible → Inventory Projects → Create**:

| Field | Notes |
| :---- | :---- |
| Name | Unique, alphanumeric (plus `_`, `-`, `.`). Cannot collide with built-in providers (`ansible`, `cmk_sites`). The provider name **is** the project name. |
| Description | Free text shown in the list view. |
| Enabled | Disabled projects are excluded from the resolver — their playbooks/rules go offline without losing the records. |

## Which hosts are in the inventory

The **Hosts** card of the project form holds conditions, the same as in the
rules: match the hostname or any host attribute, all or any of them. Only
hosts matching them are in the inventory of the project, also hosts no rule
gives a variable. With **Match without any condition** (the default, and
every project from before) every host is in, as long as a rule gives it a
variable.

The project page shows the hosts in the inventory, 100 at a time with
**Show more**, and a search over the hostnames. A click on a host shows its
variables, the values of secrets (names with `secret`, `password`, `token`,
…) masked. It asks the same inventory a playbook run gets; searching and
paging reuse that answer for a minute, **Reload** asks again. **Edit hosts**
opens the conditions.

For a single host the Ansible host debug page shows
`ignore_host: not matched by the conditions of the Inventory Project` when
the conditions leave it out.

## SSH login of the inventory

The **SSH Login** card of the project form keeps the login for the hosts
of this inventory: SSH user, SSH password, sudo password, SSH private key
(without passphrase) and a [jump host](#jump-host). Passwords and key are stored encrypted and never shown
again; the form says **Stored.** under a field that holds one. Leave a field
empty to keep what is stored, tick **Remove the stored passwords and key**
to drop them. The start dialog can save its login here too,
see [Login of the run](run_from_ui.md#login-of-the-run).

A run against the inventory uses the stored login for every field the
[start dialog](run_from_ui.md#login-of-the-run) leaves empty. An empty sudo
password is the SSH password. [Automatic Runs](fire_rules.md) of the project
log in with it too, they cannot ask.

### Jump host

When the hosts can only be reached through a jump host, enter it as
**Jump host** in the SSH Login card or in the start dialog: `user@host`, or
`user@host:port` for another SSH port. Every connection of the run goes
through it, file transfers included.

The login on the jump host takes the SSH private key of the run, or the keys
of the user the Syncer runs as. A password is not possible there: `sshpass`
answers only the password prompt of the target host. The host key of the
jump host is not checked, as for the target hosts.

A variable `ansible_ssh_common_args` on a host replaces the jump host for
that host.

The new project is reachable as a provider immediately — no app restart:

```bash
cmdbsyncer ansible list-inventory-providers
ansible
cmk_sites
prod-linux              # ← the new project
```

## Assigning rules to a project

Every rule editor in the Ansible section has a **Project** dropdown in the Main Options card. Leave it blank to keep the rule global (served by `ansible`); pick a project to make it part of that project's isolated rule source.

The four rule types covered:

- **Host Attributes** (filter rules) — only applies inside the chosen project's renderer.
- **Rewrite Attributes** — only applies inside the chosen project's renderer.
- **Variables** (custom variables) — only applies inside the chosen project's renderer.
- **Playbook Fire Rules** — project is metadata for organization; firing happens project-wide via the cron command.

## Pointing a playbook at a project

Use the manifest's `inventory:` field to bind a playbook to the project's provider:

```yaml
# ansible/playbooks.local.yml
playbooks:
  - file: prod_linux_onboarding.yml
    name: "Prod Linux: Onboarding"
    inventory: prod-linux         # ← provider name = project name
```

The Run Playbook UI now dispatches that playbook against the inventory rendered by the `prod-linux` project's rules only. `dev-windows` rules are invisible to that run.

## Strict isolation

By design, a project's provider sees **only** rules with `project = <that project>`. Rules with `project = None` (global) are **not** mixed in. If you want a "common defaults plus project-specific overrides" model, duplicate the common rule into each project. We may add a cascade option later if there is demand.

## CLI / HTTP

Both transports are project-aware automatically — the resolver lives below them:

```bash
# Local CLI
cmdbsyncer ansible inventory prod-linux --list

# REST API
curl -H "x-login-user: USER:SECRET" \
  https://syncer/api/v1/inventory/ansible/prod-linux
```

The full provider listing exposes both static and dynamic (project-backed) names:

```bash
cmdbsyncer ansible list-inventory-providers
curl https://syncer/api/v1/inventory/ansible
```
