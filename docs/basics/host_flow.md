# Host Flow
<span class="since">Since 4.6</span>

The Flow of a host shows where it comes from and which rules of a module
change something on its way to the export, with what they change. It is
the short form of the [debug page](debug_rules.md): rules that do not match,
or match and change nothing, are left out.

Go to: open a host, tab **Flow**, or click the shuffle icon in the host list.

The page draws the way as a graph of stages, from the source to the module.
A stage with an effect is blue, a stage without one grey. A Filter rule that
drops the host shows red and branches off to **Not exported**, the stages
behind it are dashed. A click on a stage shows its details below the graph. The page opens on the
first rule stage that changes something.

## Origin

- **Source**: the account that imported the host, with its type. A host
  without an account was created in the GUI or through the API; an object
  of CMDB mode shows as managed in the Syncer. The details also show the
  shadow source, the creation and last import times and a lifecycle other
  than active.
- **Import name**: shows **renamed** when the hostname rewrite of the
  account (see [Rewrite Hostnames](rewrite_hostnames.md)) made another name
  of the one the source delivers. The Syncer records the source name with
  every import from 4.6 on; hosts last imported before show nothing here.
- **Templates**: how many attributes the templates add. The details list
  every template in order of priority with its labels: the value it gives
  the host, merged for attributes merged in the System Config, or why it
  gives nothing (the host has its own value, or an earlier template sets
  it). Templates the account gives every host it imports are marked.

## Way through a module

Pick the module: Checkmk, Netbox Device, Ansible (with its project),
i-doit, VMware or Jira Cloud. Only modules you have the right for are
offered. The stages follow the order of the export, each with the number
of rules and changes:

1. Custom Attributes that set a value.
2. Rewrite Attributes that change a value, as old → new, or remove an
   attribute. A rewrite to the value the attribute already has is left out.
3. Filter rules: a rule with Ignore Host(s) ends the way with
   **Not exported**, the later stages show as skipped.
4. The export rules of the module and their outcomes.

The last stage says whether the host passes the rules of the module.
Every rule links to its edit page. Account passwords in rule outcomes show
as a placeholder. Like the debug page, opening the Flow clears the cached
rule results of the host; the next export computes them again.
