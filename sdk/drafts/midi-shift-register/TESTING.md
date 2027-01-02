# MIDI Shift Register 0.6.1-experimental — Modwerk base 0.8.13

## Live LEN edits, 2 January 2027

**Software only.** No unit, USB, listening, timing or physical persistence test on
this version. The 31 December hardware report below belongs to 0.6.0.
Candidate `aaeb57901d78baa7fc9d702991d4d9fafe9343441196d7c595480cc3a9852b8b`
is 23,200 B, including 21,664 B code/data. BSS is 162,416 B. Base 0.8.13
identity `027aa40c9bd6153f…` is unchanged.

Phase means the next slot. A state with stored length zero is unpositioned
and starts at zero. Otherwise the next evaluation takes phase modulo the
final LEN, then advances once. The value comes from phase minus one after
the advance, or LEN minus one at wrap. Intervening knob edits do no work.
Pattern step zero stores the pre-step bits as the anchor without resetting a
continuous pass. PLAY uses that anchor from zero. A discontinuity uses the
pattern step modulo LEN. WRITE copies the live state or starts from the
stopped anchor, with no flips and no live advance.

- Host regressions check index, period and bits for growth, shortening,
  exact and multiple wraps, and a one-detent-per-note 8 → 16 sweep. Against
  the original `96e09322c`, five jump cases and the sweep failed as expected.
- Linked ColdFire checks cover several edits before one evaluation, the full
  WRITE bar against playback, a pattern wrap and a stopped edit before PLAY.
  With SCAL 0, changing SCALE from C major to C minor kept phase moving
  and quantized the very next MIDI 64 to 63. No SCALE code changed.
- The adapter's `short-len` check compares the continuous stream including
  queued notes, with and without the four-step NOTE offsets from #64. It
  also checks phase after every detent from 8 to 16. `len-prefix` checks
  settled rotations and `len-reload` checks LOCK 102, SAVE and RELOAD.
- DENS remains live at LOCK 127. The existing `density` check requires
  more attacks at 100 than 64 during locked playback. Freezing gates
  needs a decision on when a pending edit takes effect.

From the module directory, `python3 -B generate.py --check` passed and
`python3 -B -m unittest discover` ran 91 tests with zero failures and one
optional reference skip. Repeating with `TURING_REFERENCE_DIR` pointing
to the historical engine from `db31b5c8e` passed all 91. From the repository
root, `npm run modules:check -- --base d2779f726` passed and the draft
doctor's experimental checks were green. Release qualification remains open.

## Previous package · 0.6.0-experimental

