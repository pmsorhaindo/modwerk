#!/usr/bin/env python3
"""The draft's files agree with each other: hooks.s and its copy in turing.s, runtime.json and manifest.py, the
emulator gates' expectations, versions and capture hashes. Text only: no toolchain, firmware or unit."""
import ast
import hashlib
import json
from pathlib import Path
import re
import unittest
import verify
import verify_arpgen
import verify_beta

HERE = Path(__file__).resolve().parent
read = lambda name: (HERE / name).read_text()


def c_strings(text):
    """The project-line literals in turing.c, as the compiler writes them to turing.s."""
    return set(re.findall(r'"(#(?:SHREG|TURING)_[^"]*)"', re.sub(r'/\*.*?\*/', '', text, flags=re.S)))


def detours():
    """[(address, symbol)] of manifest.py's Detour calls, read without octabam's schema on the path."""
    calls = [n for n in ast.walk(ast.parse(read('manifest.py'))) if isinstance(n, ast.Call) and getattr(n.func, 'id', '') == 'Detour']
    return [(n.args[0].value, n.args[3].value) for n in calls]


class Files(unittest.TestCase):
    def setUp(self):
        self.runtime = json.loads(read('runtime.json'))
        self.document = json.loads(read('octamod.module.json'))

    def test_turing_s_carries_hooks_s_and_the_project_keys(self):
        """generate.py --check needs the ColdFire compiler; this catches an edit to hooks.s or a saved key without it."""
        self.assertTrue(read('turing.s').endswith(read('hooks.s')), 'hooks.s changed: run generate.py')
        built = set(re.findall(r'\.string\s+"(#[^"]*)"', read('turing.s')))
        # tm_prefix's comparisons with a constant key may be compiled away; every line format is a string.
        self.assertEqual({s for s in c_strings(read('turing.c')) if '=' in s} - built, set())

    def test_every_subscription_names_a_symbol(self):
        source = read('turing.s')
        rows = [r['fn'] for r in self.runtime['subscribe']] + [r['data'] for r in self.runtime['contribute']]
        for name in rows:
            self.assertRegex(source, rf'(?m)^\s*{re.escape(name)}:', name)

    def test_the_wire_gate_expects_the_sites_the_package_patches(self):
        replaced = {r['replaces'] for r in self.runtime['subscribe'] if 'replaces' in r}
        sites = detours()
        self.assertLessEqual(replaced, {symbol for _, symbol in sites})
        patched = {address for address, symbol in sites if symbol not in replaced}
        self.assertEqual(verify_beta.PATCHED_SITES, len(patched))
        events = {int(e['site'], 16) for e in json.loads(verify_beta.OCTATRACK_EVENTS.read_text())['events'] if e.get('site')}
        self.assertEqual(patched & events, set(), 'patches a site the base owns')

    def test_storage_gate_allows_only_base_repairs(self):
        start = 0x100f9000
        sentinel = bytes(0x7000)
        for address, allowed in (
            (0x100f91f4, False),  # gap after the base's sample memory record
            (0x100f9800, False),  # midi-scenes
            (0x100fbf00, False),  # kits
            (0x100fe000, True),   # base FX map
            (0x100ffd40, True),   # base machine map
            (0x100fff00, False),  # first byte after the machine map
        ):
            with self.subTest(address=hex(address)):
                actual = bytearray(sentinel)
                actual[address - start] ^= 1
                self.assertEqual(verify_arpgen.battery_unchanged_outside_base(start, sentinel, actual), allowed)

    def test_legacy_fixtures_start_without_the_modules_lines(self):
        stock = ['[SETTINGS]', 'PATTERN_CHANGE_AUTO_SILENCE_TRACKS=0', '#SEQUENCER_SCALE=1']
        own = ['#SHREG_S2=1', '#SHREG_B1_P1_T1=1,64,16,64,64', '#TURING_S2=1', '#TURING_T3=1,30,12']
        self.assertEqual(verify.without_module_lines(own[:2] + stock + own[2:]), stock)

    def test_one_version(self):
        version = self.document['version']
        self.assertEqual(json.loads(read('CHANGELOG.json'))[0]['version'], version)
        self.assertIn('Version: ' + version, read('README.md'))
        self.assertIn(version, read('TESTING.md').splitlines()[0])
        self.assertIn(version, read('HARDWARE_TEST.md').splitlines()[0])

    def test_readme_names_the_fixed_slot_store(self):
        readme = read('README.md')
        self.assertIn('# MIDI Shift Register', readme)
        self.assertIn('fixed-slot store', readme)
        overview = readme.split('## Overview', 1)[1].split('## Controls', 1)[0]
        self.assertNotRegex(overview, r'(?i)this (module|register|engine).{0,40}shift register')
        self.assertNotIn('looping shift register', overview)

    def test_hardware_sheet_has_the_pr45_ear_checks(self):
        sheet = read('HARDWARE_TEST.md')
        for needle in ('LEN 2 → 16 → 2 at LOCK 127', 'LOCK 102', '16 → 3 → 16',
                       'LOCK below 96 at the default LEN 16', 'Texture at locked LEN 8',
                       'Result: Pass / Fail / Not tested'):
            self.assertIn(needle, sheet, needle)
        self.assertGreaterEqual(sheet.count('Result: Pass / Fail / Not tested'), 4)

    def test_provenance_record_is_linked_and_states_the_copy_finding(self):
        provenance = read('PROVENANCE.md')
        self.assertIn('PROVENANCE.md', read('README.md'))
        self.assertIn('PROVENANCE.md', self.document['license']['declaration'])
        self.assertIn('No CC-BY-SA or GPL source was copied.', provenance)
        self.assertIn('modwerk_events.h', provenance)
        self.assertIn('GPL-3.0-or-later', provenance)
        self.assertIn('ad812bba9c28e91fdcb269df54e30a257cfe9c7e', provenance)
        self.assertIn('bdc854b97c6088b0822ef74322204d2f45dc6564', provenance)
        self.assertIn('a8ce3b25c45762925b0163a030981759382677de', provenance)
        self.assertIn('22ebff77a6831e2c73b4cb7d80fe3b3956908822', provenance)
        self.assertIn('bcc10eff0d7488394a1e9cffe9260676dd63461f', provenance)
        self.assertIn('755a02accbfa450b7fecfc38ad8b7bd58c6c33b0', provenance)

    def test_captures_match_their_record(self):
        record = json.loads(read('media/capture.json'))
        for name, digest in record['files'].items():
            self.assertEqual(hashlib.sha256((HERE / 'media' / name).read_bytes()).hexdigest(), digest, name)
        self.assertEqual({Path(m['path']).name for m in self.document['media']}, set(record['files']))
        for row in self.document['media']:
            self.assertEqual((row['captureType'], row['otUi']['moduleVersion']), (record['method'], record['moduleVersion']))


if __name__ == '__main__':
    unittest.main()
