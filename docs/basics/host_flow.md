# Host Flow
<span class="since">Since 4.6</span>

The Flow of a host shows where it comes from and which rules of a module
change something on its way to the export, with what they change. It is
the short form of the [debug page](debug_rules.md): rules that do not match,
or match and change nothing, are left out.

Go to: open a host, tab **Flow**.

## Origin

- **Source**: the account that imported the host, with its type. A host
  without an account was created in the GUI or through the API.
- **Hostname at import**: shown when the hostname rewrite of the account
  (see [Rewrite Hostnames](rewrite_hostnames.md)) made another name of the
  one the source delivers. The Syncer records the source name with every
  import from 4.6 on; hosts last imported before show nothing here.
- **Shadow source**, **Templates** (marked when the account gives them to
  every host it imports), **Created**, **Last import** and a lifecycle
  other than active.

## Way through a module

Pick the module: Checkmk, Netbox Device, Ansible (with its project),
i-doit, VMware or Jira Cloud. Only modules you have the right for are
offered. The steps follow the order of the export:

1. The attributes of the host: labels, inventory and the labels of its
   templates.
2. Custom Attributes that set a value.
3. Rewrite Attributes that change a value, as old → new, or remove an
   attribute. A rewrite to the value the attribute already has is left out.
4. Filter rules: a rule with Ignore Host(s) ends the way with
   **Not exported**.
5. The export rules of the module and their outcomes.

Every rule links to its edit page. Account passwords in rule outcomes show
as a placeholder. Like the debug page, opening the Flow clears the cached
rule results of the host; the next export computes them again.
