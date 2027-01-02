#!/usr/bin/env python3
"""turing.c's engine and project-line code compiled for this computer: no ColdFire toolchain, firmware or unit.

test_runtime.py runs the linked ColdFire code and stays the gate for hooks, WRITE and Part storage. This covers what
is plain C on any host, so a computer without m68k-elf binutils still checks the register against verify.py's model,
the LEN-under-LOCK rule (#31) and that a saved project's lines load back as they were, under both keys.
"""
import ctypes
from pathlib import Path
import random
import shutil
import subprocess
import tempfile
import unittest
import verify as model

HERE = Path(__file__).resolve().parent
STUBS = r'''
#include <stdio.h>
#include <string.h>
TmGlobals tm_globals; TmUi tm_ui; TmLive tm_live[TM_TRACKS];
volatile TmSettings tm_settings; volatile TmTestSeed tm_test_seed;
volatile TmCell tm_cells[CELL_COUNT]; volatile uint32_t tm_random_states[TM_TRACKS];
static uint8_t tm_written_centres[CELL_COUNT][TM_STEPS], tm_scheduled[TM_TRACKS];
static unsigned tm_migration_ready, tm_project_loading, tm_load_generation, tm_install_read_done;
static uint16_t tm_task_lock(void) { return 0; }
static void tm_task_unlock(uint16_t sr) { (void)sr; }
static uint16_t tm_index(const volatile TmCell *c) { return (uint16_t)(c - CELLS); }
static void tm_drop(uint32_t track) { tm_live[track].valid = 0; }
'''
DRIVER = r'''
static char saved[1 << 20]; static unsigned saved_n;
static int put(int file, const char *text, int n) { (void)file; memcpy(saved + saved_n, text, (size_t)n); saved_n += (unsigned)n; return n; }
static int length(const char *text) { return (int)strlen(text); }
void test_seed(uint32_t seed) { tm_globals.seed = seed; tm_globals.seeded = 1; }
const char *test_save(void) { char line[256]; saved_n = 0; tm_project_write(sprintf, length, put, line, 0); saved[saved_n] = 0; return saved; }
void test_centre(unsigned index, unsigned step, unsigned value) { tm_written_centres[index][step] = (uint8_t)value; }
unsigned test_centre_at(unsigned index, unsigned step) { return tm_written_centres[index][step]; }
unsigned test_loading(void) { return tm_project_loading; }
'''


class State(ctypes.Structure):
    _fields_ = [('high', ctypes.c_uint32), ('low', ctypes.c_uint32), ('rng', ctypes.c_uint32),
                ('seeded', ctypes.c_uint8), ('phase', ctypes.c_uint8), ('length', ctypes.c_uint8), ('reserved', ctypes.c_uint8)]


def section(text, start, end):
    """The source from `start` up to `end`, each found exactly once."""
    for mark in (start, end):
        assert not mark or text.count(mark) == 1, f'turing.c: {mark!r} is not there once'
    return text[text.index(start) if start else 0:text.index(end)]


