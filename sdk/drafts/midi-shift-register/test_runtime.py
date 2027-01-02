#!/usr/bin/env python3
"""Execute linked package code: ownership, WRITE commit, load races and quantizer.

No firmware, physical instrument, or former battery table access. Stock edit
notification and formatting are bounded C-ABI stubs; the module is unmodified.
"""
import importlib.util
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p/'sdk/runtime/loader/build.py').is_file())
AVAILABLE = importlib.util.find_spec('unicorn') and shutil.which('m68k-elf-as')
BANK, PART, PATTERN_SIZE = 0x400e21e0, 0x400e21e0+0x8ed80, 36568

@unittest.skipUnless(AVAILABLE, 'Unicorn/ColdFire binutils unavailable')
class Runtime(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from unicorn import Uc, UC_ARCH_M68K, UC_MODE_BIG_ENDIAN, UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, m68k_const
        cls.api = Uc, UC_ARCH_M68K, UC_MODE_BIG_ENDIAN, UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, m68k_const
        spec=importlib.util.spec_from_file_location('turing_runtime_builder',ROOT/'sdk/runtime/loader/build.py')
        builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)
        with tempfile.TemporaryDirectory(prefix='turing-runtime-') as folder:
            work=Path(folder);objects=[]
            for i,source in enumerate((HERE/'turing.s',ROOT/'sdk/machines/octatrack/modwerk_scale.s')):
                obj=work/f'{i}.o';subprocess.run(['m68k-elf-as','-mcpu=54455','--defsym','MODWERK_EVENTS=1',str(source),'-o',str(obj)],check=True);objects.append(obj)
            cls.image,cls.symbols,cls.bss,_=builder.link_units(objects,'m68k-elf-',0x48000000,work,anywhere=True)

    def setUp(self):
        Uc,arch,mode,code,read,write,self.m=self.api
        self.uc=Uc(arch,mode);self.uc.ctl_set_cpu_model(self.m.UC_CPU_M68K_CFV4E)
        for at,size in ((0x40000000,0x1000000),(0x46000000,0x1000000),(0x48000000,0x100000),
                        (0x10000000,0x100000),(0x80000000,0x10000),(0x70000000,0x10000),(0xfc000000,0x100000)):
            self.uc.mem_map(at,size)
        self.uc.mem_write(0x48000000,self.image)
        self.calls={};self.lines=[];self.count=0
        for at in (0x40027e00,0x4004d948,0x4005a2b8,0x400000f0,0x40000100,0x40000110):self.uc.mem_write(at,b'\x4e\x75')
        # tm_stock_eval's displaced 40-byte frame, then the stock return.
        self.uc.mem_write(0x4009cf54,b'\x4f\xef\x00\x28\x4e\x75')
        def forbidden(*args):raise AssertionError('candidate accessed the forbidden former battery table')
        self.uc.hook_add(read|write,forbidden,begin=0x100f9000,end=0x100fefff)
        def trace(uc,at,size,user):
            self.count+=1
            if at in (0x40027e00,0x4004d948,0x4005a2b8):self.calls[at]=self.calls.get(at,0)+1
            if at in (0x400000f0,0x40000100,0x40000110):
                sp=uc.reg_read(self.m.UC_M68K_REG_A7)
                args=struct.unpack('>16I',uc.mem_read(sp+4,64))
                if at==0x400000f0:
                    fmt=self.text(args[1]);text=fmt%args[2:2+fmt.count('%d')]
                    uc.mem_write(args[0],text.encode()+b'\0');result=len(text)
                elif at==0x40000100:result=len(self.text(args[0]))
                else:self.lines.append(bytes(uc.mem_read(args[1],args[2])));result=args[2]
                uc.reg_write(self.m.UC_M68K_REG_D0,result)
        self.uc.hook_add(code,trace)
        self.put(0x46c82456,BANK);self.uc.mem_write(0x100b14cf,b'\0')
        self.putsym('tm_migration_ready',1)
        self.uc.mem_write(self.symbols['tm_globals'],struct.pack('>I4B',0x13572468,1,1,0,0))
        self.select()
        self.cell()

    def put(self,at,value):self.uc.mem_write(at,struct.pack('>I',value&0xffffffff))
    def get(self,at):return int.from_bytes(self.uc.mem_read(at,4),'big')
    def putsym(self,name,value):self.put(self.symbols[name],value)
    def text(self,at):
        data=bytearray()
        while True:
            c=self.uc.mem_read(at+len(data),1)[0]
            if not c:return data.decode()
            data.append(c)
    def select(self,part=0,lock=127,length=16,scale=64,density=127):
        at=PART+6322*part
        self.uc.mem_write(at+0x1822,b'M\x2a')
        self.uc.mem_write(at+0x1832,bytes((v-64)&255 for v in (lock,length,scale,density,0,0,1,53)))
        self.uc.mem_write(at+0x3e2,b'\x30')
    def cell(self,track=0,on=True,length=16):
        self.uc.mem_write(self.symbols['tm_cells']+12*track,struct.pack('>4B2I',0x80 if on else 0,0x80|(length^16),0,63,0x12345678,0xbeef0001))
    def call(self,name,*args):
        self.uc.reg_write(self.m.UC_M68K_REG_SR,0x2000)
        self.uc.reg_write(self.m.UC_M68K_REG_A7,0x7000e000)
        self.uc.mem_write(0x7000e000,struct.pack('>'+('I'*(len(args)+1)),0x7000fff0,*(v&0xffffffff for v in args)))
        before=self.count
        self.uc.emu_start(self.symbols[name],0x7000fff0,count=4000000)
        self.assertEqual(self.uc.reg_read(self.m.UC_M68K_REG_PC),0x7000fff0,name)
        return self.uc.reg_read(self.m.UC_M68K_REG_D0),self.count-before

    def test_locked_len_prefix_and_storage(self):
        pointer = 0x70003000
        register = bytes.fromhex("12345678beef0001")
        for lock in (127, 102):
            self.uc.mem_write(pointer, register + struct.pack(">IB3x", 0x13572469, 1))
            def phrase(length):
                values = []
                for _ in range(length):
                    values.append(self.call("tm_step", pointer, lock, length, 0, 0)[0])
                    self.assertEqual(bytes(self.uc.mem_read(pointer, 8)), register,
                                     (lock, length, "register changed"))
                return values
            expected = phrase(16)
            phase = 0
            for length in [2, *range(3, 17), *range(15, 1, -1), 7, 2, 16, 3, 16]:
                phase %= length
                cycle = expected[phase:length] + expected[:phase]
                self.assertEqual(phrase(length), cycle)
                self.assertEqual(phrase(length), cycle)
                # Change length from a partial pass, including multiple wraps.
                self.assertEqual(self.call("tm_step", pointer, lock, length, 0, 0)[0], cycle[0])
                phase = (phase + 1) % length

    def test_locked_len_part_knob_and_sequencer_path(self):
        import verify as model
        self.uc.mem_write(BANK+0x8e53,b'\x40')
        anchor=0x12345678beef0001
        for lock in (127,102):
            self.select(lock=lock,length=2,scale=127)
            self.cell(length=2)
            self.uc.mem_write(self.symbols['tm_live'],bytes(16))
            expected=model.Model(0,0,state=(anchor,0x13572469),steps=64)
            seqstep=0
            previous=2
            for length in [2,16,2,*range(3,17),*range(15,1,-1),7,2,16,3,16]:
                self.call('tm_knob',2,length-previous)
                previous=length
                self.assertEqual((self.uc.mem_read(PART+0x1833,1)[0]+64)&127,length)
                for _ in range(length+1):  # edit at a nonzero phase
                    self.assertEqual(self.call('tm_eval',0,0,0,seqstep,0)[0],1)
                    note=self.uc.mem_read(0x46c78960,1)[0]
                    want=expected.note(lock,length,48,127)
                    self.assertEqual(note,want,(lock,length,seqstep))
                    self.assertEqual(self.uc.mem_read(self.symbols['tm_live'],8),anchor.to_bytes(8,'big'))
                    self.assertEqual(self.uc.mem_read(self.symbols['tm_cells']+4,8),anchor.to_bytes(8,'big'))
                    seqstep=(seqstep+1)%64
            # WRITE after editing LEN, before the next evaluator, previews
            # the new prefix without changing live or saved register bytes.
            self.call('tm_knob',2,2-previous)
            live=bytes(self.uc.mem_read(self.symbols['tm_live'],16))
            self.assertEqual(self.call('tm_write_track',0)[0],1)
            self.assertEqual(self.uc.mem_read(self.symbols['tm_live'],16),live)
            self.assertEqual(self.uc.mem_read(self.symbols['tm_cells']+4,8),anchor.to_bytes(8,'big'))

    def test_write_and_next_step_use_only_the_final_length(self):
        import verify as model
        self.uc.mem_write(BANK+0x8e53, b'\x10')
        self.uc.mem_write(BANK+0x4900, b'\xff' * (16 * 32))
        self.uc.mem_write(self.symbols['tm_globals']+6, b'\x01')  # playing
        live = self.symbols['tm_live']
        for step in range(13):
            self.call('tm_eval', 0, 0, 0, step, 0)
        before = bytes(self.uc.mem_read(live, 16))
        self.assertEqual(before[12:14], bytes((13, 16)))
        # Folding on every knob turn would give 13 % 3 == 1, not 13 % 8 == 5.
        for delta in (-13, 5):
            self.call('tm_knob', 2, delta)
        self.assertEqual(self.call('tm_write_track', 0)[0], 1)
        self.assertEqual(self.uc.mem_read(live, 16), before)
        for i in range(16):
            step = (13 + i) % 16
            value = model.step_value(0x12345678beef0001, (5 + i) % 8)
            written = self.uc.mem_read(BANK+0x4900+32*step, 1)[0]
            self.assertEqual(written, model.turing_note(48, value, 64))
            self.call('tm_eval', 0, 0, 0, step, 0)
            self.assertEqual(self.uc.mem_read(0x46c78960, 1)[0], written)
            self.assertEqual(self.uc.mem_read(live+12, 1)[0], (6 + i) % 8)
        self.assertEqual(self.uc.mem_read(self.symbols['tm_cells']+4, 8), before[:8])

    def test_pattern_wrap_stores_bits_but_stopped_length_edit_starts_at_anchor(self):
        import verify as model
        self.select(lock=64, length=7)
        self.uc.mem_write(BANK+0x8e53, b'\x10')
        live = self.symbols['tm_live']
        anchor = self.symbols['tm_cells'] + 4
        for step in range(16):
            self.call('tm_eval', 0, 0, 0, step, 0)
        bits = bytes(self.uc.mem_read(live, 8))
        self.assertNotEqual(bits, self.uc.mem_read(anchor, 8))
        self.assertEqual(self.uc.mem_read(live+12, 1)[0], 2)
        self.call('tm_knob', 1, 38)  # LOCK 102
        self.call('tm_knob', 2, 9)   # 7 → 16 just before pattern step zero
        self.call('tm_eval', 0, 0, 0, 0, 0)
        self.assertEqual(self.uc.mem_read(anchor, 8), bits)
        self.assertEqual(self.uc.mem_read(live+12, 1)[0], 3)
        self.call('tm_eval', 0, 0, 0, 0, -1)  # STOP look-ahead
        self.call('tm_knob', 2, -14)
        self.call('tm_play')
        self.assertEqual(self.uc.mem_read(live+12, 2), bytes((1, 2)))
        self.assertEqual(self.uc.mem_read(live, 8), bits)
        self.assertEqual(self.call('tm_write_track', 0)[0], 1)
        # PLAY evaluated slot zero. WRITE begins at pattern step 1 with slot 1.
        value = model.step_value(int.from_bytes(bits, 'big'), 1)
        self.assertEqual(self.uc.mem_read(BANK+0x4900+32, 1)[0], model.turing_note(48, value, 64))

    def test_scale_knob_quantizes_the_next_note_without_moving_phase(self):
        self.uc.mem_write(BANK+0x8e53, b'\x10')
        self.select(length=8, scale=0)  # SCAL 0 isolates the SCALE change
        self.uc.mem_write(PART+0x3e2, b'\x40')  # E, in C major but outside C minor
        live = self.symbols['tm_live']
        for step in range(5):
            self.call('tm_eval', 0, 0, 0, step, 0)
        for step, pitch in ((5, 64), (6, 63)):
            before = bytes(self.uc.mem_read(live, 16))
            self.call('tm_generator_knob', 2, 0, 1, 1)  # page two, OFF → MAJ → MIN
            self.assertEqual(self.uc.mem_read(live, 16), before)
            self.call('tm_eval', 0, 0, 0, step, 0)
            self.assertEqual(self.uc.mem_read(live+12, 1)[0], step + 1)
            self.assertEqual(self.uc.mem_read(0x46c78960, 1)[0], 64)
            self.assertEqual(self.call('tm_note_key', 0, 0x46c78960)[0], 1)
            self.assertEqual(self.uc.mem_read(0x46c78960, 1)[0], pitch)

    def test_unlocked_mutations_touch_only_the_evaluated_slot(self):
        import verify as model
        pointer=0x70003000
        initial=0x12345678beef0001
        self.uc.mem_write(pointer,initial.to_bytes(8,'big')+struct.pack('>IB3x',0x13572469,1))
        expected=model.Model(0,0,state=(initial,0x13572469))
        for length in (2,7,16,3,64):
            for _ in range(2*length+1):
                before=expected.bits
                slot=expected.phase % length
                want=expected.clock(64,length)
                self.assertEqual(self.call('tm_step',pointer,64,length,0,0)[0],want)
                got=int.from_bytes(self.uc.mem_read(pointer,8),'big')
                self.assertEqual(got,expected.bits)
                bit = model.slot_bit(slot)
                allowed = ((255 << bit) | (255 >> (64 - bit))) & model.M64
                changed = got ^ before
                self.assertEqual(changed & ~allowed, 0)
                if length > 7:
                    self.assertLessEqual(changed.bit_count(), 1)

    def test_unlocked_pitch_spread_per_slot(self):
        """Actual linked values must change musically, not just gate rests."""
        import verify as model
        pointer = 0x70003000
        seed = 0x0dd5eed1
        bits, rng = model.seed_bits(seed, 0), model.seed_rng(seed, 0)
        for length in (2, 7, 8, 16, 32, 64):
            for lock in (0, 64):
                with self.subTest(length=length, lock=lock):
                    self.uc.mem_write(pointer, bits.to_bytes(8, 'big') + struct.pack('>IB3x', rng, 1))
                    historical = model.LegacyModel(seed, 0)
                    actual = [set() for _ in range(length)]
                    legacy = [set() for _ in range(length)]
                    for i in range(200 * length):
                        value = self.call('tm_step', pointer, lock, length, 0, 0)[0]
                        actual[i % length].add(model.turing_note(48, value, 64))
                        legacy[i % length].add(historical.note(lock, length))
                    sizes = list(map(len, actual))
                    old_sizes = list(map(len, legacy))
                    print(f'LEN {length} LOCK {lock} pitch spread (min/mean/max): '
                          f'{min(sizes)}/{sum(sizes)/length:.1f}/{max(sizes)}; '
                          f'legacy {min(old_sizes)}/{sum(old_sizes)/length:.1f}/{max(old_sizes)}')
                    self.assertGreaterEqual(min(sizes), 12, (length, lock, sizes))
                    self.assertGreaterEqual(sum(sizes), 0.7 * sum(old_sizes),
                                            (length, lock, sizes, old_sizes))

    def test_foreign_generator_ids_are_not_owned(self):
        for foreign in (1, 86):
            self.uc.mem_write(PART+0x1822,bytes((ord('M'),foreign)))
            self.cell(on=True)
            self.call('tm_eval',0,0,0,0,0)
            self.assertEqual(self.call('tm_fired',0)[0],0)
            self.assertEqual(bytes(self.uc.mem_read(PART+0x1822,2)),bytes((ord('M'),foreign)))

    def test_akl_b_locrian_cannot_claim_a_non_turing_chord(self):
        self.cell(on=False)
        self.uc.mem_write(0x46c7a01e,b'\x54\xff')
        self.call('tm_eval',0,0,0,0,0)
        self.assertEqual(self.call('tm_fired',0)[0],0)
        self.uc.mem_write(PART+0x1822,b'\0\0');self.cell(on=True)
        self.assertEqual(self.call('tm_fired',0)[0],0)
        # Execute the actual chord detour, stopping at its stock continuation.
        self.uc.reg_write(self.m.UC_M68K_REG_A6,0x70004000)
        self.uc.reg_write(self.m.UC_M68K_REG_D7,0)
        self.uc.reg_write(self.m.UC_M68K_REG_A7,0x7000e000)
        self.uc.mem_write(0x70003ffc,bytes((48,55,60,64)))
        self.uc.emu_start(self.symbols['tm_chord_hook'],0x4009fa30,count=4000)
        self.assertEqual(self.uc.mem_read(0x70003ffc,4),bytes((48,55,60,64)))

    def test_queued_turing_ownership_survives_a_pattern_or_part_change(self):
        # Last ON step is already scheduled when the next OFF pattern/Part
        # becomes current. It must still suppress the stock chord notes.
        self.call('tm_eval',0,0,0,15,0)
        self.uc.mem_write(0x800065be,b'\x01')
        self.uc.mem_write(PART+0x1822,b'\0\0')
        self.assertEqual(self.call('tm_fired',0)[0],1)
        # Evaluating the next stock step retires that ownership, even if AKL
        # supplies the formerly colliding B-Locrian KEY byte.
        self.call('tm_eval',0,0,1,0,0)
        self.uc.mem_write(0x46c7a01e,b'\x54\xff')
        self.assertEqual(self.call('tm_fired',0)[0],0)
        self.uc.mem_write(self.symbols['tm_scheduled'],b'\x01')
        self.call('tm_eval',0,0,1,0,-1)
        self.assertEqual(self.call('tm_fired',0)[0],0)

    def test_write_preserves_akl_and_commits_mirror_dirty_and_index(self):
        locks=BANK+0x4900
        for step in range(64):
            self.uc.mem_write(locks+32*step,b'\xff'*30+b'\x54\x3f')
            self.uc.mem_write(0x46c7d2e4+step,b'\x80')
        self.put(BANK+0x8e53-3,0)  # separate length byte below
        self.uc.mem_write(BANK+0x8e53,b'\x10')
        result,cost=self.call('tm_write_track',0);self.assertEqual(result,1)
        for step in range(16):
            record=bytes(self.uc.mem_read(locks+32*step,32))
            self.assertEqual(record[30:],b'\x54\x3f')
            for field in (0,3,4,5):self.assertEqual(self.uc.mem_read(0x1001614e+0x4900+32*step+field,1),record[field:field+1])
            self.assertEqual(self.uc.mem_read(0x46c7d2e4+step,1),b'\x81')
        self.assertEqual(self.get(BANK+0x9b332),1);self.assertEqual(self.get(0x100f8598),1)
        self.assertEqual(self.calls[0x40027e00],1)
        self.assertEqual(self.uc.mem_read(BANK+0x48d0,16),self.uc.mem_read(0x1001614e+0x48d0,16))
        print('Linked WRITE instructions:',cost,'(16 steps; firmware cost not included)')

    def test_legacy_write_centres_are_read_only_and_distinct_from_akl(self):
        locks=BANK+0x4900
        self.uc.mem_write(BANK+0x8e53,b'\x10')
        for marker,centre in ((0x54,60),(0x57,48)):
            self.uc.mem_write(self.symbols['tm_written_centres'],bytes(64))
            self.uc.mem_write(locks,b'\x3c'+b'\xff'*29+bytes((marker,48)))
            self.put(BANK+0x48d4,1)
            self.call('tm_write_track',0)
            self.assertEqual(self.uc.mem_read(locks+30,2),bytes((marker,48)))
            self.assertEqual(self.uc.mem_read(self.symbols['tm_written_centres'],1)[0],centre+1)

    def test_owned_write_centres_round_trip_without_pattern_markers(self):
        values=bytes([49]*16+[0]*48)
        self.uc.mem_write(self.symbols['tm_written_centres'],values)
        self.call('tm_project_write',0x400000f0,0x40000100,0x40000110,0x70001000,1)
        line=next(x for x in self.lines if x.startswith(b'#SHREG_WB'))
        self.call('tm_project_begin')
        self.assertEqual(self.uc.mem_read(self.symbols['tm_written_centres'],64),bytes(64))
        self.uc.mem_write(0x70001000,line+b'\0');self.call('tm_project_line',0x70001000,0)
        self.assertEqual(self.uc.mem_read(self.symbols['tm_written_centres'],64),values)
        self.call('tm_project_loaded',0)

    def test_begin_never_exposes_defaults_as_a_completed_load_and_failure_unlatches(self):
        writes=[]
        def during(uc,access,at,size,value,user):
            writes.append(at)
            self.assertEqual(self.get(self.symbols['tm_project_loading']),1)
            self.assertEqual(self.get(self.symbols['tm_migration_ready']),0)
        h=self.uc.hook_add(self.api[5],during,begin=self.symbols['tm_cells'],end=self.symbols['tm_cells']+24575)
        self.call('tm_project_begin');self.uc.hook_del(h);self.assertTrue(writes)
        self.call('tm_project_defaults')
        self.assertEqual(self.get(self.symbols['tm_project_loading']),1)
        self.call('tm_project_loaded',-1)
        self.assertEqual(self.get(self.symbols['tm_project_loading']),0)
        self.assertEqual(self.get(self.symbols['tm_install_read_done']),0)

    def test_load_generation_prevents_old_migration_committing_s2(self):
        self.uc.mem_write(PART+0x1822,b'\0\0');self.putsym('tm_migration_ready',0)
        injected=[]
        def preempt(uc,at,size,user):
            if not injected and self.uc.mem_read(PART+0x1822,2)==b'M\x2a' and (uc.reg_read(self.m.UC_M68K_REG_SR)&0x700)<0x200:
                self.putsym('tm_project_loading',1);self.putsym('tm_load_generation',1);injected.append(True)
        h=self.uc.hook_add(self.api[3],preempt)
        self.call('tm_generator_tick');self.uc.hook_del(h)
        self.assertTrue(injected)
        self.assertEqual(self.get(self.symbols['tm_migration_ready']),0)
        self.assertEqual(self.uc.mem_read(self.symbols['tm_settings']+20,1)[0]&4,0)

    def test_window_blocks_write_press_and_release(self):
        self.uc.mem_write(self.symbols['tm_ui'],b'\x01')
        self.put(0x80000012,1);self.put(0x460d1684,2)
        self.put(0x400bcd14,0x70002000);self.put(0x70002008,1)
        self.call('tm_push',0x38,1);self.call('tm_push',0x38,0)
        self.assertEqual(self.get(self.symbols['tm_ui']+24),0)
        self.assertNotIn(0x4005a2b8,self.calls)

    def test_lcd_overlay_blocks_both_write_edges_without_a_setup_window(self):
        self.select();self.cell()
        self.uc.mem_write(self.symbols['tm_ui'],b'\x01')
        self.put(0x80000012,1);self.put(0x460d1684,2)
        for i in range(5):
            flags = 0x46c7d34c + 56*i + 32
            self.put(flags,0x20)
            self.call('tm_push',0x38,1)
            self.assertEqual(self.uc.mem_read(self.symbols['tm_ui']+3,1),b'\0')
            self.call('tm_push',0x38,0)
            self.put(flags,0)
            # It may have been armed before the covering menu appeared.
            self.uc.mem_write(self.symbols['tm_ui']+3,b'\x01')
            self.put(flags,0x20)
            self.call('tm_push',0x38,0)
            self.put(flags,0)
        self.assertEqual(self.get(self.symbols['tm_ui']+24),0)
        self.assertNotIn(0x40027e00,self.calls)
        self.assertNotIn(0x4005a2b8,self.calls)

    def test_cued_part_edit_reads_and_writes_displayed_part(self):
        self.select(part=0,lock=10);self.select(part=1,lock=90)
        self.uc.mem_write(0x100b14cf,b'\x01')
        self.call('tm_knob',1,1)
        self.assertEqual((self.uc.mem_read(PART+0x1832,1)[0]+64)&127,10)
        self.assertEqual((self.uc.mem_read(PART+6322+0x1832,1)[0]+64)&127,91)
        self.assertEqual(self.calls.get(0x40027e00),1)

    def test_worst_catch_up_instruction_counts_for_all_eight_tracks(self):
        maxima=[]
        self.uc.mem_write(BANK+0x8e53,b'\x40')
        for length in range(2,8):
            counts=[]
            for track in range(8):
                self.select_track(track,length)
                self.cell(track=track,length=length)
                self.uc.mem_write(self.symbols['tm_live']+16*track,bytes(16))
                handled,cost=self.call('tm_eval',track,0,0,63,1)
                self.assertEqual(handled,1)
                counts.append(cost)
            maxima.append(max(counts))
            print('Linked catch-up LEN',length,'eight-track instructions',sum(counts),'maximum per track',max(counts))
        self.assertEqual(len(maxima),6)

    def select_track(self,track,length):
        self.uc.mem_write(PART+0x1822+2*track,b'M\x2a')
        self.uc.mem_write(PART+0x1832+16*track,bytes((v-64)&255 for v in (64,length,127,64,0,0,1,53)))

    # ---- MODE lives in the Part (arp note 9, Part 0x1832 + 16 t + 8) ----
    def mode_byte(self,part=0,track=0):return PART+6322*part+0x1832+16*track+8
    def part_mode(self,part=0,track=0):return (self.uc.mem_read(self.mode_byte(part,track),1)[0]+64)&127
    def plays(self,pattern,part):
        self.uc.mem_write(BANK+PATTERN_SIZE*pattern+0x8e57,bytes((part,)))
    def on(self,pattern,step=1):
        return self.call('tm_eval',0,0,pattern,step,0)[0]
    def knob_mode(self,part,on):
        self.uc.mem_write(0x100b14cf,bytes((part,)))
        self.call('tm_knob',0,4 if on else -4)
    def part_block(self,part):
        at=PART+6322*part
        return at,bytes(self.uc.mem_read(at,6322))

    def two_parts(self):
        """A01 on Part 1, A02 on Part 2, T1 TURING in both; the old per-pattern MODE ON in both cells."""
        self.select(part=0);self.select(part=1)
        self.plays(0,0);self.plays(1,1)
        self.cell(on=True)
        self.uc.mem_write(self.symbols['tm_cells']+12*8,struct.pack('>4B2I',0x80,0x80,0,63,0x12345678,0xbeef0001))

    def test_mode_knob_writes_the_part_and_part_reload_restores_it(self):
        self.two_parts()
        self.knob_mode(0,True);self.knob_mode(1,False)
        self.assertEqual((self.part_mode(0),self.part_mode(1)),(1,0))
        self.assertEqual((self.on(0),self.on(1)),(1,0))
        cells=bytes(self.uc.mem_read(self.symbols['tm_cells'],24))
        at,saved=self.part_block(0)                       # FUNC+PART > SAVE on A01: stock copies the Part
        _,other=self.part_block(1)
        self.knob_mode(0,False)
        self.assertEqual((self.part_mode(0),self.on(0)),(0,0))
        self.uc.mem_write(at,saved)                       # FUNC+PART > RELOAD
        self.assertEqual((self.part_mode(0),self.on(0)),(1,1))
        self.assertEqual(self.part_block(1)[1],other)     # Part 2 untouched by Part 1's edits and reload
        self.assertEqual(self.on(1),0)
        self.assertEqual(bytes(self.uc.mem_read(self.symbols['tm_cells'],24)),cells)  # the knob leaves the cells

    def test_patterns_sharing_a_part_share_its_mode(self):
        self.two_parts();self.plays(1,0)
        self.knob_mode(0,False)
        self.assertEqual((self.on(0),self.on(1)),(0,0))
        self.knob_mode(0,True)
        self.assertEqual((self.on(0),self.on(1)),(1,1))

    def test_a_part_without_mode_keeps_each_patterns_own(self):
        """Parts from earlier builds (and the base's generator reset) hold 64 there: the cell's MODE applies."""
        self.two_parts();self.plays(1,0)
        self.uc.mem_write(self.symbols['tm_cells']+12*8,b'\0')   # A02's own MODE OFF
        self.assertEqual(self.part_mode(0),64)
        self.assertEqual((self.on(0),self.on(1)),(1,0))
        for stray in (2,63,127):                                  # not a MODE: the pattern's applies too
            self.uc.mem_write(self.mode_byte(0),bytes(((stray-64)&255,)))
            self.assertEqual((self.on(0),self.on(1)),(1,0),stray)

    def test_project_save_and_reload_keep_each_parts_mode(self):
        self.two_parts()
        self.knob_mode(0,True);self.knob_mode(1,False)            # A02's cell still says ON: the Part wins
        self.call('tm_project_write',0x400000f0,0x40000100,0x40000110,0x70001000,1)
        lines=list(self.lines);banks=[self.part_block(p) for p in (0,1)]
        self.assertTrue(any(x.startswith(b'#SHREG_B1_P2_T1=1,') for x in lines))  # the numbers are unchanged; only the key
        self.assertFalse(any(x.startswith(b'#TURING_') for x in lines))
        self.call('tm_project_begin')
        self.uc.mem_write(self.mode_byte(0),b'\0');self.uc.mem_write(self.mode_byte(1),b'\0')
        for at,block in banks:self.uc.mem_write(at,block)       # stock restores the banks, Parts with them
        for line in lines:
            self.uc.mem_write(0x70001000,line.rstrip(b'\r\n')+b'\0');self.call('tm_project_line',0x70001000,0)
        self.call('tm_project_loaded',0);self.call('tm_generator_tick')
        self.assertEqual(self.get(self.symbols['tm_migration_ready']),1)
        self.assertEqual((self.part_mode(0),self.part_mode(1)),(1,0))
        self.assertEqual((self.on(0),self.on(1)),(1,0))

    def test_old_project_lines_still_load_their_per_pattern_mode(self):
        self.uc.mem_write(PART+0x1822,b'\0\0');self.plays(1,0)
        self.call('tm_project_begin')
        for line in (b'#TURING_B1_P1_T1=1,100,8,64,64',b'#TURING_B1_P2_T1=0,64,16,64,64'):
            self.uc.mem_write(0x70001000,line+b'\0');self.call('tm_project_line',0x70001000,0)
        self.call('tm_project_loaded',0);self.call('tm_generator_tick')
        self.assertEqual(bytes(self.uc.mem_read(PART+0x1822,2)),b'M\x2a')    # migrated into Part 1
        self.assertEqual((self.uc.mem_read(PART+0x1832,1)[0]+64)&127,100)
        self.assertEqual(self.part_mode(0),64)                               # no MODE in the Part yet
        self.assertEqual((self.on(0),self.on(1)),(1,0))
        self.knob_mode(0,True)                                               # the first edit sets the Part's
        self.assertEqual((self.part_mode(0),self.on(0),self.on(1)),(1,1,1))

    def test_legacy_turing_lines_load_and_save_under_the_new_key(self):
        values=bytes([49]*16+[0]*48)
        self.uc.mem_write(self.symbols['tm_written_centres'],values)
        self.call('tm_project_write',0x400000f0,0x40000100,0x40000110,0x70001000,1)
        legacy=[b'#TURING_'+x[len(b'#SHREG_'):].rstrip(b'\r\n') for x in self.lines]
        self.assertTrue(legacy and all(x.startswith(b'#TURING_') for x in legacy))
        self.call('tm_project_begin')
        for line in (b'#TURING_S2=1',*legacy):
            self.uc.mem_write(0x70001000,line+b'\0');self.call('tm_project_line',0x70001000,0)
        self.call('tm_project_loaded',0)
        self.assertEqual(self.uc.mem_read(self.symbols['tm_written_centres'],64),values)
        self.lines=[];self.call('tm_project_write',0x400000f0,0x40000100,0x40000110,0x70001000,1)
        self.assertIn(b'#SHREG_S2=1\r\n',self.lines)
        self.assertTrue(all(x.startswith(b'#SHREG_') for x in self.lines))
        for line in (b'#SHREG',b'#TURING',b'#SEQUENCER_SCALE=1',b'#TRIG_MODES=00000000',b'SHREG_B1_P1_T1=1,64,16,64,64'):
            self.uc.mem_write(0x70001000,line+b'\0')
            self.assertEqual(self.call('tm_project_key',0x70001000)[0],0,line)

    SITE=0x7000c000          # the site's stack; the dispatcher's frame and the claim's return address lie below it
    KEPT=('D2','D3','D4','D5','D6','D7','A2','A3','A4','A5','A6')

    def claim(self,record,regs,site_a2=0):
        claims,entry=struct.unpack('>2I',self.uc.mem_read(self.symbols[record],8))
        self.uc.reg_write(self.m.UC_M68K_REG_SR,0x2000)
        sp=self.SITE-32
        self.uc.mem_write(sp,struct.pack('>I',0x7000fff0))
        self.put(sp+4+16,site_a2)                                   # the site's a2, saved by the dispatcher
        sentinel={name:0x5a000000+i for i,name in enumerate(self.KEPT)}
        sentinel.update(regs)
        for name,value in sentinel.items():self.uc.reg_write(getattr(self.m,'UC_M68K_REG_'+name),value)
        self.uc.reg_write(self.m.UC_M68K_REG_A7,sp)
        self.uc.emu_start(claims,0x7000fff0,count=4000000)
        self.assertEqual(self.uc.reg_read(self.m.UC_M68K_REG_PC),0x7000fff0,record)
        self.assertEqual(self.uc.reg_read(self.m.UC_M68K_REG_A7),sp+4,record)
        for name,value in sentinel.items():
            self.assertEqual(self.uc.reg_read(getattr(self.m,'UC_M68K_REG_'+name)),value,(record,name))
        return self.uc.reg_read(self.m.UC_M68K_REG_D0),entry

    def test_project_take_records_claim_through_the_base_dispatcher(self):
        """Load, write and defaults do their work and decline; the line claim takes only this module's lines."""
        self.two_parts()
        self.uc.mem_write(self.SITE,bytes(1480))
        self.putsym('tm_project_loading',0);generation=self.get(self.symbols['tm_load_generation'])
        self.assertEqual(self.claim('tm_take_project_load',{}),(0,0))                    # parse-only pass
        self.assertEqual((self.get(self.symbols['tm_project_loading']),self.get(self.symbols['tm_load_generation'])),(0,generation))
        self.put(self.SITE+1476,1)                                                       # storing pass
        self.assertEqual(self.claim('tm_take_project_load',{}),(0,0))
        self.assertEqual((self.get(self.symbols['tm_project_loading']),self.get(self.symbols['tm_load_generation'])),(1,generation+1))
        self.assertEqual(self.claim('tm_take_project_defaults',{}),(0,0))
        self.assertEqual(self.get(self.symbols['tm_project_loading']),1)                 # defaults inside a load keep it
        self.call('tm_project_loaded',0)
        self.cell(on=True)                                                               # a cell off its defaults: one line
        self.lines=[]
        self.assertEqual(self.claim('tm_take_project_write',{'A4':0x400000f0,'A3':0x40000100,'A2':0x7000a000,'D2':0x70001000,'D3':1},
                                    site_a2=0x40000110),(0,0))
        self.assertTrue(self.lines and all(x.startswith(b'#SHREG_') for x in self.lines),self.lines)
        entry=self.claim('tm_take_project_line',{'D3':0x70001000})[1]
        for line,taken in ((b'#SHREG_B1_P1_T1=1,64,16,64,64',1),(b'#TURING_S2=1',1),(b'#SEQUENCER_SCALE=1',0),(b'#TRIG_MODES=00000000',0),(b'#MODWERK_FX=1:x:1:X',0)):
            self.uc.mem_write(0x70001000,line+b'\0')
            self.assertEqual(self.claim('tm_take_project_line',{'D3':0x70001000})[0]!=0,bool(taken),line)
        self.assertEqual(entry,self.symbols['tm_ln_entry'])

    def test_project_line_entry_reads_the_line_and_goes_on_to_the_next(self):
        values=bytes([49]*16+[0]*48)
        line=b'#SHREG_WB1_P1_T1='+values.hex().encode()
        for parse_only,expected in ((1,bytes(64)),(0,values)):
            self.uc.mem_write(self.symbols['tm_written_centres'],bytes(64))
            self.uc.mem_write(0x70001000,line+b'\0')
            self.uc.mem_write(self.SITE,bytes(64));self.put(self.SITE+58,parse_only)
            regs={'D0':0x11,'D1':0x22,'A0':0x33,'A1':0x44,'D3':0x70001000}
            for name,value in regs.items():self.uc.reg_write(getattr(self.m,'UC_M68K_REG_'+name),value)
            self.uc.reg_write(self.m.UC_M68K_REG_SR,0x2000);self.uc.reg_write(self.m.UC_M68K_REG_A7,self.SITE)
            self.uc.emu_start(self.symbols['tm_ln_entry'],0x40088224,count=4000000)
            self.assertEqual(self.uc.reg_read(self.m.UC_M68K_REG_PC),0x40088224)
            self.assertEqual(self.uc.reg_read(self.m.UC_M68K_REG_A7),self.SITE)
            for name,value in regs.items():self.assertEqual(self.uc.reg_read(getattr(self.m,'UC_M68K_REG_'+name)),value,name)
            self.assertEqual(self.uc.mem_read(self.symbols['tm_written_centres'],64),expected,parse_only)

    def test_choosing_turing_starts_the_part_with_mode_off(self):
        self.two_parts()
        self.call('tm_assign',0,1)
        self.assertEqual((self.part_mode(0),self.on(0)),(0,0))

    def test_mode_knob_never_writes_a_part_that_does_not_run_turing(self):
        self.two_parts();self.uc.mem_write(PART+0x1822,b'\xff\xff')
        before=self.part_block(0)[1]
        self.knob_mode(0,True)
        self.assertEqual(self.part_block(0)[1],before)

    def test_off_then_on_restarts_from_the_anchor_and_play_gives_the_turing_step(self):
        self.two_parts();self.uc.mem_write(BANK+0x8e53,b'\x10')
        live=self.symbols['tm_live']
        self.knob_mode(0,True)
        for step in range(5):self.on(0,step)
        self.assertEqual(self.uc.mem_read(live+11,1),b'\x01')
        at,saved=self.part_block(0)
        self.uc.mem_write(self.mode_byte(0),b'\xc0')                        # OFF by a Part reload, no knob
        self.assertEqual(self.uc.mem_read(live+11,1),b'\x01')
        self.assertEqual(self.on(0,5),0)
        self.assertEqual(self.uc.mem_read(live+11,1),b'\0')                 # the OFF step itself drops the register
        self.uc.mem_write(at,saved)
        self.assertEqual(self.on(0,5),1)
        self.assertEqual(self.uc.mem_read(live+11,1),b'\x01')
        self.knob_mode(0,False)                                              # OFF by knob drops it too
        self.assertEqual(self.uc.mem_read(live+11,1),b'\0')
        self.uc.mem_write(at,saved)                                          # ON by Part reload
        self.assertEqual(self.on(0,5),1)
        restarted=bytes(self.uc.mem_read(0x46c78960,1))
        self.uc.mem_write(live,bytes(16))
        self.on(0,5)
        self.assertEqual(bytes(self.uc.mem_read(0x46c78960,1)),restarted)   # the same as a fresh positioning
        for mode,event in ((0,0x5a5a5a5a),(1,29)):                           # STOP, then PLAY
            self.uc.mem_write(self.mode_byte(0),bytes(((mode-64)&255,)))
            self.put(0x46c779f2,0x5a5a5a5a)
            self.call('tm_eval',0,0,0,0,-1);self.call('tm_play')
            self.assertEqual(self.get(0x46c779f2),event,mode)

    def test_note_claims_follow_the_generator_choice_not_mode(self):
        """A Part that chose TURING owns the track's note key (SCALE/ROOT) with MODE OFF too; another does not."""
        self.two_parts()
        for on in (True,False):
            self.knob_mode(0,on)
            self.assertEqual(self.call('tm_note_claims',0)[0],1)
        self.uc.mem_write(PART+0x1822,b'\xff\xff')
        self.assertEqual(self.call('tm_note_claims',0)[0],0)

    def test_scale_sweep_runs_the_shipped_note_key_entry(self):
        pointer=0x70003000;checked=0
        for scale in range(3):
            mask=(0,0xab5,0x5ad)[scale]
            for root in range(12):
                self.uc.mem_write(PART+0x1836,bytes(((scale-64)&255,(root-64)&255)))
                for note in range(-1,128):
                    self.uc.mem_write(pointer,bytes((note&255,)))
                    self.assertEqual(self.call('tm_note_key',0,pointer)[0],1)
                    result=self.uc.mem_read(pointer,1)[0];result=result-256 if result>127 else result
                    expected=note if note<0 or not scale or mask>>((note-root)%12)&1 else note-1
                    self.assertEqual(result,expected,(scale,root,note));checked+=1
        print('Linked package note-key sweep:',checked,'cases, actual inlined wrapper')

    def test_first_play_step_nei_follows_the_dens_gate(self):
        """#46: after STOP, T2 NEI on the initial PLAY step follows T1's actual DENS gate."""
        import verify as model
        bits, rng = 0x137c56af8c5187c1, 0x58886f39
        self.uc.mem_write(BANK+0x8e53, b'\x10')
        self.uc.mem_write(self.symbols['tm_cells'], struct.pack('>4B2I', 0x80, 0x80, 0, 63, bits >> 32, bits & 0xffffffff))
        self.put(self.symbols['tm_random_states'], rng)
        self.uc.mem_write(BANK + 2224 + 0x5100, b'\x00\x05')  # T2 step 0 NEI
        cond = 0x46107979 + 8
        first_t2 = 0x46c779f2 + 4
        ev_t2 = 0x46c7a810 + 4
        ev_timing_t2 = 0x46c7a830 + 4
        stock_timing = 336                              # one swing step at 1x
        stock_t2 = self.symbols['tm_first_steps'] + 60
        play_refresh = []

        def nei_stub(uc, at, size, user):
            if at != 0x4009cf54:
                return
            sp = uc.reg_read(self.m.UC_M68K_REG_A7)
            track = int.from_bytes(uc.mem_read(sp + 44, 4), 'big')
            if track != 1:
                return
            if uc.mem_read(self.symbols['tm_globals'] + 6, 1)[0]:
                play_refresh.append(1)
                self.assertEqual(self.get(ev_t2), 0, 'refresh left EV_EVENT clear')
                self.assertEqual(self.get(ev_timing_t2), stock_timing, 'refresh restored EV_TIMING')
            if uc.mem_read(cond, 1)[0] != 0:
                return                                   # stock writes nothing when the condition fails
            uc.mem_write(ev_t2, struct.pack('>I', 29))
            uc.mem_write(ev_timing_t2, struct.pack('>I', stock_timing))
            uc.mem_write(0x46c7a6f0 + 32, bytes(32))

        self.uc.mem_write(BANK + 0x5100 + 2224 + 1, b'\x05')   # T2 step 1: NEI
        handle = self.uc.hook_add(self.api[3], nei_stub)
        try:
            for density, want_note in ((127, True), (0, False), (64, False)):
                self.select(density=density)
                self.uc.mem_write(cond, b'\x00')          # leftover true from a previous full-density pass
                self.put(first_t2, 29)
                self.put(ev_timing_t2, stock_timing)
                self.call('tm_eval', 0, 0, 0, 0, -1)
                self.call('tm_eval', 1, 0, 0, 0, -1)
                self.put(first_t2, self.get(ev_t2))       # STOP copies EV_EVENT into FIRST_EVENT
                self.assertEqual(self.get(stock_t2 + 8), stock_timing, ('stock timing', density))
                self.assertEqual(self.uc.mem_read(cond, 1)[0], 0 if want_note else 1, ('stop', density))
                self.call('tm_play')
                self.assertEqual(self.uc.mem_read(cond, 1)[0], 0 if want_note else 1, ('play', density))
                self.assertEqual(self.get(0x46c779f2), 29 if want_note else 0, ('t1', density))
                self.assertEqual(self.get(first_t2), 29 if want_note else 0, ('t2', density))
                played = model.Model(0, 0, state=(bits, rng))
                self.assertEqual(played.step(127, 16, density=density) is not None, want_note, density)
            # Exact repro: full-density STOP, then DENS 64 while stopped, PLAY.
            self.select(density=127)
            self.put(ev_timing_t2, stock_timing)
            self.call('tm_eval', 0, 0, 0, 0, -1)
            self.call('tm_eval', 1, 0, 0, 0, -1)
            self.put(first_t2, self.get(ev_t2))
            self.assertEqual(self.get(stock_t2 + 8), stock_timing)
            self.assertEqual(self.uc.mem_read(cond, 1)[0], 0)
            self.select(density=64)
            play_refresh.clear()
            self.call('tm_play')
            self.assertEqual(play_refresh, [1])
            self.assertEqual(self.uc.mem_read(cond, 1)[0], 1)
            self.assertEqual(self.get(0x46c779f2), 0)
            self.assertEqual(self.get(first_t2), 0)
            self.assertEqual(self.get(ev_t2), 0)
        finally:
            self.uc.hook_del(handle)

    def enable_track(self, track, density, on=True):
        self.uc.mem_write(PART + 0x1822 + 2 * track, b'M\x2a')
        self.uc.mem_write(PART + 0x1832 + 16 * track,
                          bytes((v - 64) & 255 for v in (127, 16, 64, density, 0, 0, 1, 53, 1 if on else 0)))
        self.cell(track=track, on=on)

    def test_play_refreshes_neighbour_nei_locks_on_an_enabled_track(self):
        """An enabled neighbour's NEI locks follow the PLAY-time gate, not the STOP preview."""
        bits, rng = 0x137c56af8c5187c1, 0x58886f39
        self.uc.mem_write(BANK + 0x8e53, b'\x10')
        self.enable_track(0, 64)
        self.enable_track(1, 127)
        self.uc.mem_write(self.symbols['tm_cells'], struct.pack('>4B2I', 0x80, 0x80, 0, 63, bits >> 32, bits & 0xffffffff))
        self.uc.mem_write(self.symbols['tm_cells'] + 12, struct.pack('>4B2I', 0x80, 0x80, 0, 63, 0x12345678, 0xbeef0001))
        self.put(self.symbols['tm_random_states'], rng)
        self.uc.mem_write(BANK + 2224 + 0x5100, b'\x00\x05')
        cond = 0x46107979 + 8
        record = 0x46c7a6f0 + 32

        def nei_stub(uc, at, size, user):
            if at != 0x4009cf54:
                return
            sp = uc.reg_read(self.m.UC_M68K_REG_A7)
            track = int.from_bytes(uc.mem_read(sp + 44, 4), 'big')
            if track != 1 or uc.mem_read(cond, 1)[0] != 0:
                return
            uc.mem_write(0x46c7a810 + 4, struct.pack('>I', 29))
            locks = bytearray(32)
            locks[1] = 0x5a
            uc.mem_write(record, bytes(locks))

        handle = self.uc.hook_add(self.api[3], nei_stub)
        try:
            self.call('tm_eval', 0, 0, 0, 0, -1)
            self.call('tm_eval', 1, 0, 0, 0, -1)
            self.assertEqual(self.uc.mem_read(cond, 1)[0], 1)
            self.assertEqual(self.uc.mem_read(record + 1, 1)[0], 0)
            self.enable_track(0, 127)
            self.call('tm_play')
            self.assertEqual(self.uc.mem_read(cond, 1)[0], 0)
            self.assertEqual(self.uc.mem_read(record + 1, 1)[0], 0x5a)

            self.enable_track(0, 127)
            self.call('tm_eval', 0, 0, 0, 0, -1)
            self.call('tm_eval', 1, 0, 0, 0, -1)
            self.assertEqual(self.uc.mem_read(record + 1, 1)[0], 0x5a)
            self.enable_track(0, 64)
            self.call('tm_play')
            self.assertEqual(self.uc.mem_read(cond, 1)[0], 1)
            self.assertNotEqual(self.uc.mem_read(record + 1, 1)[0], 0x5a)
        finally:
            self.uc.hook_del(handle)

    def test_play_does_not_reevaluate_a_condition_that_ignores_the_neighbour(self):
        """A neighbour gate change must not draw a stock track's percentage condition again."""
        bits, rng = 0x137c56af8c5187c1, 0x58886f39
        self.uc.mem_write(BANK + 0x8e53, b'\x10')
        self.enable_track(0, 64)
        self.enable_track(1, 127, on=False)
        self.uc.mem_write(self.symbols['tm_cells'], struct.pack('>4B2I', 0x80, 0x80, 0, 63, bits >> 32, bits & 0xffffffff))
        self.put(self.symbols['tm_random_states'], rng)
        self.uc.mem_write(BANK + 2224 + 0x5100, b'\x00\x13')  # T2 step 0, not NEI
        first_t2 = 0x46c779f2 + 4
        draws = []

        def stub(uc, at, size, user):
            if at != 0x4009cf54:
                return
            sp = uc.reg_read(self.m.UC_M68K_REG_A7)
            track = int.from_bytes(uc.mem_read(sp + 44, 4), 'big')
            if track != 1:
                return
            draws.append(1)
            if len(draws) > 1:
                return
            uc.mem_write(0x46c7a810 + 4, struct.pack('>I', 29))

        handle = self.uc.hook_add(self.api[3], stub)
        try:
            self.call('tm_eval', 0, 0, 0, 0, -1)
            self.call('tm_eval', 1, 0, 0, 0, -1)
            self.put(first_t2, self.get(0x46c7a810 + 4))
            self.assertEqual(self.get(first_t2), 29)
            self.enable_track(0, 127)
            self.call('tm_play')
            self.assertEqual(draws, [1])
            self.assertEqual(self.get(first_t2), 29)
        finally:
            self.uc.hook_del(handle)

    def test_stop_preview_does_not_take_the_boot_seed(self):
        """A seeded cell with RNG still 0 must not consume the PLAY boot seed at STOP."""
        self.uc.mem_write(BANK+0x8e53, b'\x10')
        self.uc.mem_write(self.symbols['tm_globals'], struct.pack('>I4B', 0, 0, 1, 0, 0))
        self.put(self.symbols['tm_random_states'], 0)
        self.uc.mem_write(self.symbols['tm_test_seed'], bytes(12))
        self.assertEqual(self.uc.mem_read(self.symbols['tm_cells'] + 1, 1)[0] & 0x80, 0x80)
        self.call('tm_eval', 0, 0, 0, 0, -1)
        self.assertEqual(self.uc.mem_read(self.symbols['tm_globals'] + 4, 1), b'\0')
        self.assertEqual(self.get(self.symbols['tm_random_states']), 0)
        self.assertEqual(self.uc.mem_read(0x46107979 + 8, 1)[0], 1)

    # ---- PLAY refreshes only NEI/!NEI neighbours (review of #46) ----
    NEIGHBOUR_COND = 0x46107979 + 8                  # MIDI T1's condition result, T2's NEI input
    T2_RECORD = 0x46c7a6f0 + 32                      # T2's first-step lock record
    T2_CC = 10                                       # a CC lock byte in that record

    T2_EV = {k: v + 4 for k, v in (('event', 0x46c7a810), ('repeats', 0x46c7a14c),
                                    ('timing', 0x46c7a830), ('interval', 0x46c77bfa))}
    T2_FIRST = {k: v + 4 for k, v in (('event', 0x46c779f2), ('repeats', 0x46c77bc2),
                                       ('timing', 0x46c7a936), ('interval', 0x46c79fde))}

    def neighbour_fixture(self, t2_on, t2_cond, t2_density=127, event=29, timing=0, repeats=1, interval=0):
        """T1 Turing, its first step's gate set by DENS (0 a rest, 127 a note); T2 MODE ON or OFF at
        DENS t2_density with a trig condition on step 1. Stock's evaluator is stubbed: on T2 it reads
        T1's result as NEI (5) or, inverted, as !NEI (6) does and, when the condition passes, writes
        `event` (29 a note trig, 25 a trigless trig) with its timing, repeats and interval and a
        NOTE and a CC lock; when it fails it writes nothing. Returns the (track, playing) calls."""
        self.uc.mem_write(BANK+0x8e53, b'\x10')
        self.cell(0); self.cell(1, on=t2_on)
        self.uc.mem_write(self.mode_byte(0, 0), b'\xc1')
        self.uc.mem_write(PART+0x1822+2, b'M\x2a')
        self.uc.mem_write(PART+0x1832+16, bytes((v-64)&255 for v in (127, 16, 64, t2_density, 0, 0, 1, 53, 1 if t2_on else 0)))
        self.uc.mem_write(BANK + 0x5100 + 2224 + 1, bytes((t2_cond,)))
        calls = []

        def stub(uc, at, size, user):
            if at != 0x4009cf54:
                return
            sp = uc.reg_read(self.m.UC_M68K_REG_A7)
            track = int.from_bytes(uc.mem_read(sp + 44, 4), 'big')
            calls.append((track, uc.mem_read(self.symbols['tm_globals'] + 6, 1)[0]))
            if track != 1:
                return
            neighbour_true = uc.mem_read(self.NEIGHBOUR_COND, 1)[0] == 0
            if neighbour_true == (t2_cond == 6):          # NEI needs it true, !NEI false
                return
            record = bytearray(b'\xff' * 32); record[0] = 60; record[self.T2_CC] = 0x55
            for key, value in (('event', event), ('timing', timing), ('repeats', repeats), ('interval', interval)):
                uc.mem_write(self.T2_EV[key], struct.pack('>I', value))
            uc.mem_write(self.T2_RECORD, bytes(record))

        if getattr(self, '_neighbour_hook', None) is not None:   # one stub: subtests reuse the fixture
            self.uc.hook_del(self._neighbour_hook)
        else:
            self.addCleanup(lambda: self.uc.hook_del(self._neighbour_hook))
        self._neighbour_hook = self.uc.hook_add(self.api[3], stub)
        return calls

    def stop_then_play(self, stop_density, play_density):
        self.select(density=stop_density)
        self.uc.mem_write(self.T2_RECORD, b'\xff' * 32)
        for key, value in (('event', 0), ('timing', 0), ('repeats', 1), ('interval', 0)):
            self.put(self.T2_EV[key], value)
        self.call('tm_eval', 0, 0, 0, 0, -1)
        self.call('tm_eval', 1, 0, 0, 0, -1)
        for key in ('event', 'timing', 'repeats', 'interval'):  # STOP copies EV_* into FIRST_*
            self.put(self.T2_FIRST[key], self.get(self.T2_EV[key]))
        self.select(density=play_density)
        self.call('tm_play')

    @staticmethod
    def nei_passes(cond, t1_density):
        """T2's NEI (5) passes on a T1 note, !NEI (6) on a T1 rest."""
        return (t1_density == 127) != (cond == 6)

    def test_turing_neighbour_nei_locks_follow_the_play_gate(self):
        """T2 MODE ON with NEI: its conditional NOTE/CC locks follow T1's PLAY-time gate, not STOP's preview."""
        for cond in (5, 6):
            for stop_density, play_density in ((0, 127), (127, 0)):
                with self.subTest(cond=cond, stop=stop_density, play=play_density):
                    calls = self.neighbour_fixture(True, cond)
                    self.stop_then_play(stop_density, play_density)
                    self.assertEqual([c for c in calls if c == (1, 1)], [(1, 1)], 'T2 evaluated again at PLAY')
                    passes = self.nei_passes(cond, play_density)   # the record shows what PLAY kept
                    record = bytes(self.uc.mem_read(self.T2_RECORD, 32))
                    self.assertEqual(record[self.T2_CC], 0x55 if passes else 0xff, record.hex())
                    self.assertNotEqual(record[0], 0xff, 'T2 plays its Turing note')
                    self.assertEqual(self.uc.mem_read(self.NEIGHBOUR_COND + 1, 1)[0], 0, 'T2 publishes its gate')

    def test_resting_turing_neighbour_publishes_refreshed_conditional_trigs(self):
        """T2 MODE ON at DENS 0 (every step a rest) with NEI/!NEI: when T1's PLAY gate makes T2's
        condition pass, PLAY publishes the refreshed trig as a lock trig with its CC lock, timing,
        repeats and interval (a note trig as a lock trig of one repeat); when it stops passing, no
        trig. Timing 336 and interval 7 differ from STOP's 0, so stale STOP values show."""
        timing, repeats, interval = 336, 3, 7
        for event, want_repeats in ((25, repeats), (29, 1)):
            for cond in (5, 6):
                for stop_density, play_density in ((0, 127), (127, 0)):
                    with self.subTest(event=event, cond=cond, stop=stop_density, play=play_density):
                        calls = self.neighbour_fixture(True, cond, t2_density=0, event=event, timing=timing,
                                                       repeats=repeats, interval=interval)
                        self.stop_then_play(stop_density, play_density)
                        self.assertEqual([c for c in calls if c == (1, 1)], [(1, 1)], 'T2 evaluated again at PLAY')
                        self.assertEqual(self.uc.mem_read(self.NEIGHBOUR_COND + 1, 1)[0], 1, 'T2 rests')
                        record = bytes(self.uc.mem_read(self.T2_RECORD, 32))
                        first = {k: self.get(a) for k, a in self.T2_FIRST.items()}
                        if self.nei_passes(cond, play_density):
                            self.assertEqual(record[self.T2_CC], 0x55, record.hex())
                            self.assertEqual(first, {'event': 25, 'repeats': want_repeats,
                                                     'timing': timing, 'interval': interval})
                        else:
                            self.assertEqual(record[self.T2_CC], 0xff, record.hex())
                            self.assertEqual(first['event'], 0)

    def test_play_does_not_evaluate_unrelated_neighbour_conditions_again(self):
        """T1's gate changes between STOP and PLAY: T2 with any condition but NEI/!NEI is not drawn twice."""
        for t2_on in (False, True):
            for cond in (0, 1, 3, 4, 7, 9, 0x10, 0x30):     # none, FILL, PRE, !PRE, 1ST, percentages, a ratio
                for stop_density, play_density in ((0, 127), (127, 0)):
                    with self.subTest(on=t2_on, cond=cond, stop=stop_density):
                        calls = self.neighbour_fixture(t2_on, cond)
                        self.stop_then_play(stop_density, play_density)
                        self.assertEqual([c for c in calls if c[1]], [], 'no evaluator call at PLAY')
        calls = self.neighbour_fixture(False, 6)                 # control: !NEI on a stock T2 is refreshed
        self.stop_then_play(127, 0)
        self.assertEqual([c for c in calls if c[1]], [(1, 1)])

    def test_turing_track_turned_off_before_play_keeps_stocks_stop_result(self):
        """Previewed ON at STOP, OFF at PLAY: the track gets stock's STOP result back, without a second draw."""
        calls = self.neighbour_fixture(False, 0x10)
        self.select(density=0)
        self.uc.mem_write(self.NEIGHBOUR_COND, b'\x00')     # what stock's own evaluation left on T1
        self.call('tm_eval', 0, 0, 0, 0, -1)
        self.assertEqual(self.uc.mem_read(self.NEIGHBOUR_COND, 1)[0], 1, 'preview: a rest')
        self.uc.mem_write(self.mode_byte(0, 0), b'\xc0')
        self.call('tm_play')
        self.assertEqual(self.uc.mem_read(self.NEIGHBOUR_COND, 1)[0], 0, "stock's STOP result")
        self.assertEqual([c for c in calls if c[1]], [])

if __name__=='__main__':unittest.main()
