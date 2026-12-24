# CUBE testing

## 0.1.1-experimental · 24 December 2026

Private CU/2 image from 99d0273d5, stock 1.40C and SDK ec729211f.
The expanded save gate is in a03d8fe8f. Two builds produced identical
1,406,117-byte MAIN OS images. BIN and SysEx round trips passed in memory.
SHA-256 `0ec93e3d9b24dadac762aabdaa7f23149d2c7e7646a4d73aa149cfd03c1a6c2b`.
No USB package. MKII hardware verification is pending.

PTCH now uses 20 cents per FLEX unit. The draft keeps the CU/2 signature.
Older CU/1 and CU/2 settings retain their bytes and play one fifth of their
former PTCH transposition. Back up first. Saving permanently converts CU/1
and drops CUBE settings on T5–T8.

- Seven stock-free tests passed. Generated sources matched GCC 16.2.0.
- The DSP host passed 33 checks. Peak cost through the seam including epoch
  entry fell from 2,445 to 1,450 cycles per block. The four-voice charge
  fell from 1,072 to 640 against 829. These are emulator estimates.
- With X moving every block, B committed by block 32. For A and B, dropping
  chunk 5 or the commit left the previous complete cycle intact until block
  186 (limit 203, counting received blocks from zero). Duplicating either
  record produced the correct front by block 76. Both dirty seeds matched.

All 291 checks in `verify_static.py` passed on the rebuilt image.

| Step | Passed | Observation |
|---|---:|---|
| switch | 5 | On a cold boot, CUBE Y 127, Z 0 left both FLEX fields zero. Switching Parts during PLAY advanced 2,620 then 2,621 frames. All four stems sounded, including the 1.5 kHz FLEX recording. |
| intervals | 11 | PTCH 64 → 124 gave 12.0001 semitones, TRIG13 → 14 gave 1.0001 and emulated MIDI notes 84 → 96 gave 12.0001. |
| live | 12 | Both live SRC copies and SETUP matched in both directions stopped and playing. The CUBE record updated on CUBE and stayed frozen on FLEX. |
| part | 19 | Corrupt CU/1 and CU/2 repaired and validated twice. Stock accepted the repaired Parts unchanged and rejected both negative controls. |
| dspmem | 4 | All 444 program words and both seam words matched. Stock code elsewhere was unchanged apart from the four runtime words listed below. |
| cubefx | 19 | T1–T4 with FILTER into SPRING, PLATE, DARK and DELAY kept eight full active cycles intact in two captures. All sources and both MAIN channels sounded. |
| ui | 26 | All controls and UNI target, PMTR drawing difference and continued rendering after exit. |
| four, clock | 6 | All eight stems active. Four CUBE pitches. Default C4 at 262 Hz and 535 internal ticks in two seconds. |
| save | 10 | SAVE and RELOAD restored T1 and T3. Stock opened both as FLEX. A RATE edit saved on stock returned as X on a fresh CUBE project load. |
| fx, fxid | 120 | Both choosers matched stock, including SPRING REV. All tested selections stored stock’s bytes. |
| fxaudio | 59 | THRU on both cores differed by at most 1 LSB on repeatable rows and 0.46 dB on timing-dependent rows. Row 1 MAIN R stayed quiet in all three runs. No decay-envelope comparison. |

The same switch gate on ee66e59ba failed the stock-state check (voice
0xff, retrig count 0x7f00). Frames and all four stems continued there too.
The emulator reproduced the stale state, without a permanent core 1 hang.

### MKII checklist · not tested

- Use a qualified private hardware build and disposable backed-up projects.
  Do not flash the emulator image. Check CU/1 conversion, Part and project
  reload, cold start, track copy/paste and a stock save followed by reopening.
- Start on CUBE with Y 127, Z 0. Switch to a sampled FLEX Part during PLAY.
  Check T1–T4 for stalls. Repeat FLEX ↔ CUBE stopped and playing.
- Check external MIDI clock, notes, adjacent CHROMATIC keys, SRC locks and
  LFO sweeps. Listen to B while X moves, with effects on all four tracks.