Nina tested this package on an Octatrack MKII running OS 1.40C on
31 December 2026 ([#35](https://github.com/pmsorhaindo/modwerk/issues/35)).
The release base ran the RAM trial and rolled back cleanly. The development
twin ran the MIDI and panel checks, including short loops and WRITE.
This is a functional hardware report. The draft still needs a formal CPU
measurement and qualification before catalogue listing.

## Tested package and software checks

`midi-shift-register.mwrm` (23,160 B), module `55c52567`, SHA-256
`0552005fa80eb5ab28c76726bfc885e8e61c6d2ff8da8601a508dc77e91fde88`.
The package contains 21,624 B of code/data, 162,416 B of BSS, 251 relocations,
7 populated hooks and 5 stock-code sites. The rebuild at `b11585417` was
byte-identical to Nina's package.

The [full adapter-emulator run](https://github.com/pmsorhaindo/modwerk/pull/65#issuecomment-8308657036)
on `d13a6cb7c` (same tree as squash commit `b11585417`) finished with
**367 PASS, 0 FAIL, exit 0**, including all 14 `short-len` checks.
Python unittest discovery ran 86 tests with 0 failures and 1 skip
(the reference oracle). `generate.py --check` passed.

## MKII hardware, 31 December 2026

**Release base `027aa40c9bd6153f…`.** The trial inventory showed MIDI Shift
Register active alongside Mute Modes and Mini Verb. The interrupted trial
logged 0 crashes, stalls, freezes or skipped tracks during transfer. Rollback
returned the base to normal and left only Mute Modes and Mini Verb, both free
for removal or update. See `release-trial.log`, `release-trial-inventory.txt`
and `release-post-rollback-inventory.txt` from run `20261231-113120`.

**Development twin `9c07f49a84d45532…`.** MIDI Shift Register ran alone.
The LCD captures show SHIFTREG in MIDI NOTE SETUP, the main controls on AMP
and SCALE/ROOT on FUNC+AMP. Undo left the trial inventory empty.

- **MODE OFF** — T2, channel 5, played the same 23 notes before and after
  enabling the generator, repeating `39 38 60 51`. Both captures had 23
  note-offs and no hanging notes (`midi-clean-results.json`).
- **NOTE centre and SCALE/ROOT (#30)** — The first T2 attempt gave 48
  instead of 61 with SCALE OFF. Nina repeated the check on fresh T4,
  channel 7, with SCAL 0, LOCK 127 and DENS 127. NOTE 61 stayed
  at 61 with SCALE OFF for both C and D. MAJ gave 60 in C and 61 in D.
  NOTE 64 gave 63 in C MIN. All 12 recorded attacks per setting agreed
  (`s30-results.json`).
- **[Short LEN retest](https://github.com/pmsorhaindo/modwerk/issues/64#issuecomment-8257725208)**
  — T1 on C01 had a four-step NOTE lock pattern. Nina cleared the locks to
  leave C#3 throughout and recorded 450 channel 1 note-ons at 80 BPM, LOCK 127,
  DENS 127 and SCAL 64, counting only the Octatrack port. After queued notes
  at each change, the minimum period matched LEN at every length below.
- **[WRITE retest](https://github.com/pmsorhaindo/modwerk/issues/64#issuecomment-8258639256)**
  — At LEN 4 on C01, WRITE stored `59 43 52 53` four times as NOTE locks
  across all 16 steps. MODE OFF played those notes. MODE ON at LEN 4 was
  identical, with no double shift. The repeated sweep at 16:26–16:28 CET
  reproduced every period and prefix below. The first sweep selected
  unintended lengths and is excluded.

| LEN | Settled period before and after WRITE | Notes from slot zero |
| --- | --- | --- |
| 2 | 2 | `59 43` |
| 3 | 3 | `59 43 52` |
| 4 | 4 | `59 43 52 53` |
| 5 | 5 | `59 43 52 53 60` |
| 6 | 6 | `59 43 52 53 60 53` |
| 7 | 7 | `59 43 52 53 60 53 45` |

**Raw frame and health readings.** Both sets of section 11 logs recorded
0 stalls, errors and skipped frames. The table uses the second frame-interrupt
reading in each file (about 22,400 frames). Health snapshots show stopped
transport. These percentages cover the whole frame interrupt and cannot
establish the module's incremental cost.

| Saved condition | `sec11-*.txt` | `sec11v2-*.txt` |
| --- | --- | --- |
| unused, runs 1–3 | 27.8% each | 27.6% each |
| active1, runs 1–3 | 27.6% each | 27.6% each |
| curve 2 / 3 / 4 | 27.6 / 27.7 / 27.6% | 27.6 / 27.6 / 27.7% |
| admit C01 / C02 | 27.6 / 28.4% | 27.7 / 28.4% |

## Still open for catalogue listing ([#36](https://github.com/pmsorhaindo/modwerk/issues/36))

- Measure this package on a physical unit with `npm run device:price -- --write`.
  The existing `evidence/cpu-price.json` and `resources.cpuPrice` describe
  0.5.2 on base 0.8.8. No cycle scan for this module was found in the saved
  run. Complete the missing measurements and procedure evidence before
  generating `tests.qualification` with `npm run module:qualify`.
- Project save/reload through the new hooks and Keep across a power cycle
  still need hardware confirmation on this package. The earlier 0.5.2 tests
  do not cover them. MKI remains untested. The 0.5.2 catalogue LCD captures
  were replaced with the 31 December 2026 0.6.0 captures.
- Resolve the staged host test failure. `npm run module:doctor -- --draft --release midi-shift-register`
  runs `test_package_files.py` one directory deeper than direct discovery.
  In `verify_arpgen.py`, `battery_unchanged_outside_base` uses `HERE.parents[2]`,
  so the staged copy looks for `sdk/sdk/machines/octatrack/battery-ram.json`.
  The helper needs repository-root discovery as in `emulator_test.py`.
- Claim `octatrack/midi-shift-register` on modwerk.app and supply
  `public/module-sleeves/midi-shift-register.svg`.
- Promote the qualified draft and register its package. At this revision
  `npm run module:list` handles DSP and hybrid FX2 effects only. Follow
  [Octatrack step 4](../../../docs/ADD_A_MODULE.md#octatrack) for the manual
  ColdFire listing, isolated Docker build via `scripts/build-modules-isolated.sh`
  and development import (`npm run modules:import -- --development`).

## Original short LEN and NOTE centre analysis (#64), 31 December 2026

Software analysis before the cleared-locks retest above, baseline `82e1d4e34`,
same package, base 0.8.13 (`MAIN.raw` SHA-256 `acdc9d41e00508b3…`).

The reported 80 BPM take has a four-step pitch movement of 0, +7, −2, +8
semitones relative to the first phase. Subtracting it from channel 1 attacks
(velocity > 0) gives the same prefix at each LEN. The host model and linked
ColdFire record builder with synthetic NOTE locks matched 439 of 440 attacks,
including the turns. The first note was 51 instead of 48. MIDI alone cannot
identify the source of the four-step movement on the unit.

`test_short_locked_note_period_and_prefix` and the adapter's `--runs short-len`
use a synthetic register with distinguishable periods. At a constant NOTE both
passed on the reported code at LOCK 127, DENS 127 and SCAL 64. Each LEN from
2 through 8 had that exact minimum period and kept the shorter prefix.
With a repeating pattern of NOTE centres 48, 55, 46, 56, the same adapter
run reproduced periods 4, 12, 4, 20, 12 and 28 at LEN 2–7. The prefix still
matched after subtracting the known offsets. The test decodes MIDI from
START because running status spans LEN turns.

The older rotating engine (`db31b5c8e`) failed the host prefix check at all
seven lengths, starting with `[47, 48] != [48, 47]`. No engine change.

## First-rest NEI on the initial PLAY step (#46), 22 December 2026

Software only. The first-step evaluator had marked a Turing track's condition
true before PLAY applied the DENS gate, so a neighbour NEI trig could fire on
step 0 when that step was a rest. STOP now publishes the previewed gate.
PLAY goes through the tracks in order and re-evaluates a first step only
when its condition is NEI or !NEI and the previous track's result changed
since STOP: a stock track's event and record, or, before an enabled track
builds its first-step record, the stock event and conditional NOTE/CC
locks it keeps. Any other condition keeps the STOP look-ahead, so a
percentage, PRE or 1ST is not drawn twice. A track previewed ON at STOP
and OFF at PLAY gets back the result stock gave it at STOP, without a
second evaluation. Refresh starts `EV_EVENT` at 0, because stock writes
nothing when a condition fails, keeps the first-step timing offset, and
copies repeats and interval only with a trig. STOP preview does not take
the PLAY boot seed. `test_runtime.py` covers the issue fixture at DENS 64
(first rest), DENS 0 and DENS 127, adjacent enabled NEI locks in both
directions (`test_play_refreshes_neighbour_nei_locks_on_an_enabled_track`,
`test_turing_neighbour_nei_locks_follow_the_play_gate`, NEI and !NEI),
neighbours with conditions that ignore it not evaluated again, ON and OFF
(`test_play_does_not_reevaluate_a_condition_that_ignores_the_neighbour`,
`test_play_does_not_evaluate_unrelated_neighbour_conditions_again`: none,
FILL, PRE, !PRE, 1ST, percentages and a ratio), a track switched OFF
before PLAY keeping stock's STOP result
(`test_turing_track_turned_off_before_play_keeps_stocks_stop_result`),
MODE OFF PLAY leaving the first-step buffer alone, and a seeded cell with
RNG 0 staying unseeded at STOP. The last three named tests fail on
`6b131a1`'s `turing.s` (21 subtests). The neighbour's first step carries
a nonzero timing word, so PLAY refresh must leave `EV_EVENT` 0 and
restore `EV_TIMING`. When an enabled track's Turing step rests, PLAY
publishes the refreshed stock event too: a trigless trig with its CC lock,
repeats, interval and timing, or a note trig as a lock trig of one repeat
with its interval and timing; `5bb4a68`'s `turing.s` dropped the trigless
trig and kept STOP's timing (4 subtests of
`test_resting_turing_neighbour_publishes_refreshed_conditional_trigs`).
The neighbour stub now inverts for !NEI, and the fixture keeps one stub
across subtests. That session did not test #46 on a unit. The Mac ColdFire
emulator pass reported then covered the previous head `6b131a1`.

Linux, Node 24.24.0, Python 3.12 with Unicorn 2.1.4, m68k-elf GCC 16.2.0.
No OS file, emulator or unit.

| Gate | Result |
| --- | --- |
| `generate.py --check` | PASS |
| `test_runtime.py` | PASS, 37 tests (Python 3.15, Unicorn 2.1.4), including `test_first_play_step_nei_follows_the_dens_gate`, the six neighbour-refresh regressions above and `test_stop_preview_does_not_take_the_boot_seed` |
| `test_host.py`, `test_package_files.py`, `test_port.py`, `test_import.py`, `test_generator_id.py`, `test_midi_flood.py` | PASS; `test_port.py` oracle skipped (`TURING_REFERENCE_DIR` absent) |
| `module:doctor -- --draft midi-shift-register` | exit 0; experimental lines green, including cross-compatibility |
| `module-compat.py --with midi-shift-register` | exit 1 alone: a draft has no `sdk/octabam/modules/midi-shift-register/` until the doctor stages it; the same check through the doctor passed |
| build | `module:dev -- midi-shift-register --build-only` (macOS, Node 24.13.1, m68k-elf GCC 16.2.0, Unicorn 2.1.4): module `55c52567`, 21624 bytes of code and data, 162416 of bss, 7 hooks, 5 stock-code sites; package 23160 bytes, SHA-256 `0552005fa80eb5ab28c76726bfc885e8e61c6d2ff8da8601a508dc77e91fde88` |
| `verify.py` density_run `#46` | not run: no OS file. A 15/15 emulator pass was reported on `6b131a1` only |

Edge cases:

| Case | Why this change makes it a risk | How run | Result |
| --- | --- | --- | --- |
| DENS 64 first-step rest, T2 NEI, STOP then PLAY | slot -1 used to publish true before the gate | `test_runtime.py` issue fixture | pass |
| DENS 0 and DENS 127 first PLAY step | neighbour NEI must stay silent or fire with T1 | same linked test | pass |
| DENS 127 STOP, DENS 64 while stopped, PLAY | PLAY must refresh T2 after the new gate | same linked test | pass |
| T2 MODE ON with NEI/!NEI, T1 rest at STOP and note at PLAY, and back | T2's conditional NOTE/CC locks must follow PLAY's gate | `test_turing_neighbour_nei_locks_follow_the_play_gate` | pass |
| T2 MODE ON at DENS 0 with NEI/!NEI, trigless (25) or note (29) trig, timing 336, repeats 3, interval 7 | a resting Turing step must publish the refreshed trig, not drop it or keep STOP's timing | `test_resting_turing_neighbour_publishes_refreshed_conditional_trigs` | pass |
| T1's gate changes, T2 has a percentage, PRE, 1ST, FILL or ratio | a second evaluation would draw again | `test_play_does_not_evaluate_unrelated_neighbour_conditions_again` | pass |
| T1 previewed ON at STOP, MODE OFF before PLAY | its result must be stock's, without a second draw | `test_turing_track_turned_off_before_play_keeps_stocks_stop_result` | pass |
| Neighbour first step with nonzero timing | refresh must write `EV_TIMING`, not `EV_EVENT` | same linked test, timing 336 | pass |
| Adjacent enabled tracks, T2 NEI | T2 locks must follow the PLAY-time T1 gate | `test_play_refreshes_neighbour_nei_locks_on_an_enabled_track` | pass |
| Stock T2 with a non-NEI condition | a T1 gate change must not evaluate T2 again | `test_play_does_not_reevaluate_a_condition_that_ignores_the_neighbour` | pass |
| MODE OFF then PLAY | PLAY must leave an unchanged stock first step alone | `test_off_then_on_restarts_from_the_anchor_and_play_gives_the_turing_step` | pass |
| Seeded cell, session unseeded, RNG 0, STOP | preview must not take the PLAY boot seed | `test_stop_preview_does_not_take_the_boot_seed` | pass |
| Same fixture on the emulator wire | firmware scheduling of slot -1 and PLAY copy | `verify.py` density_run | not run: no OS file |
| Same fixture on a unit | only hardware qualifies the package | checklist step 0 then the issue repro | not run: no unit in this session |

## Docs and metadata prep, 22 December 2026

Software only, no unit. README sections, a four-step tutorial matching the
0.6.0-experimental manifest usage lines, draft `CHANGELOG.json` notes, the
original thumbnail and the draft sleeve recipe were aligned. At the time,
`hardwareStatus` was `historical`. The three MKII LCD files and `media/capture.json`
still document 0.5.2 and show TURING. The `pmsorhaindo` entry in
`.github/module-authors.json` belongs in the first-release pull request.
`src/community/module-changelogs/`
and `public/module-sleeves/` wait until the module is listed.

A later review pass kept the sleeve and thumbnail on sequencing ink `#138a7a`
(`libraryClassification` maps family Sequencing to that category), extended the
paper grain to the full `-200 -39 700 250` viewBox, and expanded the tutorial
with PLAY, LOCK, LEN, SCALE and bypass detail. Release notes still leave unit
test status to this file: listing rejects “run on a unit” lines.

## 0.6.0 rename and project hooks, 20 December 2026

Software only: Linux, Node 24.24.0, Python 3.12.3 with Unicorn 2.1.4, no OS
file, emulator or unit. It answers `modwerk-maintenance-bot`'s review of the draft.

**Project hooks.** The private detours on the loader's entry (0x400866ee), its
next line (0x4008822a), the writer (0x400888d2) and the defaults (0x40025ad4)
are gone. `runtime.json` subscribes `tm_take_project_load`, `_line`, `_write` and
`_defaults` (`hooks.s`) to `ev_project_load`, `ev_project_line`,
`ev_project_write` and `ev_project_defaults` at order 30, before FM Synth (40)
and Scale Quantizer (50), which take every call. Load (on the storing pass
only), write and defaults do their work in the claim and return 0, so later
records and stock still run; the line claim takes only `#SHREG_` and `#TURING_`
lines, reads them and goes on to the loader's next line (0x40088224), as Track
Trig Mode does. The detour on the end of the engine's load (0x40085404) stays:
a storing load holds every track OFF until it runs (`tm_config`), and no base
hook reports that point; `ev_project_reloaded` follows RELOAD PROJECT only.
`manifest.py` keeps 0x4009fa2a, 0x4009cf4c, 0x4009c076, 0x40085404 and
0x4004ecfc, and 0x4009fb58, which `ev_midi_note_key` replaces.
`docs/OCTATRACK_API.md` says each project take hook serves one module; Track
Trig Mode and this module decline the calls they don't take, so that line is out of date.

**Name.** id `midi-shift-register`, key MIDI SHIFT REGISTER, generator label and
page title SHIFTREG (8 characters, the label's limit; 32 px at the chooser's
4 px pitch inside its x 3–50 window, measured on `media/turing-chooser.png`).
Generator ID 42 is unchanged, so Parts saved by 0.5.2 still choose it. Project
lines are written as `#SHREG_…`; `#TURING_…` lines still load and are written
under the new key on the next save (`test_legacy_turing_lines_load_and_save_under_the_new_key`).
The new key is shorter, so no line grows. The module's display name is 19
characters; `module:dev` cuts a package name to 15 unless `unitName` is set in
`src/engine/assets/octatrack-module-packages.json`, which is outside this draft.

**UI claims.** `compatibility.uiClaims` stays `key:PUSHA@MIDI AMP`. The step
evaluator, chord and project-end sites are code, not gestures, and the claim
schema cannot name them; `modules:compat` guards them by byte range, and no
other module patches them. The PLAY site follows stock PLAY without taking the
key. Claiming `key:PLAY` clashed with Play Start (`module:doctor`), which does
take the key, and would have kept the two apart with no evidence that they conflict.

| Gate | Result |
| --- | --- |
| `generate.py --check` | PASS |
| `test_runtime.py` | PASS, 29 tests; three new ones drive the take records through the base dispatcher's frame (claim offsets, the storing pass, d2–d7/a2–a6 kept, the line entry's return to 0x40088224) and the old-key load. Moving the write's `a2` offset, either pass flag, or making the line claim take every line fails them |
| `test_port.py` | PASS, 2 tests, the oracle skipped (`TURING_REFERENCE_DIR` absent) |
| `test_import.py`, `test_generator_id.py`, `test_midi_flood.py` | PASS, 1, 1 and 22 tests |
| `module:doctor -- --draft midi-shift-register` | exit 0; cross-compatibility green beside every active module; `○` release lines only, CPU price among them (the reading is 0.5.2's) |
| `module-qualify.mjs midi-shift-register --draft --check` | exit 1: `evidence/cpu-price.json` is for 0.5.2-experimental. Correct until the unit measures 0.6.0 |
| `perf:audit` | no record: it judges measured cycles and a `cfmeter.py` load capture, which need the OS file and emulator or a unit |
| build | `module:dev -- midi-shift-register --build-only`: 20348 bytes of code and data, 162416 of bss, 7 hooks, 5 stock-code sites, SHA-256 `b7b00dbacc21f258a9d5a556402d681e8a07477e5af4af7459af4104123dbbf8` |
| `verify.py`, `verify_beta.py`, `verify_arpgen.py`, `emulator_test.py` | not run (no OS file); their symbol prefix is now `midi-shift-register:` |

**Harness fixes, 22 December 2026** (no module code changed, so the package above is the same):

- `verify_beta.py` still expected 0.5.2's nine patched sites and would have stopped at the first install; it now expects
  this build's five, and `test_package_files.py` holds that number to `manifest.py` and `runtime.json`.
- The old-project fixtures (`oldlines`, `lifecycle`, `projectchange`) dropped only `#TURING_` lines from the project they
  rewrite. 0.6.0 saves `#SHREG_` lines, and a `#SHREG_S2=1` left there says the project was already migrated. They now
  drop both.
- `midi_flood.py` names a missing bridge or a bad `--bridge` instead of ending in a traceback.
- New `test_host.py` (10 tests, needs only `cc`) and `test_package_files.py` (6 tests, text only).

These emulator gates were corrected by reading, not run: this computer has no OS file, emulator or ColdFire
toolchain. On it (Linux, Python 3.13.5, Node 24.24.0) `test_host.py`, `test_package_files.py`, `test_import.py`,
`test_generator_id.py` and `test_midi_flood.py` (23) pass; `test_runtime.py` and `test_port.py` skip all their tests.

**PR #45 ear-checks and README wording, 22 December 2026** (no module code
changed). Issue #48 adds the locked-LEN listening list to the on-unit pack.

- [HARDWARE_TEST.md](HARDWARE_TEST.md) is the runnable sheet: checklist
  steps 0–7 plus ear-checks 8–11, each with a Pass / Fail / Not tested field.
- README overview now describes a 64-bit fixed-slot store. The module name
  stays MIDI Shift Register (0.6.0); Music Thing Modular's hardware remains
  the inspiration, without calling this engine a shift register.
- `test_host.py` adds the unlocked pitch-spread distribution check against
  `verify.LegacyModel` (LEN 2/7/8/16/32/64, LOCK 0/25/64) and the LOCK 102
  jump 16→3→16. `verify_arpgen.py` keeps `len-prefix` (LOCK 127 and 102)
  and adds `len-reload`: LOCK 102, LEN 16→3→16, SAVE, LEN 2, RELOAD PROJECT.

Software only, this computer: Linux, Node 24.24.0, Python 3.12.3, host `cc`,
Unicorn 2.1.4, m68k-elf GCC 16.2.0 and binutils 2.47. No OS file, emulator
or unit.

| Gate | Result |
| --- | --- |
| `generate.py --check` | PASS: `turing.s` matches the MCF54455 source |
| `test_host.py` | PASS, 11 tests. Unlocked pitch spread over 1,000 passes: every slot at least 18 pitches and mean spread at least 85% of `LegacyModel`. LEN 16 LOCK 25: min/mean 20/22.9, legacy 25/25.0 |
| `test_package_files.py` | PASS, 8 tests, including README fixed-slot wording and HARDWARE_TEST.md ear-checks 8–11 |
| `test_runtime.py` | PASS, 29 tests, linked ColdFire under Unicorn |
| `test_port.py` | PASS, 1 test (shared-scale wrapper, 4,680 cases); the oracle skipped (`TURING_REFERENCE_DIR` absent) |
| `test_import.py`, `test_generator_id.py`, `test_midi_flood.py` | PASS, 1, 1 and 23 tests |
| `module:doctor -- --draft midi-shift-register` | exit 0; experimental lines green, host tests 7 files pass with the oracle skip; board off |
| `module-compat.py --with midi-shift-register` | exit 0 beside 89 active modules, after the draft is staged as `module:doctor --draft` stages it. Run alone it exits 1: a draft has no `sdk/octabam/modules/midi-shift-register/manifest.py` until that copy exists |
| `verify_arpgen.py` `len-prefix`, `len-reload` | not run (no OS file or emulator) |
| Hardware ear-checks 8–11 | not tested in this session |

**Outstanding on 20 December for package `b7b00dba…`** (see the current
report above for the later package):

- step 0 with the package above, its SHA-256 and the base identity;
- steps 3 and 4, Part and project save/reload, now through the base's hooks;
- loading a project saved by 0.5.2 (`#TURING_` lines): its phrase, MODE and
  WRITE trigs return, and the next save writes `#SHREG_` lines;
- step 5, Keep and power cycle, and step 6, removal;
- ear-checks 8–11: LEN 2→16→2 at LOCK 127, LOCK 102 including 16→3→16 and
  reload after a LEN change, LOCK 64 at LEN 16, locked LEN ≥ 8 texture;
- a full `test:procedure` on this package and `device:price` for 0.6.0;
- the three LCD captures again, since the chooser and page now say SHIFTREG;
- with Scale Quantizer or FM Synth installed, their project lines still save
  and load beside this module's.

## 0.5.2 on the unit

**Reported passing checklist steps 0 to 6 on an MKII on 0.8.8**
([the run on 20 December](#unit-run-on-20-december-2026--mkii-base-088-build-cedd1ec0a):
source `cedd1ec0a`, package `ab26f21b…`), removal included, with the CPU
price written by `device:price --write` on a `--dev` twin of the base
(`evidence/cpu-price.json`), and `test:procedure` passed on source
`81a1313b0` ([below](#test-procedure-on-20-december-2026--mkii-base-088-commit-81a1313b0)),
LCD captures included. MKI, `perf:audit` and the formal qualification record,
a RAM trial's Undo and the emulator gates on `cedd1ec0a` are still open. Target base 0.8.8, identity
`577e17475cc5c781dc304eda570b8a1ca02e0349c808d683ef2ac4e0bfbe05d1`
(`sdk/machines/octatrack/base-versions.json`), stock OS 1.40C. Module code
changed after review round 1 below only when MODE moved into the Part
(`7c2f7e47b`). The audit and gates in this section are software
observations on 20 December 2026, on Linux with no OS file, emulator or unit.

## Upstream-readiness audit of 0.5.2 (software only)

**Hooks.** Turing uses the base's shared generator host and note-key event:

- `runtime.json` contributes one `struct modwerk_midi_generator`,
  `tm_generator` (`turing.c:1179-1181`: label TURING, ID 42, ARP page only),
  to `ot_midi_generators` at order 30, the order HOOKS.md gives a first
  generator. NOTE SETUP's list, double-tap TRACK, the FUNC+AMP page flip and
  the page's keys and encoders belong to the base (`midi_generators.c`).
  Turing draws nothing there itself.
- `ev_midi_note_key` at order 20, `replaces: tm_note_key_entry`, so the
  package does not patch 0x4009fb58 itself. `tm_note_claims` claims only
  tracks whose Part chooses TURING; Arp Key Locks (order 50) keeps the others.
  `ev_modules_ready` (50) reads Turing's project comments when it is
  installed into a project that is already loaded.
- Nine more guarded stock sites (`manifest.py`): the step evaluator
  0x4009cf4c, the chord 0x4009fa2a, PLAY 0x4009c076, the encoder push
  0x4004ecfc, the project loader's entry 0x400866ee, its next-line point
  0x4008822a and its result 0x40085404, the writer 0x400888d2 and the defaults
  0x40025ad4. A byte-range scan against 359 sites (every site in
  `events.json` and every detour of every module and draft) finds no overlap.
  The nearest are `ev_project_load` 0x400866cc, `ev_project_write` 0x400888aa,
  `ev_project_defaults` 0x40025ac2, Play Modes 0x400866d4/0x400888b2 and
  Track Solo 0x400866c4. `modules:compat -- --with turing-machine` is green.
- Turing does not use the base's project events, though it could:
  `ev_project_defaults`, `_load`, `_line` and `_write` are `take` hooks whose
  dispatcher (`runtime_events.s`, e.g. 0x40025ac2) calls each record's claim in
  order and stops at the first that returns nonzero. A record that does its
  work inside the claim and returns 0 passes the call on to later records and
  to stock. Track Trig Mode does this at order 30 (`runtime.json`;
  `trigmode.s:190-271`), ahead of FM Synth (40) and Scale Quantizer (50), which
  take every call, and its line reader claims only its own `#TRIG_MODES=`
  line. Turing could read and write its project lines the same way at an order
  below 40. It keeps its five guarded project detours instead, which overlap
  no event site (above). Moving them onto the events changes module code and
  needs its own unit pass, so it is a follow-up, not part of this one. The
  comment at `hooks.s:67-71` (shared project hooks need a base change) predates
  that pattern and is left as it is with the module code.
- Two departures from `docs/module-guides/midi-usb.md`'s generator model are
  documented in README.md and left for an owner decision, because changing
  either changes what the musician plays. (a) The guide's generator writes
  trigs and locks and runs nothing while playing; Turing's register runs
  live at the evaluator, PLAY and chord sites. WRITE gives the guide's form on
  demand. (b) Turing does not take SRC, yet drops NOT2-4 on its own steps (one
  note a step, `tm_chord_hook`). The guide keeps stock meaning for values
  behind pages a generator does not take.

**UI.** The TURING page is a copy of stock's ARP page descriptor
(`tm_build`, `turing.c:1017-1041`), so layout, font and spacing are stock's.
Its values are drawn with stock's text widget 0x400467a4 and dial 0x400479b4
(`turing.h:200-201`), through stock's formatter signature. A pushed encoder
steps ×7 as stock does (`turing.c:1066-1067`), and MODE steps once in four ticks
as ARP's LEG. Page 2's SCALE (3 values) and ROOT (12) step once a tick
without ×7 (`turing.c:1165-1177`): check the feel on the unit. The three
captures in `media/` were read from an MKII's LCD over USB on base 0.8.8
(package `ab26f21b…`, `media/capture.json`).

**Settings.** There are none: Turing contributes no `ot_settings` row
(PROJ > MODWERK > SETTINGS), because every control is per Part and track
(the register per pattern and track), on the MIDI track's pages (README.md).

**Card and USB.** One package covers both routes: a USB trial loads it to
RAM, and a Keep writes it into the set on the CF card, which the base restores
at every power-on. Whole-image card builds were retired on 12 November 2026
(`docs/ADD_A_MODULE.md` step 5, `src/catalog/availability.ts`), so there is
no second build. Nothing in `manifest.py`, `runtime.json` or `octamod.module.json` assumes
USB alone: no `requires`, `sources` or `usbOnly`, and its state lives in
the Part and the project's comments, read again by the loader hooks and by
`ev_modules_ready` after a restore. In the emulator both routes passed on
0.8.6 (RAM trial/Undo, Kept restore after a fresh boot, whole-set Sync
removal: the tables below). On a unit on 0.8.8 both have been reported
working, a RAM trial and a Keep restored after a power cycle (the run on
20 December below), and so has removing the Kept Turing (step 6); a RAM
trial's Undo on a unit is not separately reported.

**Cleanup.** `test_fixture_scratch.py` is removed. The guard it tested,
`fixture_scratch` (`emulator_test.py:44-54`), still asserts at every
emulator boot. No `__pycache__` is tracked or present (`.gitignore`).

## Gates on 20 December 2026 (0.5.2)

Linux, Node 24.24.0, Python 3.12.3 with Unicorn 2.1.4, and m68k-elf GCC 16.2.0
and binutils 2.47 built from `sdk/build/Dockerfile`'s pins, clang 18 with
its sanitizer runtime and Rust 1.100. Without the OS
file, `verify.py`, `verify_beta.py`, `emulator_test.py`, `verify_arpgen.py`
and the 0.8.8 package build were not run here.

| Gate | Result |
| --- | --- |
| `generate.py --check` | PASS: `turing.s` matches the MCF54455 source and the SDK codegen guard |
| `test_runtime.py` | PASS, 26 tests (linked package under Unicorn), nine of them for MODE in the Part: knob writes the Part, Part 1 reload restores ON with Part 2 untouched, patterns sharing a Part share it, Parts without MODE (64 or stray values) keep each pattern's, project save/reload, old lines and migration, choosing TURING starts OFF, a non-Turing Part's arp notes stay stock's, OFF then ON restarts from the anchor and PLAY gives the Turing step, note claims follow the generator choice and not MODE. Six of the nine fail on `089cf790b`'s `turing.s` |
| `test_port.py` | PASS, 1 test; the oracle test skipped: `TURING_REFERENCE_DIR` (the read-only turing-arpgen checkout) is not on this computer |
| `test_import.py`, `test_generator_id.py` | PASS, 1 test each |
| `test_midi_flood.py` | PASS, 22 tests, both `python3 -B -m unittest -v sdk/drafts/turing-machine/test_midi_flood.py` and `python3 -B sdk/drafts/turing-machine/test_midi_flood.py -v`: schedule (polyphony to six, five notes held at STOP, real Part changes from A01), input checks, the listener, every `judge` failure, refused lines, bridge hang-up and abort teardown; and a full 10 s run of `midi_flood.py` through the bridge's own `answer` with a fake port: 10,400 messages, 1040/s, no line error |
| `module:doctor -- --draft turing-machine` | exit 0; every experimental line green, cross-compatibility included, host tests 5 files pass (the oracle skip above); the `○` lines (catalog entry, sleeve, CPU price, module rules, packages, USB package, fingerprint) are release-only |
| `modules:compat -- --with turing-machine` | exit 1, run alone: a draft has no `sdk/octabam/modules/turing-machine/manifest.py` until `module:doctor --draft` makes its copy; through the doctor, the same check passes beside 86 active modules |
| `verify_arpgen.py` | not run (no OS file): the adapter's `cell()` now reports the Part's MODE, and the `s2`, `migration`, `pattern` and `oldlines` runs check MODE in the Part, shared by A01 and A02 |
| `npm run check` | every step passes, `sdk:check` included, except one Vitest test: `module-doctor.test.mjs` "finds every catalog module…", because `modules:check` against this fork's `origin/main` counts upstream's Improved FLTR and Silent Pad Trig as new and asks for their `test:procedure` records. That comes from the upstream 0.8.8 merge already on the branch (`182d74a8d`), not from Turing, and should clear once the fork's `main` carries upstream's. Run with `GIT_CONFIG_GLOBAL` set to a plain file: this VM's global `core.fsmonitor` and commit signing made every test that builds a scratch Git repository time out |

## Hardware verification checklist — base 0.8.8

On Michael's MKII, base 0.8.8 flashed, the CF card in, a scratch project, the
main volume down, DIN MIDI unplugged (clock from one source only). Record
the result of every step, or "not tested", under a dated heading here; a
step's failure ends the run. Never Keep a build whose trial failed.

0. **Build and identify.** `python3 -B sdk/drafts/midi-shift-register/generate.py --check` (Python 3.12 or later, as `scripts/python.mjs` requires),
   then `npm run module:dev -- midi-shift-register --build-only --out /private/msr-0.8.8.mwrm`,
   and `shasum -a 256 /private/msr-0.8.8.mwrm`. Record the SHA-256 and
   the base identity the unit reports (`577e1747…`).
1. **Project.** Pattern A01 on Part 1 and A02 on Part 2, both 16 steps.
   MIDI track T1 on channel 1 with SHIFTREG chosen in each Part (NOTE SETUP),
   MODE ON, DENS 127, LOCK 127, LEN 5 on Part 1 and LEN 7 on Part 2; audio
   tracks empty. PROJECT > MIDI > SYNC: CLOCK RECV, TRANSP RECV and PROG CH
   RECV on. Program changes arrive on PROG CH RECV's channel (CH AUTO is MIDI >
   CHANNELS' auto channel): pass that channel as `--pc-channel`. SAVE PROJECT.
2. **10 s MIDI flood** (MODULE_PERFORMANCE.md, a stress run). On the
   computer the unit is plugged into: `python -B scripts/octatrack-midi-bridge.py`,
   then `python3 -B sdk/drafts/midi-shift-register/midi_flood.py --pc-channel 11 --listen Octatrack --log /private/flood-088.json`
   (`--dry-run` shows the schedule first). Start on A01. It sends START, clock
   at 240 BPM, about 1040 note, CC and clock messages a second for 10 s with up
   to six notes held at once, STOP at 5 s with notes still held and START at
   5.5 s, a program change to A02 (Part 2) at 3 s and back to A01 (Part 1) at
   7 s, and a final STOP. `--listen` reads the unit's MIDI output on the port
   named like Octatrack (or a lone `USB MIDI Device`, as the bridge does).
   T1's notes must reach the port you name: if they leave by DIN only, name
   the computer's DIN input with `--listen` instead.
   **Pass:** the script prints PASS for every line: run completed, whole
   schedule acknowledged, 10 s, 1040/s, note-ons heard from the unit, and no
   stuck note after the final STOP and its 2 s tail. If it hears no note-on,
   the stuck-note check measured nothing: record it as not tested, not passed.
   A run cut short sends STOP and closes its open notes itself; record it as
   failed. On the unit, the screen and keys keep responding throughout,
   T1 plays the module's phrase again after each program change, there is no
   restart or crash popup, and PROJ > MODWERK > MODULES still lists the module.
   Record any dropped messages (`sent` versus the schedule) and their cause.
   Run it once as a RAM trial (`npm run module:dev -- midi-shift-register`) and
   once Kept (step 5).
3. **MKII Part save and reload.** On A01, change MODE, LOCK, LEN, SCAL, DENS,
   SCALE and ROOT, then FUNC+PART > SAVE. Change them again (MODE OFF if it
   was saved ON), then FUNC+PART > RELOAD. **Pass:** the saved values come
   back, MODE included, A02 (Part 2) is unchanged, and with MODE saved ON
   the phrase repeats as before at LOCK 127, from step 1 when PLAY restarts.
4. **Project save and reload.** Set MODE ON on A01 (Part 1) and OFF on A02
   (Part 2), push A to WRITE on A02, and note T1's first five pitches on A01.
   SAVE PROJECT, change MODE and LEN on both, then RELOAD PROJECT. **Pass:**
   each Part's MODE (Part 1 ON, Part 2 OFF), its other settings, the WRITE
   trigs and A01's phrase (same five pitches) return, and stock audio FX,
   SPRING REV included, are still on the FX choosers. MODE is the Part's:
   two patterns playing one Part share it.
5. **Keep and reboot with edited patterns.** Remove any earlier Kept Turing Machine or MIDI Shift Register
   first, then `npm run device -- install /private/msr-0.8.8.mwrm` and wait
   for STOP before the card write (OCTATRACK_DRIVING.md). Edit A01 and A02
   (MODE, LEN, a WRITE), SAVE PROJECT, power off, power on. **Pass:**
   `npm run device -- do inventory` lists the module from the card set,
   `npm run device -- do restore` reports it loaded (not LEFT OUT or MODULES HELD), and the edited patterns
   play as saved. Then repeat step 2 on the Kept set.
6. **Restore.** Remove the module (a site Sync without it), power-cycle, and
   check that the project still opens and plays on stock trigs.
7. **Record.** Paste each result here with the date, model, base identity and
   package SHA-256. A release record needs more than this checklist, so plan
   it before the unit run rather than repeating the run:
   `npm run test:procedure -- midi-shift-register --package /private/msr-0.8.8.mwrm --out DIR --price-base "…"`
   writes `DIR/procedure.json` (and its `device:price` readings), `npm run perf:audit`
   writes `evidence/performance.json`, and then
   `npm run module:qualify -- midi-shift-register --draft --procedure DIR --base "Modwerk base 0.8.8 (577e1747…), MKII, OS 1.40C"`
   drafts `tests.qualification` from them. `--base` is the descriptive text
   `device:price --base` takes. A tester's report alone makes
   `tests.hardwareStatus` `reported`; only that measured record can make it
   `verified`.
   The PR #45 ear-checks (HARDWARE_TEST.md steps 8–11) belong in the same
   record: LEN 2→16→2 at LOCK 127 keeps the phrase; LOCK 102 including
   16→3→16 and RELOAD PROJECT after a LEN change; LOCK 64 at LEN 16 still
   changes the melody; locked LEN 8, 16 and 32 repeat, with a texture
   judgement at LEN 16. Each has a Pass / Fail / Not tested field on that
   sheet.

## Test procedure on 20 December 2026 — MKII, base 0.8.8, commit `81a1313b0`

Reported by pmsorhaindo: `npm run test:procedure -- turing-machine` passed,
exit 0, in 306 s. Source `81a1313b02ee`, `dirty: false`, package
`ab26f21bc9c8232f1a47bcea54c92c3d2d28d2e9f568a0b2cfa2865a1ca184ab`; Octatrack
MKII, OS 1.40C, `--dev` twin `7d4db179d8b97a8e` of base 0.8.8 RAM-booted.

| Step | Result |
| --- | --- |
| 1 `module:doctor -- --draft` | passed, 9.5 s |
| 2 Beside every other module | not run: covered by step 1 |
| 3 Name the build | passed, 1.3 s |
| 4 `node scripts/cycle-scan.mjs check` | passed, 0.2 s |
| 5 Emulator rehearsal | not run: `MODWERK_OT_EMU` and `MODWERK_OT_TWIN` not set |
| 6 Read the unit | passed, 11.1 s: Part 1 on A01, working = saved |
| 7 `npm run device:test` | passed, 68.8 s |
| 8 120 s soak | passed, 136.8 s: `device.mjs test --seconds 420`, `octatrack-soak.mjs --seconds 120 --programs 0-3` and `part-state restore`. 2,400 operations in 122 s (19.7/s); health latency median 12 ms, p95 14 ms, max 81 ms; `cpuMost` 556. No crash, stall, freeze or skipped track; rolled back in 4 ms, Part 1 reloaded |
| 9 `npm run device:price` | passed, 75.6 s |
| 10 Put back | passed, 1.9 s: working = saved, inventory unchanged |
| 11 Agent by hand | LCD captures done: the chooser, the main page with MODE ON and the scale page with SCALE MAJ, read with `png:` steps (`media/capture.json`). The USB MAIN/CUE dropout check was not run separately: Turing is MIDI only, with no audio DSP code |
| 12 Submitter's own stage | done: MKII, OS 1.40C, release base 0.8.8 `577e17475cc5c781…`, checklist steps 0 to 6 passed (below) |

## Unit run on 20 December 2026 — MKII, base 0.8.8, build `cedd1ec0a`

Reported by the tester `pmsorhaindo` (Michael), CET, steps 0 to 6 of the
checklist above. These are the tester's results, recorded as reported; no
one else observed the unit. Step 6 and the formal CPU price record
followed the same day.

- **Build:** source `cedd1ec0a`, module id `5de21824`, package SHA-256
  `ab26f21bc9c8232f1a47bcea54c92c3d2d28d2e9f568a0b2cfa2865a1ca184ab`, the
  same SHA-256 this package builds to here from that commit.
- **Unit:** Octatrack MKII, OS 1.40C, release base 0.8.8
  (`577e17475cc5c781…`), slot 0 generation 2, confirmed.

| Step | Result |
| --- | --- |
| 0 Build and identify | PASS: `generate.py --check`, then a RAM trial: module active, no crash or stall |
| 1 Project | set up as listed |
| 2 MIDI flood, RAM trial (`--pc-channel 1 --listen Octatrack`) | PASS, 6 of 6 lines: 10,400 messages in 10.002 s (1039.8/s), 0 line errors, 177 note-ons and 354 note-offs heard from the unit, 0 stuck notes after the final STOP; the A01 → A02 → A01 pattern and Part changes seen on the unit |
| 3 Part save and reload | PASS: Part 1's MODE (ON and OFF), LOCK, LEN, SCAL, DENS, SCALE and ROOT came back with FUNC+PART > RELOAD; Part 2 unchanged |
| 4 Project save and reload | PASS: SAVE PROJECT then RELOAD PROJECT restored MODE, the Part settings, the WRITE trigs and the stock audio FX, SPRING REV included |
| 5 Keep and reboot | PASS: `device install` reported the set saved to the card (exit 0). After a power cycle Turing loaded by itself with the edited A01 pattern, Part and FX intact. `inventory` and `restore`: result 1, count 3: Mute Modes (`73bab3b1`, 3,222 B), Mini Verb (`3cbedc9c`, 2,770 B) and Turing Machine (`5de21824`, 22,054 B), loaded, refusal 0, check 0, abandons 0 |
| 5 MIDI flood, Kept | PASS, 6 of 6 lines: 10,400 messages in 10.002 s (1039.8/s), 0 line errors, 142 note-ons and 319 note-offs heard, 0 stuck notes |
| 6 Removal and restore | PASS: `inuse` reported all three modules (`73bab3b1`, `3cbedc9c`, `5de21824`) removed "free", updated "free". `device uninstall` reported the set saved to the card, no crash, stall, freeze or skipped track logged during the transfer, upload mode left in 5 ms. After a power cycle (ticks 551, generation 0, refusals 0, abandons 0) `inventory` and `restore`: result 1, count 2: Mute Modes (`73bab3b1`, 3,222 B) and Mini Verb (`3cbedc9c`, 2,770 B), loaded, refusal 0, check 0; `missing`: nothing missing. The saved project opened and played on stock trigs |

**Not measured or not tested:**
- CPU price on the release base: it does not answer `--dev` requests, so the price was read on the `--dev` twin (below).
- The formal qualification records: the performance record (`perf:audit`) and the `tests.qualification` release block.
- A RAM trial's Undo on a unit: step 6 removed the Kept set; a trial's Undo is not separately reported.
- MKI hardware.
- The emulator gates (`verify.py`, `verify_arpgen.py`, `verify_beta.py`, `emulator_test.py`) on `cedd1ec0a`: no run reported, and not run where these changes were made (no OS file there).

`tests.hardwareStatus` is `reported`, an attributed tester report, not
`verified`: no worst-case cycles or exact memory record exists, and the
`--dev` readings below are a tester's, not a qualification record.

## CPU and memory on a base 0.8.8 `--dev` twin, 20 December 2026

Reported by `pmsorhaindo`, 2026-12-20T16:21:51Z (17:21 CET). MKII, OS
1.40C, RAM-booted base 0.8.8 `--dev` twin `7d4db179d8b97a8e…`
(`1.0.0-modwerk-dev.1`, 356 sites); package `ab26f21b…` (source
`cedd1ec0a`). The release base does not answer `--dev` requests, hence
the twin.

**`device:price --memory`**: three 8 s readings each, transport playing,
slot T1, scene "A01 Turing Machine MKII 1.40C". The readings file
(`price-088-cedd1ec0a.json`) stays on the tester's computer.

| Reading | Before install | Installed, at rest | Adds |
| --- | --- | --- | --- |
| Frame interrupt | 25.4% (max 34.5%, 67,440 frames, 0 skipped) | 25.4% (max 35.3%, 67,069 frames, 0 skipped) | +0.0% |
| CPU | 39.4% (spread 0.6) | 39.7% (spread 0.2) | +0.3% |
| DSP 1–4 | 32.8% (peak 33.9%) | 32.8% (peak 33.9%) | +0.0% (peak +0.0%) |
| DSP 5–8 | 41.9% (peak 42.9%) | 41.9% (peak 42.9%) | +0.0% (peak +0.0%) |
| Module pool | 0 B | 184,480 B | |
| DSP program words | 441 / 441 | 441 / 441 | +0 |

The trial rolled back afterwards (`rolledBack: true`).

**Playing A01 with the Kept set** (Turing `5de21824`, Mute Modes
`73bab3b1`, Mini Verb `3cbedc9c`):
- `guard`: frame max 33.8%, latest start 0.0%, 25.4% in the frame
  interrupt over 14,312 frames, 0 skipped, share 80.0%.
- `stats`: CPU 39.7%; T1–4 32.8% (peak 33.8%); T5–8 41.9% (peak 42.8%).
- `profile:5`, 300 UI ticks, µs a tick:

| Whole chain | Module UI ticks | MIDI generators | Runtime | USB | DSP | Loader manager | Status | Controllers | Crash | Diagnostics |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 223.8 | 126.8 | 3.8 | 3.9 | 22.9 | 49.2 | 65.2 | 45.7 | 26.2 | 1.1 | 9.7 |

  Frame transfer: 2.4 µs a frame.

These are cost-at-rest and in-play readings, not a worst-case bound.

**Formal CPU price record.** `npm run device:price -- --memory --write`,
the same twin and scene, three 8 s readings a state, transport playing,
2026-12-20T16:39:25Z, package `ab26f21b…`, rolled back afterwards. It
wrote `evidence/cpu-price.json` and `resources.cpuPrice`: **0 % of a
frame** (frame interrupt 25.8 % before and at rest). CPU 39.9 % before,
40 % at rest (+0.1); DSP 1–4 32.8 % and 5–8 41.9 %, peaks 33.9 % and
42.9 %, +0.0; frame max 34.8 % before and 35 % at rest. Both states read
a module pool of 184,480 B and 441 DSP program words on each half, so the
pool figure does not separate Turing's share in this run. The earlier
run above read CPU +0.3 % at rest; `resources.processing` carries this
run's +0.1 %.

## Unit run on 20 December 2026 — MKII, base 0.8.8, build `089cf790b`

Reported by Michael, steps 0 to 4. Package SHA-256
`66957ac4662a69d10ca533387367f497cd972d423530d54b361cc1e83018a983`
(rebuilt here from `089cf790b` to the same SHA-256: the package had not
changed since the 0.8.6 review above).

| Step | Result |
| --- | --- |
| 0 Build and identify | PASS |
| 1 Project | set up as listed |
| 2 MIDI flood, RAM trial | PASS, 6 of 6 lines: 10,400 messages at 1039.7/s, 0 line errors, 178 note-ons heard from the unit, 0 stuck notes |
| 3 Part save and reload | LOCK, LEN, SCAL, DENS, SCALE and ROOT saved and reloaded with FUNC+PART > SAVE/RELOAD. **MODE did not:** it lived in the pattern's cell, not the Part |
| 4 Project save and reload | PASS |
| 5–7 | not tested |

**Change after this run.** MODE moved into the Part: arp note 9 of the
track (0 OFF, 1 ON), next to LOCK..ROOT, so FUNC+PART SAVE/RELOAD and
the project's bank keep it. Choosing TURING starts the Part with MODE OFF.
A Part from an earlier build (arp note 9 at 64, or anything but 0 or 1)
has no MODE yet, and each pattern's own MODE (its cell and `#TURING_`
line, whose format is unchanged) applies until MODE is first changed on
that Part. Patterns playing one Part now share MODE. Turning MODE OFF
drops the live register, so ON again, by knob, Part reload or pattern
change, restarts from the pattern's anchor. A project saved with this
build and opened in an earlier Turing build plays the MODE each pattern
last had in an earlier build (OFF for a pattern new since). The package changed, so steps 0 to 4,
the step 2 flood included, need repeating on the new build before step 5,
so every result `module:qualify` reads comes from one package SHA-256.

# Historical Turing Machine 0.5.2-experimental — review round 1, Modwerk 0.8.6

**Not tested on a unit.** Same exact base identity
`e05aee5b4101d345fbf63116e8c4dc097e03fe0c9cdc8c1625294855d4294bac`,
generator ID 42 and version. Reviewed package SHA-256
`66957ac4662a69d10ca533387367f497cd972d423530d54b361cc1e83018a983`.
The mutation change is module-only; #29 remains held and no NOTE,
ROOT or SCALE source changed.

Review found that the previous fixed-slot engine could toggle only the
least significant bit of each long-loop window. At LEN 16 this left
the melody practically unchanged while the rhythm changed. A successful
long-loop flip now uses one of eight positions selected from the same
random draw; the circular mask wraps at both 32- and 64-bit boundaries.
The probability curve and RNG state are unchanged, LOCK 96–127 still
changes no stored bits, and short loops retain their byte-mask mutation.

- The new linked pitch-spread test fails on e50da16ef in six cases
  (LEN 8, 16 and 32 at LOCK 0 and 64). At LEN 16, LOCK 64, the old
  reviewed version reached at most 2 pitches per slot after 200 passes;
  this build reaches 21–25 (mean 23.9, legacy mean 24.9).
  All 17 linked tests pass, including circular window locality and
  single-bit long-loop changes. Tested LEN 2/7/8/16/32/64.
- Host oracle: all 3,870,720 transitions and 4,680 scale cases pass.
  Actual host libraries compare 1,000-pass pitch spread at LOCK 0/25/64
  for the same six lengths: every slot reaches at least 18 pitches and
  mean spread is at least 85% of legacy. At default LEN 16 LOCK 25,
  mean spread is 22.9 versus 25.0; slip decorrelates more slowly in
  fixed windows than in rotating history. This is not identical
  short-term pitch evolution. Listen to both the locked LEN 16 texture
  and the unlocked/loose/slip pitch variation during Michael's retest.
- Firmware reference (87 assertions), strict WRITE/SAVE/RELOAD (11),
  paired FX (all 26 arrays incl. SPRING), original stock FX (24),
  compressor bridge (16,384 comparisons), card fallback/LCD and
  host-only procedure and draft doctor all pass. New LCD captures
  match all three retained PNGs byte-for-byte.
- The real-panel LEN regression passes all 152 assertions: both LOCK
  127 and 102, every detent from 2 to 16 and back, arbitrary jumps,
  exact live and saved bytes, the common prefix, and STOP/MODE OFF/ON
  followed by PLAY from slot zero. The ROOT probe passes (4 assertions;
  SCALE OFF unchanged and MAJ quantization responds to ROOT).
- Broad emulator: 139/140 assertions pass. The sole red assertion is
  the first-rest NEI exception (#46), independently reproduced with
  the same seed on the original, first-review and revised packages.
  No change to stock condition scheduling. WRITE/flags/toggle/pattern/
  timer/legacy (36) and Arp Key Locks coexistence (11) pass. Kept
  lifecycle (9), cached project change (4), cached legacy (2),
  emulator USB engine (28), and borrowed observer
  control (11) pass. Sampled engine stack headroom: 11,028 bytes.
- The package has 19,708 initialized bytes and 162,416 BSS (182,124
  bytes total), 243 relocations, three hooks and nine stock-code sites.
  The card set SHA-256 is
  `2aab654ac9c92d47f8d7749a2a2fd5b34ef9d86ce825f48f1c45be43c5994818`.

# Historical first-review candidate — LEN fixes on Modwerk 0.8.6

**Not tested on a unit on this build.** Michael reported on 9 Dec that the
unchanged ID 42 RAM trial on 0.8.6 played around track NOTE but failed the
LEN 2 → 16 → 2 and AMP double-tap checks. This revision leaves NOTE,
ROOT and SCALE unchanged.

- Linked regression fails on c70a21731: LOCK 127 still rotates register
  bytes on the first LEN 16 clock. After the fix, linked tests pass for
  LOCK 127 and 102, every length and arbitrary jumps, including mid-pass
  edits, retaining the exact 64 storage bits. The playhead is separate.
  The linked Part/knob/evaluator test additionally covers LOCK 102 and
  127, WRITE after a LEN change, and unlocked flips restricted to the
  evaluated slot (16 total linked tests, exit 0).
- Host oracle passes all 3,870,720 transition cases against the newly
  specified storage/phase contract; old LOCK probability, RNG and note
  mapping comparisons and 4,680 linked scale cases remain exact.
- The earlier exact pitch-sequence equality is superseded by the prefix
  requirement; it cannot hold for all lengths of a rotating register.
  Independent legacy and stable-slot oracles check each firmware's
  pitch sequences and WRITE note/rest masks and all stock-visible lock
  bytes; the stock step words and hand-placed reference trig still
  compare directly. Old saved anchors still parse; their phrases may
  sound different.
- Real panel emulator regression: LOCK 127, MIDI output and exact live
  and saved bytes, 2 → 16 → 2, every detent 2..16 and back, 2 → 7 → 2
  and 16 → 3 → 16. Original package rewrites storage; rebuilt package
  passes all 75 assertions including repeats and the common-prefix check
  (exit 0, `len-prefix`; original `emulator-before` exit 1: register
  changed and LEN 2 played [58,24] before and [58,30] after LEN 16).
- #29 (stock ARP flash on AMP double-tap) is held by Michael’s 10 Dec
  decision. The earlier private probe reproduced the shared-host flash;
  this LEN-only revision changes neither the host nor its base identity.
  No #29 fix or acceptance test is included.
- ROOT status on the new package: using the actual panel and emulated
  UART notes, changing C to D with SCALE OFF leaves all 16 pitches
  unchanged, but with MAJ changes the snapped pitches. No SCALE,
  ROOT or NOTE code was changed (exit 0, `root-probe`).
- Paired FX, original stock FX and compressor bridge exit 0: all 26
  complete arrays are unchanged before/after Turing, including SPRING;
  24 normalized stock arrays and 16,384 compressor comparisons pass.
  Natural card restore and LCD gate exit 0; all three captures match
  the previous images byte-for-byte.
- 10 Dec LEN-only acceptance rerun (same package SHA below): firmware
  reference 87 pass (the initial harness tuple-unpacking error was
  corrected and rerun); WRITE/flags/toggle/pattern/timer/legacy 36 pass;
  Arp Key Locks coexistence 11 pass; strict WRITE/SAVE/RELOAD 11 pass;
  Kept lifecycle 9 pass; cached project change 4 pass; cached legacy 2
  pass. The USB engine gate passes all 28 checks including after-use
  rollback, replacement/Undo, removal, card recovery and exact owner
  identity; the intentional borrowed-observer control passes all 11.
- Broad emulator gate: 139 pass, one fail (initial PLAY step NEI).
  With DENS 64 and a first-rest seed, the following stock NEI track
  plays an extra note at step zero; subsequent steps match. The
  identical first-rest A/B fixture reproduces the same extra step on
  both c70a21731's exact original package and this candidate, with
  each Turing phrase otherwise matching its oracle. This is an existing
  first-step stock-condition scheduling issue, not the locked-register
  change; the assertion remains intact and the exit is recorded as 1.
- Full repository check (short private TMPDIR, against e68348a10):
  SDK 1,025 cases passed with 96 skips; Vitest 4,248 passed, 23
  skipped, two doctor tests failed. The all-catalogue integration
  failure is reproduced in a clean detached c70a21731 checkout
  (10 pass/1 fail): unrelated catalogue procedure records are flagged
  against the fork's older origin/main. The handwritten-page helper
  test passed on the baseline, timed out at its 30-second limit on
  the candidate during the loaded full check, and passed in a
  separate candidate run. No check was modified. Draft doctor
  (board off) and host-only test procedure pass. Hardware qualification
  and Michael's exact-build retest remain open.


First-review candidate package SHA-256:
`bf81859634382fb59529d308a408c9d245d70f19595e09e577fa79f3240a6945`.
Base identity and version are unchanged. All earlier package results
below are historical, not proof of this build.

# Historical Turing Machine 0.5.2-experimental — Modwerk 0.8.6 draft

**Not tested on a unit on 0.8.6.** Step #33 merges base 0.8.6
(`e68348a10`) without changing Turing code, generator ID 42 or package.
Exact OS 1.40C browser base identity
`e05aee5b4101d345fbf63116e8c4dc097e03fe0c9cdc8c1625294855d4294bac`.
The rebuilt package retains SHA-256
`34f82a7fc28fdbadadb5f71aa0aef077476adbfefe3b1602020bf8ea3bd06373`.
The older base results below remain historical, not proof of 0.8.6 behavior.
On the new base, the module ABI and three hook declarations are unchanged.
The private rebuild, linked runtime tests, firmware-reference UART comparison,
stock FX (all 26 complete arrays including SPRING), card-set restore and
after-use RAM Undo / Kept Sync removal checks pass on the emulator.
All three LCD captures were reproduced byte-for-byte on 0.8.6.
No hardware CPU, timing, physical USB or audio qualification is claimed.
Michael's reported 8 December RAM-only trial on 0.8.5 installed and ran
healthy (refusal count stayed at 9); page-two flash, ROOT pitch and locked
LEN changes remain open for a later implementation and unit retest.

# Historical Turing Machine 0.5.2-experimental — Modwerk 0.8.5 draft

**Not tested on a unit.** This revision changes only the generator ID, not the
music or its own SCALE/ROOT implementation. Current executable candidate source: `db31b5c8e62502881c86b4cc323bbad135768a34`. Test against stock OS 1.40C and the exact
0.8.5 base identity `ddb56b72d1ac0b606f5969bc4984b6b22662e87d1b1d56a480ef0da1aac53b49`.
Private package SHA-256 `34f82a7fc28fdbadadb5f71aa0aef077476adbfefe3b1602020bf8ea3bd06373`;
ABI 8, 19,868 initialized bytes + 162,384 BSS, 245 relocations, three
event/table entries and nine stock sites. No firmware or package in Git.
All results below are software observations; the report for 0.5.1 is historical.

Generator ID **42** is unused in the pinned registry, catalogue, published
packages and local draft declarations. The published VECTOR 0.3.0 record at
e531e71d8 uses ID 86 ('V'), not 1 (its page mask). Keep 86 available for
VECTOR MIDI. ID 1 is retired from our unpublished draft; no automatic
adoption of either old signature. Use fresh scratch projects.

## Current results

| Gate | Result and private log |
| --- | --- |
| Build, card-set encode, generate.py --check | PASS exit 0 (review1-build, review1-card-build, review1-generate) |
| test_generator_id.py | PASS exit 0; published/current/historical ID ownership (review1-id-test) |
| test_port.py | PASS exit 0; 3,870,720 transitions × three ranges and 4,680 shared scale wrapper cases (review1-port) |
| test_runtime.py | PASS exit 0; actual linked package 13 tests including foreign M/1 and M/86 rejection (review1-runtime) |
| test_import.py / test_fixture_scratch.py | PASS exit 0; 3,072 import cases, three bounds tests (review1-import, review1-fixture_scratch) |
| Firmware reference | PASS exit 0; exact fixed-seed UART equality (review1-reference) |
| Paired stock FX | PASS exit 0; all 26 complete arrays including SPRING byte-identical after actual modules-ready (review1-fx-paired) |
| Original 1.40C FX | PASS bounded proof, exit 0; 24 normalized arrays/shared helpers identical; COMPRESSOR has four preexisting bridge words per core, 16,384 seeded interpreter comparisons pass (review1-fx-stock, review1-fx-bridge) |
| Private card fallback and LCD | PASS exit 0; exact owner SHA, natural restore, actual chooser/main/scale pages, generated MIDI (review1-card-capture) |
| Real USB engine gate, Round 2 | PASS exit 0 each: RAM trial, page use, MIDI, STOP, Undo to exact original set and cold reboot; Kept/use/replace/Undo, second use/whole-set Sync removal, newer intact empty slot, fresh Kept restore/Undo/removal (review2-final-trial, review2-final-kept) |
| Deliberate borrowed-call control | PASS exit 0, expected refusal/recovery check; the old observer leaves a generator pointer in main's saved A1; Undo refuses needs-recovery, unchanged card set, cold boot restores empty original set (review2-final-control) |
| Broad emulator prefix | PASS exit 0; 140 assertions stock through density (review1-prefix) |
| WRITE / flags / toggle / pattern / timer / legacy | PASS exit 0; 34 assertions, strict clean rests and all other centre bytes zero (review1-tail) |
| Arp Key Locks coexistence | PASS exit 0; 11 assertions (review1-coexist) |
| Strict WRITE/SAVE/RELOAD and fresh boot | PASS exit 0; 11 assertions, actual bank save and retained phrase (review1-reload) |
| CLI USB RAM trials | PASS exit 0; first install and replacement from a fresh Kept boot, ten seconds, clean rollback, no logged crash/stall/freeze/skipped track (review1-usb-wire, review1-usb-replace) |
| No-unit test procedure | PASS exit 0; software checks, build/naming and DSP model; physical steps not run (review1-procedure-final) |
| Doctor | Plain exit 2 (unlisted) both ways; draft exit 0 only with MODWERK_BOARD=off, exit 1 with board on (missing claim only); release exit 1 both ways (review1-doctor-*-final) |
| Real card writer/natural Kept restore/PROJECT CHANGE | PASS exit 0; nine assertions, incl. preserved T1 and legacy T2 migration (review1-lifecycle) |
| Cached real Kept project change and legacy-file replay | PASS exit 0; four and two assertions (review1-projectchange, review1-oldlines-cached) |

### What changed in the emulator checks

The old direct-call fixture ran the loader on the emulator's small main
stack (4 KiB); 0.8.5's larger loader frame nearly exhausts it when scanning
Turing's nine sites. The review measured only 164 bytes above the bottom at
entry to the deepest read, before its own frame. The USB engine task has
16 KiB (TCB 0x460ddde4, stack 0x460d9de4–0x460ddde4). The actual wire gate
uses the same UploadSession and USB transport as the developer CLI. During
successful replacement from a fresh Kept boot, the lowest watched engine
entry SP was 0x460dc9e4, with **11,264 bytes sampled headroom**. This is not
a complete stack watermark or hardware result.

Round 2 found why the old wire replacement refused BUSY. Even though
publication used the real engine, the Python observer called `mg_page`
through the emulator's borrowed `callAsMain`. That left a generator
descriptor pointer (main's saved A1 at 0x46c7aeb4) within Turing's image.
The base's conservative paused-task `in_flight` / `retiring` scan correctly
refused to retire an image that was still named. This was not a generator-ID
or Part lock, and not an observed hardware defect. On commit, `publish_context`
reports refusal 5 (BUSY), refused_check 0 (NONE); on rollback `restore_context`
returns failure without setting those diagnostics, so USB reports
needs-recovery and the two loader fields remain 0. The traced retirement
branch was hit on the saved register word, before switch-time UI/DSP admission.

The clean musician-wire tests do not call into the borrowed main stack:
they read the immutable owner hash, all nine live site patches, UI layer
and Part bytes while the emulator is paused. A separate opt-in control
repeats only the old mg_page observer; it reproduces the saved register
reference and refused rollback. Clean trial playback/STOP/Undo without explicitly closing the page
succeeds with no refusal, exact old digest and unchanged kept card slots;
the scratch card's cold reboot has no Turing loaded. The clean Kept path
after playback and closing the page permits replacement/Undo; using it
again and removing it through the same whole-set envelope as site Sync
succeeds without refusal, retaining the Part bytes and writing a newer
intact empty Kept slot. These are bounded
emulator observations, not a guarantee for all hardware states.

On the unit remove a Kept Turing before installing a new build. If any
RAM-only trial Undo fails or reports recovery, stop, never Keep it, and
power-cycle to restore the prior kept module set; project edits explicitly
saved to the scratch card are a separate matter. If Kept removal fails,
stop and restart before retrying removal, without reopening its page.

Run the private USB harness with verify_beta.py --case both and a mounted scratch project via --tree; the deliberate diagnostic control is --case trial --borrowed-control. Keep the two cases on separate private cards. The gate asserts successful musician paths and the control’s exact refusal/recovery outcome, not either/or. Round 2 draft doctor rerun: board off exit 0, board on exit 1 (missing claim only). The exact module payload and version are unchanged.

The emulator staging fixture compares all 1 MiB of scratch bytes immediately
after startup, after settling and before prepare, excluding only its own
intentional package write. WRITE now additionally requires all sixteen
pre-WRITE lock records to contain only 0xff and checks all other owned
centres remain zero.

**Board claim:** the fork-only checks have board disabled only where explicitly
stated. Michael himself must post the real board claim before opening an
upstream draft, then rerun with the board enabled. No agent has posted it.

Hardware CPU/rest price, audio, timing, LOCK/LENGTH, physical USB trial/Undo/
removal, reboot and hardware captures remain open. The module stays in drafts
until qualification; catalogue, public sleeve and packages are not published.
Keep stock FX, including SPRING. Use the module's own SCALE/ROOT on page two
(release FUNC), and push encoder A on the uncovered main ARP page to WRITE.

---

# Historical 0.5.1-experimental port — 0.8.5 (superseded candidate)

**Not tested on a unit.** The 5 December 2026 port replays PR #25 onto base
0.8.5 (cb5700fab), using stock OS 1.40C. The historical 0.7.9 evidence below
is not 0.8.5 qualification. No module payload or stock/base code changed.

The private package rebuilt with the current toolchain is byte-identical to
the final 0.7.9 review package: SHA-256
`af94f31b410036d4441d4ad865d1a6d6c45468e7f33670f8e7ce8c07515206a6`;
ABI 8, 19,868 initialized bytes + 162,384 BSS = 182,252 bytes, 245 relocations,
3 event/table hooks, 9 stock-code sites. The 0.8.5 base identity is
`ddb56b72d1ac0b606f5969bc4984b6b22662e87d1b1d56a480ef0da1aac53b49`.
Build via `npm run module:dev -- turing-machine --build-only --out /private/turing-machine.mwrm`.
All logs and packages live outside Git.

| Current gate | Result / private log |
| --- | --- |
| generate.py --check | PASS, exit 0; generated assembly unchanged (generate-check.log) |
| test_port.py | PASS, exit 0; 3,870,720 transitions × three ranges and 4,680 wrapper cases, no skips |
| test_runtime.py | PASS, exit 0; 12 linked tests, 4,644 note-key cases, ownership/WRITE/races and instruction counts unchanged |
| test_import.py | PASS, exit 0; 3,072 importer cases |
| test_fixture_scratch.py | PASS, exit 0; three reservation-bound tests |
| Browser base + private package | PASS, exit 0; 0.8.5 committed assets rebuilt locally, byte-identical MWRM |
| Broad emulator prefix | 140 PASS assertions, 0 FAIL, stock/func/storage/S2/migration/replace/locks/NEI/range/LFO/clock/model/LOCK/live LEN/fresh/SCAL/DENS; exit 143 deliberately split after density to avoid duplicate tests (verify-main-fixed.log) |
| Broad emulator tail | flags, toggle, pattern, timer and legacy file import pass. Exit 1 from obsolete historical WRITE-marker assertion, corrected and rerun below (verify-tail.log) |
| WRITE corrected | PASS, exit 0, 12 assertions including full lock-record preservation, owned centre map, exact MIDI messages/timing, live WRITE, LEN 5 (verify-write-fixed.log) |
| Fixed firmware reference | PASS, exit 0, 59 assertions; nine fixed register/RNG cases, raw UART equals queued messages (verify-reference.log) |
| Actual AKL coexistence and overlays | PASS, exit 0; 11 assertions, non-Turing chord/WRITE lock preservation, SETUP/PROJECT guard, TRAN; pattern gate passed in tail (verify-review.log) |
| Strict WRITE/SAVE/RELOAD/fresh boot | PASS, exit 0, 10 assertions; actual clean bank file changes; exact phrase and track keys survive (verify-reload.log) |
| Real card writer/Kept restore/PROJECT CHANGE | PASS, exit 0, 9 assertions; no reinstall/manual wake, exact phrase and legacy T2/T1 settings (verify-lifecycle.log) |
| Cached current-base PROJECT CHANGE | PASS, exit 0, 4 assertions (verify-projectchange.log) |
| Cached legacy project file | PASS, exit 0, 2 assertions; independent per-pattern register and shared Part migration (verify-oldlines-cached.log) |
| Paired stock FX | PASS, exit 0; all 26 complete arrays including SPRING byte-identical before/after real modules-ready. Only nine writable load-meter words differ in resident P (fx-paired-fixed.log) |
| Original stock FX | PASS bounded proof, exit 0; 24 normalized arrays and shared helpers identical; COMPRESSOR differs four words per core due to the base bridges; both exact new bridges pass 16,384 seeded comparisons. Not wholly byte-identical to original stock (fx-stock-fixed.log, fx-bridge-fixed.log) |
| Real emulated USB wire | PASS, exit 0; first install and checked same-package replacement with an intact predecessor, 10-second trial/rollback, no logged crash/stall/freeze/skipped track (usb-wire.log, usb-replace-checked.log) |
| Card fallback and current LCD captures | PASS, exit 0; exact owner SHA, real modules-ready without install or manual wake, intact active package and generated MIDI; three actual emulator captures in media/ (card-capture-fixed.log) |
| Beta borrowed-call runtime | FAIL, exit 1: first install, Part UI, held FUNC and D-major passed; same-package replacement prepare fails under the borrowed-call adapter. Immediate replacement with UI unopened passes on 0.7.9 and fails on 0.8.5 at base lock release after DSP admission (both DSP counts zero). Real wire succeeds separately (verify-beta-fixed.log, replacement-079.log, replacement-085.log). No claim of physical defect or of fixed direct gate. |
| Draft doctor / release doctor | Experimental PASS exit 0 only with `MODWERK_BOARD=off`; release exit 1, catalogue/CPU price/qualification/public cover and distribution package open. Plain doctor exit 2 for unlisted draft. |
| No-unit test procedure | PASS exit 0 for software/build/DSP cost-model steps; no physical steps. Independent emulator tests above (test-procedure.log). |
| pr:ready --draft | Local contract PASS exit 0; assigned replays attempted (board-holder pass, pilot-merge-event fail). Board disabled for fork-only work; no fork CI checks reported. |

### What needed adapting

The 0.8.5 browser firmware builder moved APIs; the three Turing event/table
contracts, generator ABI 2, stock detour guards, package ABI 8 and compiled
Turing payload remained unchanged. The beta fixture resolves independently
linked module symbols and emits the actual engine wake. Direct-backend scratch
was moved out of the expanded base reservation: the old staging/snapshot
addresses overlapped the saved-set object. A new host test rejects that
overlap. The FX check derives relocated meter windows from the exact base
rather than excluding effect words. The historical WRITE gate's former W
marker in lock bytes 30/31 was obsolete after #25 moved centres into owned
RAM. The current assertion checks every lock byte and every owned note/rest
centre; the historical all-in-one reference expectation is kept. No musical
assertions weakened. These fixture corrections do not change the package.

The direct borrowed-call replacement remains red even after scratch
relocation. The same exact diagnostic passes 0.7.9 and fails 0.8.5 before
reclaim, after base lock release. Actual emulated USB replacement and rollback
from an intact predecessor and real card writer/restore pass. Review this
distinction before physical testing; no change to base implementation is
proposed here.

The module stays in sdk/drafts until exact build hardware qualification.
The draft sleeve is at presentation/sleeve.svg; move it to public/module-sleeves
when listed (unlisted public sleeves fail the catalogue test). Hardware CPU
price, audio, timing, physical USB and reboot, and LOCK/LENGTH confirmation all
remain open. Retain own SCALE/ROOT on page two; release FUNC before editing;
WRITE is encoder A push on the uncovered main ARP page.

---

# Historical 0.7.9 review qualification

**Hardware untested / #1697 draft.** These are local software observations on unchanged Modwerk base **0.7.9**, stock OS **1.40C**, in ot_emu MKII mode, on 19–20 November 2026. No physical USB, MIDI, flashing, listening or power-cycle test was performed. Base 0.7.7, later bases and MKI hardware are unqualified. The numeric base version is a support boundary, not an admission field enforced by this package protocol.

The module and its five-line draft release notes remain under `sdk/drafts/turing-machine/`. No catalogue entry or distribution package is published. Michael accepted behavioural stock-FX equivalence versus 1.40C on 19 November, 17:13 CET. The approved FUNC rules remain: no FUNC+LOCK shortcut, release FUNC after FUNC+AMP before editing SCALE/ROOT, stock host unchanged. No fixed-seed note difference is approved.

## Exact acceptance build

The documented command below produced the acceptance artifact, title **Turing Machine**, using installed read-only native tooling. All evidence and binaries remain local under `../diag/out/brief24/`; firmware, cards, dumps and extracted stock data are never committed.

```sh
npm run module:dev -- turing-machine --build-only \
  --out /private/review-turing24-overlay.mwrm
```

`review-overlay-build.log` records **19,868 initialized bytes + 162,384 BSS = 182,252 bytes (178.0 KiB)**, 245 relocations, three table/event hooks and nine stock-code sites. This is below the 128 KiB image and 288 KiB total caps. Loader overhead and whole-set headroom are unmeasured. Zero tables use runtime-cleared BSS. `manifest.py` is the required module-package build recipe; the superseded all-in-one card route is not qualified.

Executable source is **01862ba23**. Latest acceptance harness is **5d079ee9a**; strict reload uses **54d17dc36**, full lifecycle **500105d66**, and the final cached project-change replay **5d079ee9a**. Later changes are harness/documentation only. Every package boot links committed assembly/shared scale SDK and asserts exact image bytes, BSS and relocation count. Natural Kept restores also compare the base owner's immutable SHA with the full acceptance package. A matching module ID alone is insufficient.

## Observed gates

Full exit records, retained failures and every review finding/commit are in the private `CODEX_REPORT24.md` and `REVIEW24_RESPONSE.md`. Log names below are relative to `diag/out/brief24/`.

| Gate | Result | Evidence |
| --- | --- | --- |
| Fixed-seed C reference | PASS: 3,870,720 transitions × three note ranges versus read-only turing-arpgen | `review-overlay-native.log` |
| Separate shared-scale ColdFire wrapper | PASS: 4,680 OFF/MAJ/MIN and range-edge inputs, no skips | `review-overlay-native.log` |
| Actual linked package | PASS: twelve tests, including 4,644 shipped inlined note-key cases, AKL ownership, WRITE contract/centres, queued pattern ownership, displayed Part, load races and both WRITE edges in all five overlay slots | `review-overlay-runtime.log` |
| Actual importer | PASS: 3,072 chunk/partial/final-newline cases, directory/open/read retry, failed-load recovery and superseded text/completion rejection | `review-overlay-import.log` |
| Fixed-seed firmware reference | PASS: 59 assertions, exit 0; nine locked/unlocked cases with raw UART/queued-message cross-checks | `review-overlay-reference.log` |
| UI/S2, stock MIDI and cached legacy files | PASS: 22 assertions, exit 0; approved FUNC/Part controls, MODE-OFF messages equal stock, clock/transport/ticks/steps, old-file import/migration | `review-overlay-wake.log` |
| Actual AKL, menus, FUNC TRAN and patterns | PASS: 18 assertions, exit 0; non-Turing four-note B-Locrian chords, WRITE preserves KEY/shift, SETUP/PROJECT-menu suppression, exact TRAN +1 and no mixed pattern bars | `review-overlay-coexist.log` |
| Strict WRITE/SAVE/RELOAD/fresh boot | PASS: ten assertions, exit 0; WRITE alone dirties the clean bank and changes actual card bytes; exact MODE-OFF trigs and MODE-ON register/phrase survive both RELOAD and fresh boot; track keys work | `review-overlay-reload-card.log` |
| Real card writer, natural Kept restore, normal PROJECT CHANGE | PASS: nine assertions, exit 0; exact package, no backend reinstall/manual wake on restoring boot, real modules-ready import, exact saved phrase, legacy T2 migration and retained T1 Part settings | `review-overlay-lifecycle-final.log` |
| Cached real-Set project-change replay | PASS: four assertions, exit 0 | `review-overlay-projectchange-final.log` |
| Paired FX after real notification | PASS: all 26 complete arrays byte-identical before/after Turing, no excluded FX word | `review-overlay-fx.log` |
| Build, admission, memory and source isolation | PASS: documented package, exact Undo/corruption rejection, caps, no protected-range literal/image address, unchanged compiled base/host/FX sources/assets, no new tracked binary | `review-overlay-build.log`, `review-overlay-admission.log`, `review-overlay-storage-audit.log` |
| generate.py --check | PASS | `review-overlay-generate.log` |
| Draft doctor | PASS experimental checks, exit 0 only with `MODWERK_BOARD=off`; board disabled under no-post instruction; hardware/CPU/screenshots/catalogue/packages remain release requirements | `review-final-doctor.log` |
| Full repository check | PASS exit 0: 3,258 app tests (10 skipped), 718 SDK tests in 125 jobs, isolated draft-doctor 2 passed/4 skipped; expected stock/tool/platform skips remain in log | `review-overlay-check.log` |
| pr:ready | Behind current main; final clean-tree result recorded in private ledger | Private review response |

## Sequencer cost

The linked instruction counter executes eight ON tracks catching up to step 63. LEN 2/3/4/5/6/7 costs **54,690 / 56,463 / 58,277 / 60,546 / 62,809 / 64,642** module instructions across eight tracks; maximum **8,151** on one track. Configuration is computed once per evaluated track. WRITE of sixteen steps costs 11,749 module instructions. Stock evaluator/edit-done routines are ABI stubs in this runner: firmware cost, uncached bus latency and interrupt interference are excluded. This is bounded software cost, not hardware timing, CPU price or real-time headroom.

## Stock FX: exact distinction

**Before versus after Turing on base 0.7.9: byte-identical.** `review-overlay-fx.log` captures all thirteen complete arrays on each DSP after the real modules-ready event. All 26 match, including COMPRESSOR and SPRING; no FX word is ignored. Resident-P differences are six core-A and three core-B meter words; no DMA-mask operand differs in this pair.

**Base 0.7.9 versus original 1.40C: behaviourally identical in the bounded proof, not wholly byte-identical.** Twelve arrays per core/helpers match after documented relocation normalization. The base's existing COMPRESSOR bridge changes four words per core (176/180 words match). Dormant bridge prefixes reproduce displaced stock state over 16,384 seeded DSP-interpreter comparisons, including registers/status, stack/return state and X/Y memory. `stock-fx-qualified.log`, `stock-fx-bridge-qualified.log` and `FX_EVIDENCE.md` hold the earlier proof; the base and captured FX code are unchanged. Michael explicitly accepted this result. No exhaustive-state or physical audio/timing equivalence is claimed.

## Corrections and limits

The expanded reference first exposed additive MIDI memory-watch registration duplicating queued bytes. Each ring is now registered once, and raw UART is independently cross-checked. A real queued last-step chord leak across pattern/Part boundaries was fixed in `32019deda`. A further real PROJECT-menu WRITE leak was reproduced and fixed in `01862ba23`; the original SETUP guard alone was insufficient.

Persistence fixtures now enter the generator through real SRC/AMP navigation and assert page ownership, select channels from observed saved values, preserve empty Set/AUDIO directories omitted by file-only card extraction, and require an actual saved bank-file change after WRITE. Stock's DISARM ALL toast is allowed to expire: repeated NO refreshed it indefinitely. Legacy migration uses an unselected track while separately preserving already-selected Part settings. No musical assertion, card wait or equality expectation was relaxed. Failed/interrupted runs remain retained; they are not passes. The first full check overlapped doctor's temporary published-tree staging and failed generation; a subsequent sequential full check passed.

LOCK/LEN/SCAL/DENS/SCALE/ROOT and generator choice follow stock Part persistence. MODE/register anchors and WRITE centres use owned DRAM plus saved-project comments; unsaved DRAM is lost on reinstall/power-cycle. Saved Part choice wins; FIRST is ignored. Legacy W=87 centres are read only, outside valid AKL KEY 0..84; new WRITE never stores those shared bytes. AKL locks remain intact and inert while Turing owns the track. WRITE uses `key:PUSHA@MIDI AMP`; covering windows/popups suppress it.

Current project/step/PLAY/chord/push detours are exclusive. Shared project hooks, push callbacks and a multi-generator per-step ABI need separate owner-reviewed base work. No base/host/FX patch or dependency on another module is part of this draft.

Targeted runtime on 0.7.7 remains untested. A source-derived capability test (ABI 10, mandatory features 135, maxSites/maxCopies 128 at `46b979ddb`) **admits** the package; it does not refuse it by version number. No semantic base-version floor is encoded. Later compatible bases are not artificially digest-pinned, and no later-base qualification is implied.

Physical install/Keep/Undo/removal, listening, dense physical MIDI traffic, CPU price, Part/channel changes under load, physical persistence, whole-set headroom and release screenshots remain **not tested**. Earlier 0.5.0 comprehensive engine/clock/models/backend results remain historical, not fresh qualification of changed 0.5.1 paths. No push, PR, external post or hardware access occurred.

## Reproduction

Use Node 24, ColdFire tools, Python 3.11 with Unicorn for linked tests, and Python 3.15 for the repository SDK suite. Private stock/tooling paths are required and are never redistributed.

```sh
python3.11 sdk/drafts/turing-machine/generate.py --check
TURING_REFERENCE_DIR=/read-only/turing-arpgen/sdk/octabam/modules/turing-machine \
  /private/unicorn-venv/bin/python sdk/drafts/turing-machine/test_port.py -v
/private/unicorn-venv/bin/python sdk/drafts/turing-machine/test_runtime.py -v
python3.11 sdk/drafts/turing-machine/test_import.py -v
python3.11 -u -B sdk/drafts/turing-machine/verify.py \
  --base /private/base079 --package /private/review-turing24-overlay.mwrm \
  --native /read-only/native-tooling --emulator /private/ot_emu \
  --output /private/new-run
MODWERK_BOARD=off npm run module:doctor -- --draft turing-machine
```

Ordinary direct-backend fixtures post the transport's real inert engine wake and assert actual modules-ready. Natural Kept restoring boots forbid that wake and backend reinstall. Startup uses 250 million instructions because this base exceeds the old 50-million default. Acceptance uses the DSP interpreter, not the failed historical JIT experiment. All reference/sentinel operations are confined to private emulator memory; the candidate's protected-range read/write traps remain active in linked tests.
