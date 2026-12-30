# Copyright (c) 2026 VEXXHOST, Inc.
# SPDX-License-Identifier: Apache-2.0

from __future__ import absolute_import, division, print_function

__metaclass__ = type

DOCUMENTATION = r"""
---
module: cpuinfo_facts
short_description: Gather structured CPU identification facts from /proc/cpuinfo
version_added: "0.8.0"
description:
  - Parse C(/proc/cpuinfo) into structured lists of unique vendor IDs,
    numeric CPU families, models, steppings, model names, and processor count.
  - Useful for hardware-stepping gating where Ansible core hardware facts do
    not expose numeric family, model, or stepping values.
author:
  - VEXXHOST, Inc.
"""

EXAMPLES = r"""
- name: Gather CPU identification facts
  atmosphere.common.cpuinfo_facts:
"""

RETURN = r"""
ansible_facts:
  description: Facts added to the host.
  returned: always
  type: dict
  contains:
    cpuinfo:
      description: Parsed summary of C(/proc/cpuinfo).
      returned: always
      type: dict
      contains:
        vendor_ids:
          description: Sorted unique C(vendor_id) strings.
          type: list
          elements: str
          sample: ["AuthenticAMD"]
        families:
          description: Sorted unique integer C(cpu family) values.
          type: list
          elements: int
          sample: [23]
        models:
          description: Sorted unique integer C(model) values.
          type: list
          elements: int
          sample: [49]
        steppings:
          description: Sorted unique integer C(stepping) values.
          type: list
          elements: int
          sample: [0]
        model_names:
          description: Sorted unique C(model name) strings.
          type: list
          elements: str
          sample: ["AMD EPYC 7742 64-Core Processor"]
        processors:
          description: Number of parsed C(processor) stanzas.
          type: int
          sample: 128
"""

from ansible.module_utils.basic import AnsibleModule

CPUINFO_PATH = "/proc/cpuinfo"


def parse_cpuinfo(text):
    vendor_ids = set()
    families = set()
    models = set()
    steppings = set()
    model_names = set()
    processors = 0

    int_fields = {
        "cpu family": families,
        "model": models,
        "stepping": steppings,
    }

    for line in text.splitlines():
        if ":" not in line:
            continue
        key, value = (part.strip() for part in line.split(":", 1))
        if key == "processor":
            processors += 1
        elif not value:
            continue
        elif key == "vendor_id":
            vendor_ids.add(value)
        elif key == "model name":
            model_names.add(value)
        elif key in int_fields:
            try:
                int_fields[key].add(int(value))
            except ValueError:
                continue

    return {
        "vendor_ids": sorted(vendor_ids),
        "families": sorted(families),
        "models": sorted(models),
        "steppings": sorted(steppings),
        "model_names": sorted(model_names),
        "processors": processors,
    }


def main():
    module = AnsibleModule(argument_spec={}, supports_check_mode=True)
    try:
        with open(CPUINFO_PATH, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except OSError as exc:
        module.fail_json(msg=f"Failed to read {CPUINFO_PATH}: {exc}")

    module.exit_json(changed=False, ansible_facts={"cpuinfo": parse_cpuinfo(text)})


if __name__ == "__main__":
    main()