- Check muted-track leakage into MAIN and stuck left/right or silent output
  during long sweeps and Part changes. The emulator cannot model DMA contention.
- Time ColdFire render and total frame load with four moving voices, idle
  refreshes, heavy FX and split trigs. Record peaks, mean and skipped frames
  against a matched stock project. Check panel response and audio dropouts.

## 0.1.0-experimental · 24 December 2026

Private 1.40C MAIN OS from CUBE revision 3a9602f09, built with the SDK at
ec729211f (Modwerk 0.8.10),
SHA-256 `f473c15fa59c5f6bf34526408ead30bcf05b479ee12117eb5fdeffd278f9f1a2`.
This is a standalone emulator image. The USB base and its runtime packages
are outside this test. MKII hardware verification is pending.

- `python3 -B sdk/drafts/cube/test_cube.py -v` passed all five stock-free tests.
- `generate.py --check` matched all three generated sources with m68k-elf-gcc 16.2.0.
- `verify.py dsp` passed 21 checks, including agreement with the model and
  identical output from clean memory and two different starting patterns.
  After initialisation, the worst 16-sample block took 1,396 emulator cycles.
  Charging 154 cycles per sample per voice gives 616 for four against the
  estimated 829 available on core 1. This is not a hardware timing measurement.
- `build_static.py` verified BIN and SysEx in memory. Three builds
  produced identical 1,405,587-byte MAIN OS images.
- `verify_static.py part` passed 13 checks. The unmodified 1.40C Part validator
  had rejected the previous CU/1 defaults and maxima. The migration preserved
  all 18 controls and the UNI target on three synthetic CU/1 Parts. The stock
  emulator accepted CU/2 defaults and both endpoints (including FLEX pitch
  4 and 124) without changing them. It rejected invalid pitch 0 and FINE 64
  in FLEX SETUP slot A. Both formats reverted to FLEX on T6. These tests
  cover Part bytes. Power cycles and complete older projects are untested.
- `verify_static.py dspmem` passed four checks. Core 0 retained stock program
  memory. Core 1 added 459 words at P:0x1d9f and changed the two seam words.
  The comparison excludes the four stock runtime words listed below.
- `verify_static.py ui,four,save,clock` passed 38 checks. The panel test
  covered all 18 controls and the UNI target. T1–T4 played four different
  pitches alongside THRU on T5–T8. SAVE and RELOAD restored the two edited
  tracks, their signatures and the target. At defaults T1 played at 262 Hz.
  The clock test counted 535 sequencer ticks in two seconds.
- `verify_static.py fx` passed 24 checks. On T1, T4, T5 and T8 both effect
  choosers matched stock row for row (FX1 11, FX2 15, including NONE).
  Selections on T1, T2, T5 and T6 stored stock's bytes, including SPRING REV.
- `verify_static.py fxid` passed 96 checks. Every non-NONE row on T3, T4,
  T7 and T8 stored the same effect ID as stock.
- `verify_static.py fxaudio` passed 58 checks against stock and a delayed
  stock control. MAIN stayed within two LSB on repeatable rows. The largest
  level difference on timing-dependent rows was 0.46 dB (limit 1 dB).

All 233 emulator checks passed. No MKII hardware, USB installation, power
cycle, live MIDI, parameter locks or actual LFO modulation were tested. The emulator checks LFO names only.
The old-format tests use constructed Parts, not a customer's project.

## Historical results from the previous static build

The build tested is `OCTATRACK_CUBE_PR`: `make image REMIX=cube` on this branch, static-stock,
built from the tester's own 1.40C. Its MAIN OS sha1 is in the pull request. Everything below ran
in the emulator (`ot_emu`, the ColdFire port with both DSP cores) or in `cube_host`. Nothing in
this file was observed on hardware.

### Gates

