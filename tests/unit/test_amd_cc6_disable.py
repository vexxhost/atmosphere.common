# Copyright (c) 2026 VEXXHOST, Inc.
# SPDX-License-Identifier: Apache-2.0

import json
import os
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
FIXTURES_DIR = TESTS_DIR / "fixtures"
REPO_ROOT = TESTS_DIR.parents[1]
ROLE_DIR = REPO_ROOT / "roles" / "amd_cc6_disable"

# CPU facts fixtures (plus synthetic Ryzen).
EPYC_FACTS = {"architecture": "x86_64", "processor": ["0", "AuthenticAMD", "AMD EPYC 7402 24-Core Processor"]}
INTEL_FACTS = {"architecture": "x86_64", "processor": ["0", "GenuineIntel", "Intel(R) Xeon(R) CPU E5-2620 v4 @ 2.10GHz"]}
ARM_FACTS = {"architecture": "aarch64", "processor": ["0", "0x43", "1"]}
RYZEN_FACTS = {"architecture": "x86_64", "processor": ["0", "AuthenticAMD", "AMD Ryzen 9 7950X"]}

# Rome-B0 /proc/cpuinfo fixture.
ROME_B0 = (FIXTURES_DIR / "cpuinfo_amd_epyc_rome_b0.txt").read_text(encoding="utf-8")
# Synthetic edge cases (no non-Rome-B0 AMD EPYC host was reachable).
SYNTHETIC_ROME_B1 = ROME_B0.replace("stepping\t: 0", "stepping\t: 1")
SYNTHETIC_MILAN = ROME_B0.replace("cpu family\t: 23", "cpu family\t: 25").replace("model\t\t: 49", "model\t\t: 1")
SYNTHETIC_MIXED = ROME_B0.replace("stepping\t: 0", "stepping\t: 1", 1)


def _ansible_playbook():
    return [shutil.which("ansible-playbook")] if shutil.which("ansible-playbook") else [
        shutil.which("uvx"), "--from", "ansible-core==2.18.17", "ansible-playbook"
    ]


