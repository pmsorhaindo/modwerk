#!/usr/bin/env python3
"""Private emulator check of beta runtime admission, generator UI and notes.

Uses the real USB wire and engine task on a private emulator bench.
No physical instrument is contacted. Borrowed main-stack calls are restricted
to read-only queries and the existing UI observation.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import os
import select
import subprocess
from emulator_test import module_symbols, ROOT

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('turing_arpgen_gate', HERE / 'verify_arpgen.py')
a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)
v = a.v


def run(args):
    symbols = json.loads((args.base / 'symbols.json').read_text())
    v.ROOT, v.EMU = args.native.resolve(), args.emulator.resolve()
    v.elf_symbol = lambda name: symbols[name]
    args.output.mkdir()
    socket = args.output / 'a' / 'b.sock'
    extra = ('--max','400000000000','--usb-host',str(socket))
    if args.tree:
        home = next(args.tree.rglob('project.work')).parent
        extra += ('--mount','--set',home.parent.name,'--project',home.name)
    port = v.Port(args.base / 'MAIN.raw', args.output / 'a', writable=True,
                  tree=args.tree, card_megabytes=128 if args.tree else 32, extra=extra)
    wire = None
    def invoke(fn, *values):
        response = port.cmd('call ' + hex(fn) + ''.join(' ' + hex(x) for x in values))
        return int(response.split('d0=')[1], 16)

    def reply():
        assert select.select([wire.stdout],[],[],180)[0], 'emulator wire timed out'
        line = wire.stdout.readline()
        assert line, 'emulator wire helper exited'
        return json.loads(line)

    def transaction(verb):
        port.cmd('pace on')
        try:
            wire.stdin.write(verb+'\n');wire.stdin.flush()
            result=reply()
            assert result['verb']==verb and result['phase']=='normal', result
            print('USB engine transaction',verb,result,flush=True)
            return result
        finally:
            port.cmd('pace off')

    package = args.package.read_bytes()
    identity = json.loads((ROOT/'sdk/machines/octatrack/base-binding.json').read_text())['identity']

    def connect():
        port.cmd('pace on')
        try:
            return subprocess.Popen(['node',str(HERE/'beta_wire.mjs'),str(socket),str(args.package),identity],
                        cwd=ROOT,env={**os.environ,'MODWERK_UNIT':'emulator'},stdin=subprocess.PIPE,
                        stdout=subprocess.PIPE,text=True,bufsize=1)
        except BaseException:
            port.cmd('pace off')
            raise

    def stop_wire():
        if wire:
            wire.stdin.close()
            try: wire.wait(timeout=15)
            except subprocess.TimeoutExpired:
                wire.terminate();wire.wait(timeout=15)

    try:
        port.run(5000)
        if args.tree:
            v.mounted_startup(port)
        else:
            port.press('NO')
            v.new_project(port)
        wire = connect()
        try:
            assert reply()['ready']
        finally:
            port.cmd('pace off')
        transaction('install')
        v.check('Real USB first install accepted',True)
        v.check('One active intact module', a.call(port,'modwerk_runtime_active') == a.call(port,'modwerk_runtime_intact') == 1)
        # The package is separately linked, so its labels are not in the base
        # symbol map. Resolve the exact installed module as the full gate does.
        offsets = module_symbols(package)
        record = invoke(symbols['modwerk_runtime_module'],0)
        assert record and port.peek(record,4) == package[28:32]
        descriptor = int.from_bytes(port.peek(record+8+4*31,4),'big')
        origin = descriptor - offsets['tm_generator']
        symbols.update({name: origin+offset for name,offset in offsets.items()})
        v.SETTINGS,v.TEST_SEED,v.RANDOM,v.CELLS = (symbols[name] for name in
                ('tm_settings','tm_test_seed','tm_random_states','tm_cells'))
        port.run(500)
        assert int.from_bytes(port.peek(symbols['tm_ready_events'],4),'big') >= 1
        v.dismiss_windows(port)
        v.midi_mode(port)
        port.press('T1')
        a.open_turing(port)
        v.set_page(port,True,127,16,64,127)
        part = a.current_part(port)
        v.check('Beta registry selects TURING and stores S2 settings',
                port.peek(part+0x1822,2) == a.generator_signature(port) and port.peek(part+0x1832,4) == bytes((63,208,0,63)))
        port.enc('B', -63)  # LOCK 64
        port.key('FUNC', True, 60)
        v.drawn(port, lambda: port.enc('B', 1))
        v.check('Stock host yields held FUNC and leaves LOCK unchanged',
                port.peek(part+0x1832,1) == bytes((0,)) and a.call(port,'mg_page',0x1234) == 0x1234)
        port.key('FUNC', False, 60)
        port.enc('B',63)
        channel = port.peek(0x46c76de0,1)[0]
        if not 1 <= channel <= 16:
            port.press('FUNC','SRC')
            port.enc('A',4)
            port.press('YES')
            port.press('NO')
            port.press('AMP')
            channel = port.peek(0x46c76de0,1)[0]
        assert 1 <= channel <= 16, f'invalid T1 channel {channel}'
        port.press('FUNC','AMP')
        port.enc('A',1)
        port.enc('B',2)
        port.press('NO')
        v.watch_midi_out(port)
        events = v.play_timed(port,4300)
        notes = v.onsets(events,channel-1)
        v.check('Beta note-key event applies own D major', len(notes)>=32
                and all((n-2)%12 in (0,2,4,5,7,9,11) for _,n,_ in notes),
                f'channel {channel}; {len(notes)} notes: {notes[:8]}')
        saved = port.peek(part+0x1832,16)
        port.press('SRC')  # close the generator page before replacing its owner
        port.press('MIDI')  # return to the stock audio page, leaving the Part choice intact
        v.dismiss_windows(port)
        port.run(1000)
        assert port.peek(symbols['mg_active'],4)==bytes(4) and a.call(port,'mg_page',0x1234)==0x1234, 'generator UI layer still active'
        # Save the Part by the stock panel before exercising the safe refusal
        # or successful Undo of a module whose page has been used.
        v.project_menu(port,1);port.press('YES');v.settle_card(port,at_least_ms=8000);port.press('NO')
        used = transaction('replace-used')
        v.check('After UI use, replacement either undoes or refuses BUSY with the intact original set',
                a.call(port,'modwerk_runtime_active') == a.call(port,'modwerk_runtime_intact') == 1
                and port.peek(part+0x1832,16) == saved)
        # A BUSY refusal is an observable limitation, not a passing replacement.
        # Always prove successful replacement/Undo from a fresh Kept boot,
        # before opening the module page, using the actual accepted card bytes.
        stop_wire();wire=None
        port.quit()
        import emu_card
        tree=args.output/'saved'
        emu_card.extract_image(port.card.read_bytes(),str(tree))
        assert any(f.name.upper() in ('MODWERK0.SET','MODWERK1.SET') for f in tree.iterdir())
        home=next(tree.rglob('project.work')).parent
        (home.parent/'AUDIO').mkdir(exist_ok=True)
        socket=args.output/'b'/'b.sock'
        extra=('--max','400000000000','--usb-host',str(socket),'--mount','--set',home.parent.name,'--project',home.name)
        port=v.Port(args.base/'MAIN.raw',args.output/'b',writable=True,tree=tree,card_megabytes=128,extra=extra)
        port.run(5000)
        v.check('Fresh boot naturally restores one intact module',
                a.call(port,'modwerk_runtime_active') == a.call(port,'modwerk_runtime_intact') == 1)
        part=a.current_part(port)
        v.check('Fresh boot retains the exact saved Part settings',
                port.peek(part+0x1822,2)==a.generator_signature(port) and port.peek(part+0x1832,16)==saved)
        wire=connect()
        try:
            assert reply()['ready']
        finally:
            port.cmd('pace off')
        # Real engine task (TCB 0x460ddde4) has a 16 KiB stack. Include the compiler-split prepare body,
        # UI scan and deep site read; these are sampled entry SPs, not a watermark.
        names=('prepare_context','prepare_context.part.0','machine_ui_lifetime','ui_read_after',
               'modwerk_runtime_site_view','modwerk_machine_dsp_admit','modwerk_machine_unlock')
        watched={symbols[name]:name for name in names if name in symbols}
        port.cmd('watch '+','.join(hex(x) for x in watched));port.cmd('hits',b'hits')
        try:
            transaction('replace')
        finally:
            records=[h.split(':') for h in port.cmd('hits',b'hits').split()[2:]]
            port.cmd('watch off')
            engine_lo,engine_hi=0x460d9de4,0x460ddde4
            for addr,name in watched.items():
                entries=[int(h[6],16) for h in records if int(h[1],16)==addr]
                if entries: print(name,'hits',len(entries),'minimum entry SP',hex(min(entries)),flush=True)
            stack=[int(h[6],16) for h in records if engine_lo<=int(h[6],16)<engine_hi]
            prepare=[h for h in records if watched.get(int(h[1],16),'').startswith('prepare_context')]
            assert prepare and all(engine_lo<=int(h[6],16)<engine_hi for h in prepare), 'prepare did not run on engine stack'
            assert stack
            print(f'Engine stack: minimum watched entry SP {min(stack):#x}; sampled headroom {min(stack)-engine_lo} bytes (not an exhaustive watermark)')
        v.check('Real USB Undo keeps one intact module and Part settings',
                a.call(port,'modwerk_runtime_active') == a.call(port,'modwerk_runtime_intact') == 1
                and port.peek(part+0x1832,16) == saved)
        transaction('remove')
        port.run(500)
        v.check('Real USB removal leaves no active module; Part choice/settings retained',
                a.call(port,'modwerk_runtime_active') == 0 and port.peek(part+0x1822,2) == a.generator_signature(port)
                and port.peek(part+0x1832,16) == saved)
    finally:
        stop_wire()
        if port.p.poll() is None:
            port.p.terminate();port.p.wait(timeout=60)
    if v.failures:
        raise SystemExit('FAIL: beta emulator checks')
    print('PASS: beta runtime USB engine checks; physical hardware not tested')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('base','package','emulator','native','output'):
        parser.add_argument('--'+name,required=True,type=Path)
    parser.add_argument('--tree',type=Path)
    args = parser.parse_args()
    for name in ('base','package','emulator','native','output'):
        setattr(args,name,getattr(args,name).resolve())
    run(args)