| Command | What it shows | Result |
|---|---|---|
| `python3 modules/cube/verify.py dsp` | The engine (`cube_voice.asm`) against `cube_model.py`, word for word: every patch, both voices, trig split, SYNC HARD, TONE, LINK, LAW, the epoch init from garbage memory, and the worst-case cycles through the seam | 21 PASS |
| `verify_static.py fx IMAGE ELF STOCK` | The FX1 and FX2 choosers of T1, T4, T5 and T8 draw row for row what stock 1.40C draws. Each row picked on FX1 (T1, T5) and FX2 (T2, T6) stores stock's bytes | 24 PASS (FX1 11 rows, FX2 15 rows; SPRING REV 0x15) |
| `verify_static.py fxaudio …` | The same rows stepped on THRU tracks of both cores, with each effect's six knobs turned off their defaults, compared on MAIN (after the effects) with stock and with a stock control run 2.3 s later. Rows stock repeats within 2 LSB of itself (rows 0, 2-4 and 7-9) must match within 2 LSB. Rows that depend on start timing (row 1 FILTER with its knobs moved, PHASER, FLANGER, row 10, DELAY, PLATE, SPRING, DARK) must match within 1 dB of level. On stock, every row changes MAIN from all-NONE | 58 PASS |
| `verify_static.py dspmem …` | The P memory both DSP cores booted. Core 0 is stock's word for word, and core 1 is stock's except the seam's two words, with CUBE's 459 above P:0x1d9f. Stock's own run-time P words (A 0x58c/0x59b, B 0x371/0x380) are not compared | 4 PASS |
| `verify_static.py fxid …` | Each chooser row picked on T3, T4, T7 and T8 stores the id stock stores | 96 PASS |
| `verify_static.py ui …` | Machine lists: six rows on T1, stock's five on T5 (screens identical to stock), and no CUBE reachable on T5/T8. A CUBE signature planted on T6 reverts to FLEX. CUBE's defaults reach the live SETUP copy before any PLAY. SRC `PTCH FM MIX / X Y Z`, OSC B `BPCH LAW LINK / BX BY BZ`, SETUP `FINE OCT UNI / TONE MORPH SYNC`: each knob moves only its own byte. Single presses toggle SRC and OSC B and never open SETUP; a double press and FUNC+SRC open SETUP. The UNI push cycles B -> BOTH -> A -> B. UNI on A, B and BOTH moves the matching increments in the control record (BOTH: A down, B up), and the renders differ. The strip letter differs from FLEX's in a glyph-sized box. LFO PMTR draws CUBE's names | 26 PASS |
| `verify_static.py four …` | CUBE on T1-T4 and THRU on T5-T8 together: every stem sounds, four different pitches, and the sequencer tick runs | 4 PASS |
| `verify_static.py save …` | SAVE, change, RELOAD on a writable card brings back T1's and T3's CUBE bytes and T1's UNI target. FLEX restores FLEX's bytes. The bank file carries the signature | 6 PASS |
| `verify_static.py clock …` | T1 at defaults plays C4, and frames and ticks run | 2 PASS |

Screens and WAVs from the gate are written outside Git (`$CUBE_SHOTS`). They are renders of the
firmware's screen and are never committed.

Measured levels on the timing-dependent rows: the louder channel is within 0.05 dB of stock (the
control 0.02 dB). The quiet left channel of DELAY, PLATE, SPRING and DARK (tail only, rms 220-570)
is 0.11-0.68 dB above stock's, where the control is 0.04-0.24 dB. Both go the same way, and the
build boots later than stock through the loader, which points to timing in the tails. This is not
proven.

A per-track stem comparison was tried first and dropped. `ot_emu`'s track stems come before the
effects (on stock, a reverb changes T2's stem by at most 5 LSB), so matching them proves nothing
about the effects.

### Not tested

- Hardware: everything, in this build. CUBE1, a loader build of the same engine, was listened to
  on a unit.
- Parameter locks and LFO modulation of CUBE's parameters (only the PMTR names are checked).
- Pasting a CUBE track onto T5-T8 through the panel's copy/paste. The gate plants the signature
  directly.
- CUBE1 projects loaded into this build.
- External MIDI and clock beside CUBE, beyond the tick check.