def _stub(path: Path, body: str) -> None:
    path.write_text(body, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


class TestAmdCc6Disable(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cmd = _ansible_playbook()

    def _run(
        self, *, facts=None, cpuinfo=ROME_B0, lockdown="[none] integrity\n",
        sb=0, sm=0, mokutil=None, rdmsr=None, has_msr=True, check=False, persist=False,
    ):
        with tempfile.TemporaryDirectory() as tmp:
            r = Path(tmp)
            bins, log, cnt = r / "bin", r / "calls", r / "cnt"
            bins.mkdir()
            cnt.write_text("0", encoding="utf-8")
            cpuinfo_path = r / "cpuinfo"
            cpuinfo_path.write_text(cpuinfo, encoding="utf-8")
            if lockdown is not None:
                (r / "lockdown").write_text(lockdown, encoding="utf-8")
            if sb is not None:
                (r / "sb").write_bytes(bytes([6, 0, 0, 0, sb]))
            if sm is not None:
                (r / "sm").write_bytes(bytes([6, 0, 0, 0, sm]))
            if has_msr:
                (r / "msr").mkdir()
            unit_dir = r / "systemd"
            unit_dir.mkdir()
            if persist:
                (r / "msr.conf").write_text("msr\n", encoding="utf-8")
                (r / "msr.conf").chmod(0o644)
                shutil.copy2(ROLE_DIR / "files" / "disable-cc6.service", unit_dir / "disable-cc6.service")
                (unit_dir / "disable-cc6.service").chmod(0o644)
            _stub(bins / "modprobe", f"#!/bin/sh\necho \"modprobe $*\" >> {log}\n")
            _stub(bins / "wrmsr", f"#!/bin/sh\necho \"wrmsr $*\" >> {log}\n")
            if mokutil is not None:
                _stub(bins / "mokutil", f"#!/bin/sh\nprintf '%s\n' '{mokutil}'\n")
            (r / "seq.json").write_text(json.dumps(rdmsr or ["484848\n484848\n", "80808\n80808\n"]), encoding="utf-8")
            _stub(
                bins / "rdmsr",
                "#!/usr/bin/env python3\nimport json, sys\n"
                f"open({str(log)!r}, 'a').write('rdmsr ' + ' '.join(sys.argv[1:]) + '\\n')\n"
                f"n = int(open({str(cnt)!r}).read())\nopen({str(cnt)!r}, 'w').write(str(n + 1))\n"
                f"s = json.load(open({str(r / 'seq.json')!r}))\nsys.stdout.write(s[min(n, len(s) - 1)])\n",
            )
            coll = r / "collections" / "ansible_collections" / "atmosphere" / "common"
            (coll / "plugins" / "modules").mkdir(parents=True)
            shutil.copy2(REPO_ROOT / "galaxy.yml", coll / "galaxy.yml")
            mod_text = (REPO_ROOT / "plugins" / "modules" / "cpuinfo_facts.py").read_text(encoding="utf-8")
            mod_text = mod_text.replace('CPUINFO_PATH = "/proc/cpuinfo"', f"CPUINFO_PATH = {str(cpuinfo_path)!r}")
            (coll / "plugins" / "modules" / "cpuinfo_facts.py").write_text(mod_text, encoding="utf-8")
            role = coll / "roles" / "amd_cc6_disable"
            shutil.copytree(ROLE_DIR, role)
            main = (role / "tasks" / "main.yml").read_text(encoding="utf-8")
            (role / "tasks" / "main.yml").write_text(main.replace("become: true", "become: false"), encoding="utf-8")
            apply = (role / "tasks" / "apply.yml").read_text(encoding="utf-8")
            apply = apply.replace("        owner: root\n", "").replace("        group: root\n", "")
            apply = apply.replace("      ansible.builtin.package:\n        name: msr-tools\n        state: present", "      ansible.builtin.debug:\n        msg: pkg")
            apply = apply.replace(
                "      ansible.builtin.systemd_service:\n        name: disable-cc6.service\n        enabled: true\n        state: started\n        daemon_reload: \"{{ _amd_cc6_disable_unit_file is changed }}\"",
                "      ansible.builtin.debug:\n        msg: svc",
            )
            (role / "tasks" / "apply.yml").write_text(apply, encoding="utf-8")
            (r / "library").mkdir()
            (r / "library" / "fake_facts.py").write_text(
                "from ansible.module_utils.basic import AnsibleModule\n"
                "m = AnsibleModule(argument_spec=dict(facts=dict(type='dict', required=True)))\n"
                "m.exit_json(changed=False, ansible_facts=m.params['facts'])\n",
                encoding="utf-8",
            )
            pb = r / "pb.yml"
            pb.write_text(
                "- hosts: localhost\n  connection: local\n  gather_facts: false\n"
                "  pre_tasks:\n    - fake_facts:\n        facts: \"{{ _init_facts }}\"\n"
                "  roles: [atmosphere.common.amd_cc6_disable]\n"
                "  post_tasks:\n    - name: PLAY_CONTINUED\n      ansible.builtin.debug:\n        msg: PLAY_CONTINUED\n",
                encoding="utf-8",
            )
            ev = {
                "_init_facts": facts or EPYC_FACTS,
                "_amd_cc6_disable_lockdown_path": str(r / "lockdown"),
                "_amd_cc6_disable_secure_boot_efivar_path": str(r / "sb"),
                "_amd_cc6_disable_setup_mode_efivar_path": str(r / "sm"),
                "_amd_cc6_disable_msr_module_sysfs_path": str(r / "msr"),
                "_amd_cc6_disable_modules_load_path": str(r / "msr.conf"),
                "_amd_cc6_disable_systemd_unit_dir": str(unit_dir),
            }
            env = {
                **os.environ,
                "PATH": f"{bins}:{os.environ.get('PATH', '')}",
                "ANSIBLE_COLLECTIONS_PATH": str(r / "collections"),
                "ANSIBLE_LIBRARY": str(r / "library"),
                "ANSIBLE_NOCOLOR": "1",
            }
            args = self.cmd + ["-i", "localhost,", "-e", json.dumps(ev), str(pb)] + (["--check"] if check else [])
            proc = subprocess.run(args, env=env, capture_output=True, text=True, check=False)
            return (
                proc.returncode, proc.stdout + proc.stderr,
                log.read_text(encoding="utf-8").splitlines() if log.exists() else [],
                (r / "msr.conf").exists(), (unit_dir / "disable-cc6.service").exists(),
            )

    def test_non_epyc_facts_skip_in_one_task(self):
        for facts in (INTEL_FACTS, ARM_FACTS, RYZEN_FACTS):
            rc, out, calls, mc, u = self._run(facts=facts)
            self.assertEqual(rc, 0, out)
            self.assertIn("skipped=1", out)
            self.assertNotIn("cpuinfo_facts", out)
            self.assertIn("PLAY_CONTINUED", out)
            self.assertEqual((calls, mc, u), ([], False, False))

    def test_synthetic_non_rome_b0_epyc_skips_block_and_continues_play(self):
        for cpu in (SYNTHETIC_ROME_B1, SYNTHETIC_MILAN, SYNTHETIC_MIXED):
            rc, out, calls, mc, u = self._run(cpuinfo=cpu, lockdown="none [integrity]\n", sb=1, sm=0)
            self.assertEqual(rc, 0, out)
            self.assertIn("changed=0", out)
            self.assertIn("PLAY_CONTINUED", out)
            self.assertEqual((calls, mc, u), ([], False, False))

    def test_lockdown_blocks(self):
        rc, out, calls, mc, u = self._run(lockdown="none [integrity]\n")
        self.assertNotEqual(rc, 0)
        self.assertIn("EPERM", out)
        self.assertEqual((calls, mc, u), ([], False, False))

    def test_secure_boot_gates(self):
        rc, out, calls, _, _ = self._run(sb=1, sm=0)
        self.assertNotEqual(rc, 0)
        self.assertIn("Secure Boot", out)
        self.assertEqual(calls, [])
        rc, out, calls, _, _ = self._run(sb=None, sm=None, mokutil="SecureBoot enabled")
        self.assertNotEqual(rc, 0)
        self.assertEqual(calls, [])
        rc, out, calls, _, _ = self._run(sb=1, sm=1)
        self.assertEqual(rc, 0, out)
        self.assertIn("wrmsr -a 0xC0010296 0x80808", calls)

    def test_initial_484848_applies_persists_and_verifies(self):
        rc, out, calls, mc, u = self._run(has_msr=False)
        self.assertEqual(rc, 0, out)
        self.assertEqual(calls, ["modprobe msr", "rdmsr -a 0xC0010296", "wrmsr -a 0xC0010296 0x80808", "rdmsr -a 0xC0010296"])
        self.assertEqual((mc, u), (True, True))
        self.assertIn("changed=4", out)

    def test_already_80808_is_idempotent(self):
        rc, out, calls, _, _ = self._run(rdmsr=["80808\n80808\n"], persist=True)
        self.assertEqual(rc, 0, out)
        self.assertEqual(calls, ["rdmsr -a 0xC0010296", "rdmsr -a 0xC0010296"])
        self.assertIn("changed=0", out)

    def test_bad_or_mixed_msr_aborts_without_write(self):
        for bad in (["484849\n"], ["484848\n80808\n"], ["\n"]):
            rc, out, calls, mc, u = self._run(rdmsr=bad)
            self.assertNotEqual(rc, 0, out)
            self.assertEqual((calls, mc, u), (["rdmsr -a 0xC0010296"], False, False))

    def test_verify_failure_and_check_mode(self):
        rc, _, calls, _, _ = self._run(rdmsr=["484848\n", "484848\n"])
        self.assertNotEqual(rc, 0)
        self.assertIn("wrmsr -a 0xC0010296 0x80808", calls)
        rc, out, calls, mc, u = self._run(has_msr=False, check=True)
        self.assertEqual(rc, 0, out)
        self.assertEqual((calls, mc, u), ([], False, False))


if __name__ == "__main__":
    unittest.main()
