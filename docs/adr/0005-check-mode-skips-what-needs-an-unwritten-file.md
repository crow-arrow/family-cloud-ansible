# In check mode, a role skips the steps that need a file or package it has not written yet

`ansible-playbook --check` must finish on a new host (except for `netbird`, see below) and on a
host that somebody set up by hand. In check mode a role only reports the files and packages that
it would write. The next step then sees the old state of the host. On a new host, starting
fail2ban failed, because the package was not there. On a host with an older `/opt/immich/docker-compose.yml`, the start of
Immich used this old file and failed on an image that the role never uses.

The roles therefore skip such a step, but only in check mode and only when an earlier task of
the same role would change its input:

`when: not (ansible_check_mode and (immich_env.changed or immich_compose.changed))`

If the input would not change, the step runs in check mode too, and still reports a stopped
service or container.

Molecule applies each of its roles, except `netbird`, in check mode to a clean container, before the real run.

## Considered Options

- **`when: not ansible_check_mode` on each of these steps.** Shorter, but a check run on a
  finished host would no longer report a stopped container.
- **Ignore the errors in check mode.** Rejected: it would also hide real errors.
- **Write the files to a temporary directory in check mode and test the start with them.** It
  would check more, but a check run would then write secrets to the host, and each role would
  need a second path through its tasks.

## Consequences

- A check run does not prove that the containers and services start with the new files. The lab
  does.
- A step after a skipped step also needs the condition: a skipped task counts as not changed.
- A new task that uses a file or package from an earlier task needs the same condition. In the
  roles that Molecule tests, a missing condition fails the test.
- Molecule does not cover `immich`, `cloudflare_ddns`, `admin_ui_proxy`,
  `restore_drill`, `notify` and the hub of `beszel`. For them, a missing condition shows only in
  a check run on a host.
- `netbird` is an exception. Later roles need the overlay address, which exists only after the
  host has joined the network, so a check run on a host without Netbird stops there. Apply `base`,
  `ufw` and `netbird` for real first.
