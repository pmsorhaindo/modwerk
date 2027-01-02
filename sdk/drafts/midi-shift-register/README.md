# MIDI Shift Register

Version: 0.6.1-experimental · author: [pmsorhaindo](https://github.com/pmsorhaindo).
Private fork draft, not a published or hardware-qualified module. Named Turing Machine up to 0.5.2.

Register anchors live in module-owned DRAM and saved project comments. **SAVE before a power
cycle or reinstall:** unsaved register anchors and WRITE-centre metadata are lost.
MODE, LOCK, LEN, SCAL, DENS, SCALE, ROOT and the SHIFTREG choice live in the Part and follow stock Part persistence
(FUNC+PART SAVE/RELOAD, the project's bank);
they may outlive unsaved module DRAM. No new module-owned battery storage is used. The module never reads or writes its former battery table,
settings, test-seed or RNG addresses; the base diagnostics log and FX map keep their own storage.
This remains an experimental draft, with no hardware qualification.

## Generator identity

The module stores generator ID **42 (0x2A)** in its Part mask. VECTOR 0.3.0's published record stores **86 ('V')**; its following 1u field is the page mask, not the ID. ID 1 was used by an earlier unpublished draft and is also avoided. The current catalogue and published packages, historical VECTOR record and local drafts have no other ID 42 contributor. MOTIF, VECTOR 0.3.0's standalone MIDI half, keeps 86. These IDs persist independently of the registry order. No automatic migration of the earlier private M/1 signature is attempted: it cannot safely identify ownership. Use fresh scratch projects; never load an old test project expecting that draft's generator selection to carry over.

## Overview

A live looping register for each Octatrack MIDI track, inspired by Music Thing Modular's Turing Machine eurorack module.
The stored phrase is a 64-bit fixed-slot store: the bits stay in place, and LEN chooses how many of those slots play.
The stock sequencer advances it on the track's steps, with the instrument's transport, speed and swing.
LOCK changes how often the loop mutates; LEN sets its length, SCAL its pitch range around NOTE, and DENS its rests.
LEN plays the first 2–64 fixed slots. **Turning LEN keeps your place.** With slot 5 next
(counting from zero), changing 8 → 16 plays slots 5, 6, 7, then 8 through 15. Grow by one
per note and the new slots come in as you reach them. Shortening keeps the next slot if it
fits, otherwise it wraps modulo the new LEN. At LEN 8, slot 13 becomes 5 and slot 8 becomes 0.
Only the last setting before a step is evaluated counts. Notes already queued keep their values.

LEN never changes the stored bits. With LOCK 96–127 (including 102 and 127), no slot bits
change, so 2 → 16 → 2 brings back the same two slots at the same NOTE, SCAL, DENS, SCALE
and ROOT. You may rejoin the pair on either note. Slots 0–7 view separate bytes; the remaining slots view overlapping
eight-bit windows around the register. The first seven slots retain their note keys at every length.

At LOCK 127, each step still centres on its own NOTE lock or the Part's NOTE, and stock LFOs can also move the pitch.
Two cases make the loop you hear longer than LEN:

- **Trig NOTE locks transpose each step.** When the locks repeat over a different number of steps than LEN,
  the heard loop can repeat only after the least common multiple of the two: a three-slot loop over four different
  NOTE locks can take twelve steps to repeat (SCAL 0 or pitches that coincide can shorten it). The locks stay on their
  pattern steps. After the new wrap point, a different lock can land on the same slot. Clear the trig NOTE locks, or use an empty MIDI track with
  no pitch LFO and SCALE OFF, before judging a LEN change. A tester's MKII retest (#64) with every step locked
  to the same note heard LEN 2–7 repeat after LEN steps and keep the prefix.
- **WRITE centres need a SAVE.** After a WRITE, a power cycle without saving loses the saved WRITE centres.
  The written notes then become the step centres, which can extend the heard period beyond LEN.

The existing probability curve stays: below 96, a successful flip touches the currently evaluated slot
(a byte mask at LEN 2–7, one uniformly selected bit anywhere in the played eight-bit window at LEN 8–64); overlapping views can share a changed bit. Rests and muted
steps are evaluated on the stock grid too. DENS still sets the rests even at LOCK 127.
Changing SCALE on FUNC+AMP page two quantizes the next note without moving the loop.

PLAY starts at slot zero of the anchor, including after a stopped LEN edit. A jump to a
different pattern or track position picks up at the pattern step modulo LEN. A normal
pattern wrap saves the register bits at step zero and keeps the loop moving. WRITE uses
the next slot and the latest LEN on a copy, without advancing or mutating the live phrase.
While stopped it writes from the anchor.
Earlier private register anchors still load but their phrases may sound different under the fixed-slot rule. In particular the locked LEN 8–64 contour is no longer the previous consecutive bit shifts; judge the texture by ear at default LEN 16 ([ear-checks](HARDWARE_TEST.md#pr-45-ear-checks)). At low mutation rates the fixed windows can decorrelate more slowly than the rotating history, but every pitch-significant bit remains reachable.

The 0.6.1 module-only package uses **Modwerk base 0.8.13** (identity `027aa40c…`, OS 1.40C) for software checks. **No hardware run on this build.** On 31 December 2026 a tester ran 0.6.0 (package `0552005f…`) alone in a RAM trial on a base 0.8.13 `--dev` twin (`9c07f49a…`) on an MKII, OS 1.40C; the [screens](#screens-and-audio) come from that run, and its other results are recorded in TESTING.md. The earlier 0.8.8 target remains unqualified for this build. On 20 December 2026 a tester reported 0.5.2 (package `ab26f21b…`, named Turing Machine, saving its project lines through private detours) passing checklist steps 0 to 6 and `test:procedure` on an MKII on base 0.8.8, removal included ([record](TESTING.md#unit-run-on-20-december-2026--mkii-base-088-build-cedd1ec0a)). 0.6.0 moves those lines onto the base's project hooks and renames the module, so its project save/reload and Keep need a re-test ([list](TESTING.md#060-rename-and-project-hooks-20-december-2026)). 0.5.2's CPU price was 0 % of a frame (`evidence/cpu-price.json`, `device:price --write` on a base 0.8.8 `--dev` twin; CPU +0.1% at rest; [readings](TESTING.md#cpu-and-memory-on-a-base-088---dev-twin-20-december-2026)). It replaces the arpeggiator.
The same package reaches the unit two ways: a USB trial loads it to RAM (a power cycle ends it), and a Keep writes the set to the CF card, which the base restores at every power-on. Both routes are exercised in the emulator (RAM trial/Undo, Kept restore after a fresh boot); on 0.8.8 a unit has run both (a RAM trial, and a Keep restored after a power cycle), and removing the Kept module restored the set without it after a power cycle; a RAM trial's Undo on a unit is not separately reported for 0.8.8. On the 0.8.13 twin (31 December 2026), a tester's 0.6.0 RAM trial ended with an Undo that left the twin's inventory empty, with no crash or stall reported; TESTING.md records that run. Whole-image card firmware builds were retired on 12 November 2026, so there is no separate card build.
SRC (NOTE/VEL/LEN), LFO, FX1 and FX2 stay stock. Every stock audio effect, including SPRING REV, is retained.
The base and existing effect packages are unchanged. The AMP double-tap flash (#29) is accepted as-is for now (Michael, 27 December 2026); its fix is a shared-base change on a separate branch, not part of this module.

The module has no project-wide setting, so it adds no row to PROJ > MODWERK > SETTINGS (`ot_settings`): the register is per pattern and track, every control per Part and track, all on the MIDI track's own pages.

## Controls

In MIDI NOTE SETUP (FUNC+SRC, double-tap SRC, or double-tap the current track), choose SHIFTREG with DOWN and YES.
The choice belongs to the **Part and MIDI track**. Close setup and press AMP.

| Control | Where | Default | Scope |
| --- | --- | --- | --- |
| MODE | AMP A: OFF/ON | OFF | Part and track |
| LOCK | AMP B: 0–127. 64 is random, 96–127 locked, 25 a slow slip; one value per tick | 64 | Part and track |
| LEN | AMP C: 2–64 | 16 | Part and track |
| SCAL | AMP D: 0–127. NOTE only through a four-octave span; 64 is two octaves | 64 | Part and track |
| DENS | AMP E: 0–127. Silence through a note every step | 64 | Part and track |
| WRITE | Push AMP A on the uncovered main page; turning A while pushed cancels WRITE | — | Pattern and track |
| SCALE | FUNC+AMP A: OFF, MAJ, MIN. Release FUNC before editing | OFF | Part and track |
| ROOT | FUNC+AMP B: C–B. Release FUNC before editing | C | Part and track |

AMP F and page-two C–F are unused. FUNC+AMP opens page 2. **Release FUNC before editing SCALE/ROOT.** NO returns to page 1.
The inherited FUNC+LOCK shortcut is retired; holding FUNC yields the page and encoders to stock: A edits TRAN, which transposes generated notes,
and C edits stock arp MODE (the module forces the arp off). Release FUNC for its controls.
The framework also toggles page 2 on an AMP double tap. WRITE works on the main page only; YES does not WRITE.
Holding a trig or scene shows stock's page so its locks remain reachable.

The 64-bit register remains per pattern. **Patterns sharing a Part share MODE, LOCK, LEN, SCAL and DENS**,
and SCALE/ROOT. Choosing SHIFTREG starts the Part with MODE OFF. Turning MODE off restores the pattern's own
trigs while the Part still chooses SHIFTREG; turning it on again restarts the phrase from the pattern's anchor.
A Part from an earlier build has no MODE yet: each pattern keeps its own saved MODE until MODE is changed on that Part.
Choosing ARP in NOTE SETUP leaves the generator and resets the arpeggiator through the framework.

The own quantizer runs after stock TRAN and its range check. It matches the 24 stock major/natural-minor keys:
an out-of-key note moves one semitone down; out-of-range notes and a negative snapped note are dropped.
ROOT is absolute and does not follow NOTE or TRAN. Scale OFF bypasses stock KEY on generator tracks too.
Old KEY/TRAN bytes survive migration, but KEY is no longer the generator's quantizer. `scale.c` calls the shared SDK `modwerk_scale_snap`: catalogue ID 1 for MAJ, 6 for natural MIN.
At note zero, it preserves the historical negative-result drop rather than the SDK's upward boundary fallback.
No richer scales, root following, or one-note arp are implemented.

## Usage

1. Select a MIDI track. Open FUNC+SRC, choose SHIFTREG with DOWN and YES, then close NOTE SETUP.
2. Press AMP and turn MODE on. B LOCK, C LEN, D SCAL and E DENS shape the phrase.
3. FUNC+AMP opens SCALE (A) and ROOT (B); release FUNC to edit; NO returns to the main page.
4. Push A to WRITE. MODE OFF plays the written trigs; choose ARP in NOTE SETUP to leave the generator.

WRITE preserves the step's other locks, clears conditions/microtiming/retrigs and leaves MODE and the live register
unchanged. WRITE centres live in module-owned RAM and `#SHREG_WB...` project comments; lock bytes 30–31
are preserved for Arp Key Locks. Muting silences output while the register
continues following the track. New trigs, note-offs, channels, clock and transport remain stock's responsibility.

## Tutorial: a repeating MIDI phrase

Use a spare pattern and Part. Set the MIDI track's channel in NOTE SETUP first.

1. Select a MIDI track. Open FUNC+SRC, choose SHIFTREG with DOWN and YES, then close NOTE SETUP.
2. Press AMP and turn MODE on. B LOCK, C LEN, D SCAL and E DENS shape the phrase. Press PLAY: with DENS 127 every step can sound; set LOCK 127 to repeat the loop and try LEN 5 for a five-note phrase.
3. FUNC+AMP opens SCALE (A) and ROOT (B); release FUNC to edit; NO returns to the main page. Turn A to MAJ and B to C for C major.
4. Push A to WRITE. MODE OFF plays the written trigs; choose ARP in NOTE SETUP to leave the generator. STOP releases the sounding note. MODE OFF, or ARP in NOTE SETUP, is the bypass.

## MIDI messages and timing

The module consumes no incoming MIDI messages and assigns no CCs or SysEx commands. Notes, controllers, pitch bend, program changes, SysEx, clock and transport continue through stock handling. Generated notes use the track's stock channel and routing, NOTE centre, VEL and LEN; each enabled track schedules at most one note per step, or a rest. Stock handles note-offs, overlap, mute and STOP, with no separate clock or output queue. Load on a unit is in TESTING.md (CPU +0.1% at rest, MIDI generators 3.8 µs a UI tick); note timing on a unit remains unmeasured. Use only one incoming clock port during testing. `midi_flood.py` sends the stress run's 10 s flood of notes, CC and clock through `scripts/octatrack-midi-bridge.py` (TESTING.md, checklist step 2).

## Compatibility and limitations

OS 1.40C; software observations use the MKII-mode emulator. MKI hardware is untested; the MKII results in TESTING.md are a tester's report, not a qualification record. Emulator results are not hardware
or physical reboot evidence. A RAM trial's Undo on a unit is reported only for 0.6.0 on a base 0.8.13 `--dev` twin (above); the formal qualification record remains open.

**Not covered, and still open.** This draft has no 0.6.1 hardware pass. 0.6.0's LCD captures come from a tester's RAM trial on a base 0.8.13 `--dev` twin; its Part/project save, Keep, removal and CPU price are not recorded for this build. MKI, `perf:audit`, incoming MIDI, dense traffic, Part changes under load, and runtime replacement while playing are not qualified. Known issue still open: AMP double-tap can flash the stock menu before SCALE/ROOT draws (#29, accepted for now). The first-step NEI extra note (#46) is fixed in software and not re-tested on a unit. Richer scales, root following and a one-note arp are not implemented.

**Migration:** after a complete legacy project load, any enabled pattern of the earlier draft assigns its Part/track to SHIFTREG
unless another generator already owns it. The lowest-numbered enabled pattern supplies that Part's old settings
when patterns disagree. The mask is written directly, preserving TRAN and copying old KEY to own SCALE/ROOT.
The saved `#SHREG_S2=1` marker (`#TURING_S2=1` before 0.6.0) and retained S2 flag prevent later legacy lines from overriding a Part choice.
MODE and register comment lines still load (their MODE applies while the Part has none); `#TURING_FIRST` is ignored and never written.

**Project lines:** Since 0.6.0 the module writes `#SHREG_` lines. Lines saved under `#TURING_` by 0.5.2 and earlier still load, and the next SAVE writes them under the new key. The key is shorter than the old one, so no saved line grows.
This is one-way: 0.5.2 and earlier do not read `#SHREG_` lines, so a project saved by 0.6.0 or later loses its phrases and WRITE centres there (its Part settings stay), and stock or an older build drops the lines on its next SAVE. Keep a copy of a project before trying this build on it.

**Old arp-MODE projects change:** stock arp MODE is forced off, including a fired step's MODE lock. Ratchets,
octave runs and stock arp note offsets are lost. Patterns sharing a Part with differing old settings also change.
KEY-only projects with matching shared settings should retain pitches; tests and exceptions are in TESTING.md.

**Stock firmware:** projects still open; stock skips the module's comment lines. The generator mask and signed-valid
arp note bytes are stock-visible: enabling the arp under stock uses a partial step mask and unusual note offsets.
Keep the arp off there. The original KEY remains available to stock. No stock code or firmware is shipped here.

Copying or clearing patterns does not copy or clear their separate registers or WRITE-centre metadata. Incoming MIDI, dense traffic,
Part changes under load, runtime replacement and removal while playing are not yet qualified; a physical reboot with 0.5.2 Kept and after its removal is reported working on one MKII.

Generator ID **42** is the saved format; do not reuse it. Five stock sites are this package's alone:
the encoder push (`0x4004ecfc`), the step evaluator (`0x4009cf4c`), PLAY's first step (`0x4009c076`),
the chord read (`0x4009fa2a`) and the end of the engine's project load (`0x40085404`). No other module
patches them, and `modules:compat` refuses one that would. `compatibility.uiClaims` names the one gesture
the module takes, **Push A on the MIDI AMP page**. Its PLAY site follows stock PLAY without taking the key,
so Play Start, which claims `key:PLAY`, installs beside it. A second generator sharing these sites needs
base hooks for them. The note-key claim precedes Arp Key Locks;
AKL's KEY and shift locks remain saved but do not transform notes while the Part chooses SHIFTREG.
Other MIDI tracks retain AKL's behavior. WRITE is available only on the uncovered main MIDI AMP page.

## Tests and measurements

Build locally with the repository's pinned Elekloader checkout; output stays outside Git:

```sh
python3.11 -B sdk/drafts/midi-shift-register/generate.py --check
npm run module:dev -- midi-shift-register --build-only --out /private/midi-shift-register.mwrm
```

This command only builds. The package format has no semantic base-version floor: admission alone
does not prove compatibility with 0.7.7 or any untested later base. The 0.6.1 retest sheet targets base 0.8.13. The 0.6.0 captures and the 31 December 2026 unit results ran on base 0.8.13, and TESTING.md records them. No formal qualification is claimed. The private `.mwrm` uses the same package format and validator as the browser USB installer on base 0.8.8. It is not in the public catalogue: use the developer build/trial tools after exact-build hardware testing is authorized. Software verification alone never installs it on a unit; the reported MKII run is in TESTING.md.

`runtime.json` contributes to `ot_midi_generators` and subscribes to `ev_midi_note_key`, `ev_modules_ready` and the base's project hooks: `ev_project_load` (a storing load resets the registers), `ev_project_line` (takes `#SHREG_` and `#TURING_` lines and declines every other), `ev_project_write` (writes its lines once a save, before stock's `PATTERN_CHANGE_AUTO_SILENCE_TRACKS` line) and `ev_project_defaults` (a new project). It subscribes at order 30, before Scale Quantizer and FM Synth, which take every call; its load, write and defaults claims do their work and decline, so those modules still run. `ev_project_reloaded` is not used: it follows RELOAD PROJECT only, and the module must know when every load has finished. The base hosts the generator page and quantizer event. On installation after a project has already loaded, the modules-ready event reads only the module's comments from `project.work`. No module-owned battery range is used.

`test_port.py` compares fixed-seed transitions with the fixed-slot oracle and unchanged LOCK/RNG/pitch mapping with the prior implementation when `TURING_REFERENCE_DIR` is supplied. Its scale check executes the shared SDK and wrapper on ColdFire; `test_runtime.py` additionally sweeps the linked, inlined note-key entry and checks WRITE ownership, commit bookkeeping and load preemption. `test_host.py` compiles the same engine for this computer and checks the unlocked pitch-spread distribution against the historical rotating model, so the LOCK curve claim stays checkable without that reference tree. `emulator_test.py` installs the `.mwrm` through the real backend of a private browser-built base on every test boot, including saved-card fresh boots. `verify_arpgen.py` adapts the existing engine tests, including the real-panel `len-prefix` sweep at LOCK 127 and 102 and `len-reload` after a LEN change; the retired FUNC expectations and WRITE private-marker comparison are documented in TESTING.md; musical assertions are retained. The old reference worktree remains unchanged.

See TESTING.md for commands, exact results and remaining gates, and HARDWARE_TEST.md for the on-unit sheet. No chip-cycle, CPU-load or audible-output claim is made for 0.6.1.

## Authorship and licences

Original implementation by pmsorhaindo, MIT (LICENSE). Modwerk's MIDI-generator host is supplied by the base. The base and its builder are GPL-3.0-or-later. The shared scale SDK credits Tim Hastie and Sam Banks; no extracted firmware
routines or tables are included. Music Thing Modular's name describes the inspiration, not an endorsed product.
This is original source, not a port of Music Thing Modular or octabam Turing code. `pmsorhaindo` is the manifest author and is listed in `.github/module-authors.json`.
[PROVENANCE.md](PROVENANCE.md) pins every source, commit and licence, records that no Music Thing CC-BY-SA or GPL source was copied, and records that `turing.c` includes the base header `modwerk_events.h` (GPL-3.0-or-later), which is not copied into this folder.

## Screens and audio

Read from the LCD of an Octatrack MKII on OS 1.40C over USB, 31 December 2026, with 0.6.0-experimental package `0552005f…` alone in a RAM trial on a base 0.8.13 `--dev` twin (`9c07f49a…`). They show the SHIFTREG chooser, the main AMP page and the SCALE/ROOT page. media/capture.json has the panel-input plan and the hash of each image. No audio preview is claimed.

| Choose the generator | Main page | Scale page |
| --- | --- | --- |
| ![MIDI NOTE SETUP with SHIFTREG highlighted below ARP](media/turing-chooser.png) | ![MODE ON, LOCK 127, LEN 4, SCAL 80, DENS 127](media/turing-main.png) | ![SCALE MAJ, ROOT C](media/turing-scale.png) |
| FUNC+SRC on a MIDI track, DOWN to SHIFTREG, YES. | AMP: MODE ON, LOCK 127 repeats the loop, LEN sets its length. | FUNC+AMP: SCALE MAJ with ROOT C gives C major. |
