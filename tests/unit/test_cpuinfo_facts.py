# Copyright (c) 2026 VEXXHOST, Inc.
# SPDX-License-Identifier: Apache-2.0

import importlib.util
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

TESTS_DIR = Path(__file__).resolve().parent
FIXTURES_DIR = TESTS_DIR / "fixtures"
MODULE_PATH = TESTS_DIR.parents[1] / "plugins" / "modules" / "cpuinfo_facts.py"

# Real /proc/cpuinfo fixtures.
ROME_B0 = (FIXTURES_DIR / "cpuinfo_amd_epyc_rome_b0.txt").read_text(encoding="utf-8")
INTEL = (FIXTURES_DIR / "cpuinfo_intel_xeon_e5_2620v4.txt").read_text(encoding="utf-8")
ARM64 = (FIXTURES_DIR / "cpuinfo_arm64_thunderx2.txt").read_text(encoding="utf-8")

# Synthetic edge case derived from ROME_B0 (no mixed stepping host reachable).
SYNTHETIC_MIXED = ROME_B0.replace("stepping\t: 0", "stepping\t: 1", 1)


class _ExitJson(Exception):
    def __init__(self, **kwargs):
        super().__init__(kwargs)
        self.payload = kwargs


class _FailJson(Exception):
    def __init__(self, **kwargs):
        super().__init__(kwargs)
        self.payload = kwargs


class _FakeAnsibleModule:
    def __init__(self, argument_spec=None, supports_check_mode=False):
        self.argument_spec = argument_spec
        self.supports_check_mode = supports_check_mode

    def exit_json(self, **kwargs):
        raise _ExitJson(**kwargs)

    def fail_json(self, **kwargs):
        raise _FailJson(**kwargs)


def _load_module():
    fake_ansible = types.ModuleType("ansible")
    fake_mu = types.ModuleType("ansible.module_utils")
    fake_basic = types.ModuleType("ansible.module_utils.basic")
    fake_basic.AnsibleModule = _FakeAnsibleModule
    with mock.patch.dict(sys.modules, {
        "ansible": fake_ansible,
        "ansible.module_utils": fake_mu,
        "ansible.module_utils.basic": fake_basic,
    }):
        spec = importlib.util.spec_from_file_location("cpuinfo_facts", MODULE_PATH)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod


class TestCpuinfoFacts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = _load_module()

    def test_parse_rome_b0(self):
        self.assertEqual(
            self.mod.parse_cpuinfo(ROME_B0),
            {
                "vendor_ids": ["AuthenticAMD"],
                "families": [23],
                "models": [49],
                "steppings": [0],
                "model_names": ["AMD EPYC 7402 24-Core Processor"],
                "processors": 2,
            },
        )

    def test_parse_synthetic_mixed_steppings(self):
        self.assertEqual(self.mod.parse_cpuinfo(SYNTHETIC_MIXED)["steppings"], [0, 1])

    def test_parse_intel(self):
        self.assertEqual(
            self.mod.parse_cpuinfo(INTEL),
            {
                "vendor_ids": ["GenuineIntel"],
                "families": [6],
                "models": [79],
                "steppings": [1],
                "model_names": ["Intel(R) Xeon(R) CPU E5-2620 v4 @ 2.10GHz"],
                "processors": 2,
            },
        )

    def test_parse_arm64_missing_optional_fields(self):
        self.assertEqual(
            self.mod.parse_cpuinfo(ARM64),
            {
                "vendor_ids": [],
                "families": [],
                "models": [],
                "steppings": [],
                "model_names": [],
                "processors": 2,
            },
        )

    def test_main_success_and_unreadable_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = Path(tmp) / "cpuinfo"
            fixture.write_text(ROME_B0, encoding="utf-8")
            with mock.patch.object(self.mod, "CPUINFO_PATH", str(fixture)):
                with self.assertRaises(_ExitJson) as ctx:
                    self.mod.main()
            self.assertFalse(ctx.exception.payload["changed"])
            self.assertEqual(ctx.exception.payload["ansible_facts"]["cpuinfo"]["steppings"], [0])

            missing = Path(tmp) / "does-not-exist"
            with mock.patch.object(self.mod, "CPUINFO_PATH", str(missing)):
                with self.assertRaises(_FailJson) as ctx:
                    self.mod.main()
            self.assertIn("Failed to read", ctx.exception.payload["msg"])


if __name__ == "__main__":
    unittest.main()