@unittest.skipUnless(shutil.which('cc'), 'no host C compiler')
class Host(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        text = (HERE / 'turing.c').read_text()
        source = (section(text, '', '/* ---- generator Part storage').replace('#include "modwerk_events.h"', '')
                  + STUBS + section(text, '/* ---- project comments', '/* The base restores packages after') + DRIVER)
        folder = tempfile.TemporaryDirectory(prefix='msr-host-')
        cls.addClassCleanup(folder.cleanup)
        c, lib = Path(folder.name) / 'host.c', Path(folder.name) / 'host.so'
        c.write_text(source)
        subprocess.run(['cc', '-std=c11', '-O2', '-w', '-shared', '-fPIC', '-I' + str(HERE), str(c), '-o', str(lib)], check=True)
        cls.lib = ctypes.CDLL(str(lib))
        cls.lib.test_save.restype = ctypes.c_char_p
        cls.lib.tm_step.argtypes = [ctypes.POINTER(State), *[ctypes.c_uint] * 4]
        cls.lib.test_seed.argtypes = [ctypes.c_uint32]
        cls.lib.tm_project_line.argtypes = [ctypes.c_char_p, ctypes.c_int32]
        cls.lib.tm_project_key.argtypes = [ctypes.c_char_p]

    def setUp(self):
        self.lib.tm_project_begin()

    def load(self, *lines, parse_only=0):
        for line in lines:
            self.lib.tm_project_line(line.encode(), parse_only)

    def save(self):
        return self.lib.test_save().decode().split('\r\n')[:-1]

    def test_register_follows_the_model(self):
        for seed in (0, 1, 0x13572468, 0xffffffff):
            self.lib.test_seed(seed)
            for track, salt in ((0, 0), (3, 17), (7, 255)):
                for length in range(2, 65):
                    for lock in (0, 25, 64, 95, 96, 127):
                        state, want = State(), model.Model(seed, track, salt)
                        for step in range(2 * length):
                            got = self.lib.tm_step(ctypes.byref(state), lock, length, track, salt)
                            self.assertEqual((got, state.high << 32 | state.low, state.rng),
                                             (want.clock(lock, length), want.bits, want.rng), (seed, track, length, lock, step))

    def test_turning_the_knobs_mid_pass_follows_the_model(self):
        """Each evaluation uses the next slot modulo the latest LEN, even when mutating."""
        self.lib.test_seed(7)
        turns, state, want = random.Random(31), State(), model.Model(7, 2, 5)
        for turn in range(2000):
            lock, length = turns.choice((0, 30, 64, 90, 102, 127)), turns.randint(2, 64)
            for step in range(turns.randint(1, 9)):
                got = self.lib.tm_step(ctypes.byref(state), lock, length, 2, 5)
                self.assertEqual((got, state.high << 32 | state.low, state.phase), (want.clock(lock, length), want.bits, want.phase),
                                 (turn, step, lock, length))

    def test_locked_length_changes_keep_the_phrase(self):
        """#31: LEN only chooses how much of a locked register loops; 2 -> 16 -> 2 plays the same two notes."""
        self.lib.test_seed(0x13572468)
        for lock in (96, 102, 127):
            state = State()
            phrase = lambda n: [self.lib.tm_step(ctypes.byref(state), lock, n, 0, 0) for _ in range(n)]
            longest = phrase(64)
            for length in (2, 16, 2, 3, 4, 7, 8, 33, 64, 5):
                self.assertEqual(phrase(length), longest[:length], (lock, length))
            # LOCK 102 jumps named on the hardware sheet, including 16 -> 3 -> 16.
            self.assertEqual(phrase(16), longest[:16], (lock, 16))
            self.assertEqual(phrase(3), longest[:3], (lock, 3))
            self.assertEqual(phrase(16), longest[:16], (lock, '16-after-3'))

    def test_live_length_edits_keep_or_wrap_the_next_slot(self):
        bits = 0xeaedd2ac06a0c080
        prefix = [model.step_value(bits, i) for i in range(64)]
        for old, index, length, start in ((8, 5, 16, 5), (8, 5, 32, 5), (16, 5, 8, 5),
                                          (16, 13, 8, 5), (16, 8, 8, 0), (64, 60, 3, 0),
                                          (64, 62, 3, 2), (0, 5, 8, 0)):
            with self.subTest(old=old, index=index, length=length):
                state = State(bits >> 32, bits & model.M32, 1, 1, index, old)
                actual = []
                for i in range(2 * length):
                    actual.append(self.lib.tm_step(ctypes.byref(state), 127, length, 0, 0))
                    self.assertEqual(state.phase, (start + i + 1) % length)
                    self.assertEqual(state.high << 32 | state.low, bits)
                self.assertEqual(actual, (prefix[start:length] + prefix[:start]) * 2)
                self.assertEqual(model.minimal_period(actual, settle=0), length)

    def test_growing_one_slot_per_step_never_replays_the_opening(self):
        bits = 0xeaedd2ac06a0c080
        state = State(bits >> 32, bits & model.M32, 1, 1)
        for index, length in enumerate([8] * 5 + list(range(9, 17)) + [16] * 3):
            self.assertEqual(state.phase, index)
            value = self.lib.tm_step(ctypes.byref(state), 127, length, 0, 0)
            self.assertEqual(value, model.step_value(bits, index))
        self.assertEqual(state.phase, 0)  # first natural wrap at 16

    def test_short_locked_note_period_and_prefix(self):
        """#64: count sounding pitches, including LEN 6 and the transition to bit masks at 8."""
        # Pick an anchor whose projected pitches have no shorter period.
        state = State(0xeaedd2ac, 0x06a0c080, 0x13572469, 1)
        prefix = [48, 47, 55, 56, 48, 43, 52, 58]
        step = 0
        for length, combined_period in enumerate((4, 12, 4, 20, 12, 28, 8), start=2):
            with self.subTest(length=length):
                notes, shifted = [], []
                # The four-step NOTE pattern follows the grid independently.
                start = state.phase
                for _ in range(2 * combined_period + 1):
                    value = self.lib.tm_step(ctypes.byref(state), 127, length, 0, 0)
                    self.assertTrue(self.lib.tm_gate(value, 127))
                    notes.append(self.lib.tm_turing_note(48, value, 64))
                    # Same slot, but add the independent four-step movement from #64.
                    centre = (48, 55, 46, 56)[step % 4]
                    shifted.append(self.lib.tm_turing_note(centre, value, 64))
                    step += 1
                self.assertEqual(model.minimal_period(shifted, settle=0), combined_period, shifted)
                self.assertEqual(model.minimal_period(notes, settle=0), length, notes)
                self.assertEqual(notes[:length], prefix[start:length] + prefix[:start])
                self.assertEqual((state.high, state.low), (0xeaedd2ac, 0x06a0c080))

    def test_unlocked_pitch_spread_keeps_the_legacy_distribution(self):
        """PR #45: flip_chance equality is not enough; unlocked slots must still reach a comparable pitch spread."""
        self.lib.tm_turing_note.argtypes = [ctypes.c_uint] * 3
        self.lib.tm_turing_note.restype = ctypes.c_int
        seed = 0x0dd5eed1
        self.lib.test_seed(seed)
        for length in (2, 7, 8, 16, 32, 64):
            for lock in (0, 25, 64):
                with self.subTest(length=length, lock=lock):
                    state = State()
                    historical = model.LegacyModel(seed, 0)
                    actual = [set() for _ in range(length)]
                    legacy = [set() for _ in range(length)]
                    # 1,000 passes matches test_port.py: LOCK 25 needs the longer
                    # run, because the fixed windows decorrelate more slowly.
                    for i in range(1000 * length):
                        value = self.lib.tm_step(ctypes.byref(state), lock, length, 0, 0)
                        actual[i % length].add(self.lib.tm_turing_note(48, value, 64))
                        legacy[i % length].add(historical.note(lock, length))
                    sizes, old_sizes = list(map(len, actual)), list(map(len, legacy))
                    print(f'LEN {length} LOCK {lock} pitch spread (min/mean/max): '
                          f'{min(sizes)}/{sum(sizes)/length:.1f}/{max(sizes)}; '
                          f'legacy {min(old_sizes)}/{sum(old_sizes)/length:.1f}/{max(old_sizes)}')
                    self.assertGreaterEqual(min(sizes), 18, (length, lock, sizes))
                    self.assertGreaterEqual(sum(sizes), 0.85 * sum(old_sizes),
                                            (length, lock, sizes, old_sizes))

    def test_note_range_density_and_lock_curves(self):
        for scale in range(128):
            self.assertEqual(self.lib.tm_span(scale), model.span(scale))
            for value in range(0, 256, 5):
                for centre in (0, 48, 127):
                    note = self.lib.tm_turing_note(centre, value, scale)
                    self.assertEqual(note, model.turing_note(centre, value, scale))
                    self.assertTrue(0 <= note <= 127)
        for density in range(128):
            notes = [bool(self.lib.tm_gate(value, density)) for value in range(256)]
            self.assertEqual(notes, [model.gate(value, density) for value in range(256)])
            self.assertEqual(sum(notes), 256 if density == 127 else 2 * density)
        for length in range(2, 65):
            for lock in range(128):
                self.assertEqual(self.lib.tm_flip_chance(lock, length), model.flip_chance(lock, length))

    def test_saved_lines_load_back_the_same(self):
        self.load('#SHREG_S2=1', '#SHREG_B1_P1_T1=1,64,16,64,64,4660,22136,48879,1',
                  '#SHREG_B16_P16_T8=0,64,16,64,64,65535,65535,65535,65535')
        for step in range(64):
            self.lib.test_centre(2047, step, 128 if step % 2 else 1)  # notes 127 and 0
        first = self.save()
        self.assertEqual(len(first), 4)
        self.assertTrue(all(line.startswith('#SHREG_') for line in first), first)
        self.assertLess(max(map(len, first)), 159, 'tm_modules_ready reads lines into 160 bytes')
        self.lib.tm_project_begin()
        self.assertEqual(self.save(), [])
        self.load(*first)
        self.assertEqual(self.save(), first)
        self.assertEqual([self.lib.test_centre_at(2047, s) for s in range(2)], [1, 128])

    def test_old_key_loads_and_saves_under_the_new_one(self):
        rest = ['S2=1', 'WB1_P2_T3=' + '3d' * 64, 'B1_P2_T3=1,64,16,64,64,1,2,3,4']
        self.load(*('#TURING_' + line for line in rest))
        self.assertEqual(self.save(), ['#SHREG_' + line for line in rest])

    def test_a_checking_parse_changes_nothing(self):
        self.load('#SHREG_S2=1', '#SHREG_B1_P1_T1=1,127,8,1,2,3,4,5,6', '#SHREG_WB1_P1_T1=' + '01' * 64, '#TURING_T3=1,30,12',
                  parse_only=1)
        self.assertEqual(self.save(), [])

    def test_malformed_lines_are_ignored(self):
        cells = ('B0_P1_T1=1,64,16,64,64', 'B17_P1_T1=1,64,16,64,64', 'B1_P17_T1=1,64,16,64,64', 'B1_P1_T9=1,64,16,64,64',
                 'B1_P1_T1=2,64,16,64,64', 'B1_P1_T1=1,128,16,64,64', 'B1_P1_T1=1,64,1,64,64', 'B1_P1_T1=1,64,65,64,64',
                 'B1_P1_T1=1,64,16,64,64,65536,0,0,0', 'B1_P1_T1=1,64,16,64,64,1,2', 'B1_P1_T1=1,64,16,64,64x', 'B1_P1_T1=',
                 'B1_P1_T1=1,64,16,64,64,1,2,3,4,5', 'B1P1T1=1,64,16,64,64', 'S2=10', 'S2=0', 'T9=1,64,16', 'FIRST=1', '')
        centres = ('WB1_P1_T1=' + '01' * 63, 'WB1_P1_T1=' + '01' * 65, 'WB1_P1_T1=' + '81' * 64, 'WB1_P1_T1=' + '0g' * 64,
                   'WB1_P1_T9=' + '01' * 64)
        for key in ('#SHREG_', '#TURING_'):
            for rest in cells + centres:
                with self.subTest(line=key + rest):
                    self.lib.tm_project_begin()
                    self.load(key + rest)
                    self.assertEqual(self.save(), [])

    def test_only_its_own_lines_are_claimed(self):
        for line, own in ((b'#SHREG_S2=1', 1), (b'#TURING_S2=1', 1), (b'#SHREG', 0), (b'#SEQUENCER_SCALE=1', 0),
                          (b'#TRIG_MODES=00000000', 0), (b'SHREG_S2=1', 0), (b'', 0)):
            self.assertEqual(self.lib.tm_project_key(line), own, line)

    def test_defaults_inside_a_load_keep_it_loading(self):
        self.assertEqual(self.lib.test_loading(), 1)     # setUp began one
        self.lib.tm_project_defaults()
        self.assertEqual(self.lib.test_loading(), 1)
        self.lib.tm_project_loaded(-1)                    # a failed load must not leave every track OFF
        self.assertEqual(self.lib.test_loading(), 0)
        self.lib.tm_project_defaults()
        self.assertEqual(self.lib.test_loading(), 0)


if __name__ == '__main__':
    unittest.main()
