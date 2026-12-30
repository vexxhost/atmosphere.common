# `amd_cc6_disable`

Mitigate AMD Erratum 1474 on AMD EPYC Rome-B0 CPUs (family `23`, model `49`,
stepping `0`) by setting MSR `0xC0010296` from `484848` to `0x80808` and
persisting the change across reboots.

## How It Works

`tasks/main.yml` gates `include_tasks: apply.yml` solely on `ansible_facts`
(`architecture == x86_64`, `AuthenticAMD`, and `EPYC` in `processor`), so
Intel, ARM, and non-EPYC hosts skip the role in one task. Fact gathering must
be enabled.

Because Ansible's `linux.py` fact collector does not expose numeric CPU
family, model, or stepping, `tasks/apply.yml` calls
`atmosphere.common.cpuinfo_facts` to populate `ansible_facts['cpuinfo']` and
gates the remaining tasks in a single `block:` so non-Rome-B0 AMD EPYC hosts
skip cleanly while continuing the rest of the play.

On matching Rome-B0 hosts, it:

1. Fails if kernel lockdown is present and not `[none]` (MSR writes fail with `EPERM`).
2. Fails if UEFI Secure Boot is enabled outside Setup Mode (`efivars` with `mokutil` fallback).
3. Installs `msr-tools`, loads `msr`, and reads `rdmsr -a 0xC0010296`.
4. Writes `wrmsr -a 0xC0010296 0x80808` only when all CPUs read `484848`, leaves `80808` unchanged, and aborts on empty, unexpected, or mixed values.
5. Writes `/etc/modules-load.d/msr.conf` and `/etc/systemd/system/disable-cc6.service` (`0644`), enables/starts the unit, and asserts every CPU reports `80808`.

Do not enable `disable-cc6.service` manually on unverified hardware; it runs
`wrmsr` unconditionally on boot.

## Usage

This role exposes no configurable defaults.

```yaml
- hosts: baremetal_compute
  roles:
    - role: atmosphere.common.amd_cc6_disable
```
