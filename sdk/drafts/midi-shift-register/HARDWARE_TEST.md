# MIDI Shift Register 0.6.1-experimental — MKII release test sheet

**Michael · private Turing draft · no hardware result yet.** Work down the sheet.
Circle **Pass / Fail** and fill in notes on each row. For anything skipped, write
**Not tested** and why. Stop on failure, STOP playback, end the trial and check
the starting set. Never Keep a failed trial. Restart at 1 on any rebuild.
Run 1–11 on the bench, then 12 and the ear-checks on the flashed base.

- **Bob** means Bob may drive over USB with Michael at the unit and his OK for that run. Bob can also run offline checks. Bob never sends MIDI or SysEx.
- **Michael** means Michael alone, including MIDI sends, listening, Keep, removal, power cycles and any flash. No flash is part of this test.

Date/time ____  Tester ____  Model ____  OS ____  Project/copy ID ____  Duration ____
Tracks sounding ____  Max SHIFTREG tracks ____  MIDI destination/monitor ____  Audio routing ____

## Package handoff — Bob, offline

**LEN continuation candidate, software only.** Pin the source revision below and
verify the package before any authorized retest. Earlier hardware results belong
to earlier packages.

- File `midi-shift-register.mwrm` · 23,200 bytes · module `55c52567` · SHIFTREG ID 42.
- SHA-256 `aaeb57901d78baa7fc9d702991d4d9fafe9343441196d7c595480cc3a9852b8b`.
- Target **Modwerk 0.8.13 on Elektron OS 1.40C**, release identity
  `027aa40c9bd6153f579e1e2c6a1a18d1f071cf3dff844ea82921965b34e2eb0b`.
  Steps 6–11 use its matching **development twin in RAM**. Record both identities separately.

Use the prepared fork root on the Mac with Node 24.22.2, dependencies installed,
Python 3.12+, m68k-elf GCC 16.2.0 and binutils. Keep the filename for draft price lookup.
If the package is supplied, skip the two build lines. Always verify and archive it.

```sh
export MODWERK_BOARD=off
export PKG="$HOME/Developer/msr-0.8.13-packages/$(git rev-parse --short HEAD)/midi-shift-register.mwrm"
export RUN="$HOME/msr-runs/$(date +%Y%m%d-%H%M%S)"
mkdir -p "$RUN"
git rev-parse HEAD
git status --short
node scripts/python.mjs -B sdk/drafts/midi-shift-register/generate.py --check &&
  npm run module:dev -- midi-shift-register --build-only --out "$PKG"
shasum -a 256 "$PKG" && cp "$PKG" "$RUN/"
```

Final source revision ____  Dirty files ____  Package path ____  Final SHA-256 ____

Flashed identity ____  Development twin ____  Run directory ____
Compare all 64 digits before loading. Mismatch or stale assembly stops the run. **Pass / Fail** · Notes ____

## Prepare the unit — Michael alone

| Do | Ready when | Result and notes |
| --- | --- | --- |
| Back up the project and card set. CF in, volume down, DIN unplugged, only the MKII on USB. Use a fresh scratch project, arranger and recording off. | No music at risk. No MIDI echo or competing clock. Save before every reinstall or restart or unsaved phrases and WRITE centres are lost. | Pass / Fail ____ |
| Bank C, Part 1, stock FX. C01 has audio trigs 1, 5, 9, 13 on T1/2/3/5/6/7, samples only on T2/5. C02 empty. C03 samples on all eight tracks, every step (sample-lock them on C03 to keep C01 unchanged). C04 four steps, two tracks trigging. | C01 plays two samples. C02 is silent. C03 is busy. C04 loops short. Leave MIDI generators unused. FUNC+PART → SAVE, select C01, STOP. | Pass / Fail ____ |
| PROJECT → MIDI → CHANNELS, tracks 1–8, AUTO 11. SYNC, TRANSP RECV and PROG CH RECV on, program channel 11. Use internal tempo for the procedure. | SAVE PROJECT. No external clock. Programs 32–35 reach C01–04. | Pass / Fail ____ |

## Start the session — Bob with Michael, USB only

Reuse the shared link or start one in a separate terminal with
`npm run device -- serve --share /tmp/modwerk-share.sock`. Never start two.
In the command terminal set `export MODWERK_OT_EMU=/path/to/ot_emu` and
`export MODWERK_OT_TWIN=/path/to/0.8.13-dev-build` to the actual adapted emulator
and matching private build directory. Use these shell variables throughout.

```sh
msr_device() { npm run device -- "$@" --socket /tmp/modwerk-share.sock; }
npm run unit -- hold --for 1h --note "SHIFTREG release test"
msr_device status
msr_device do inventory
```

Match the release identity above. Record the original card set ____.
If an older Turing or SHIFTREG is Kept, **Michael alone** backs it up and removes
it stopped with `msr_device uninstall /path/to/old.mwrm`, verifies the write and reboots.
Record the clean baseline ____ · **Pass / Fail** · Notes ____

**Bob with Michael** runs `msr_device boot "$MODWERK_OT_TWIN"` once. Wait for reconnection
and the panel to unlock. `msr_device status` must identify the matching development build.
No Keep on the twin. Confirm C01 stopped and clean. **Pass / Fail** · Notes ____

## Procedure 1–10 — Michael launches, Bob may review logs

Michael alone starts the MIDI bridge in a separate terminal with
`python3 -B scripts/octatrack-midi-bridge.py` (Python with mido and python-rtmidi).
Michael runs this **once** in the command terminal. Even preflight sends MIDI.
Replace TWIN_ID with the observed ID. The price option enables
`device:price --write`, updating the draft's `evidence/cpu-price.json` and
`resources.cpuPrice`. Stop the MIDI bridge afterwards.

```sh
npm run test:procedure -- midi-shift-register --package "$PKG" --out "$RUN" \
  --price-base "MKII 1.40C, Modwerk 0.8.13 dev TWIN_ID" \
  --scene "MKII C01 Part 1, T2 and T5 sounding, stopped at start" \
  --soak-seconds 120 --soak-programs 32-35 --soak-pc-channel 11 --soak-auto-channel 11
```

| Step · operator | Check during the run | Pass when | Result and notes |
| --- | --- | --- | --- |
| 1 · Bob, offline | Read `npm run module:doctor -- --draft midi-shift-register` log. | Experimental checks green, host tests pass. List skips. | Pass / Fail ____ |
| 2 · Bob, offline | Inspect step 1 cross-compatibility against all modules. | Zero conflicts. Draft compatibility runs inside doctor, so no separate command is expected. | Pass / Fail ____ |
| 3 · Bob, offline | Compare `procedure.json` revision, dirty flag, package and SHA with handoff. | Same source and bytes, no substitution. | Pass / Fail ____ |
| 4 · Bob, offline | Read `node scripts/cycle-scan.mjs check` log. | All DSP records current. SHIFTREG itself is ColdFire only. | Pass / Fail ____ |
| 5 · Bob, emulator | Check the twin rehearsed 6, 7 and 10. Keep `emulator/device-test.md` separate. | Read, trial and rollback pass. Missing tools mean untested. | Pass / Fail ____ |
| 6 · Bob, USB | Read status, inventory and Part snapshot. Note bank/pattern/Part, mutes and focused track. | Twin answers, C01 Part 1 working = saved, stopped. | Pass / Fail ____ |
| 7 · Bob, USB | Inspect `device:test` RAM trial and `device-test.md`. | Self-test clean, no crash, stall, freeze or skipped track. Starting set restored. | Pass / Fail ____ |
| 8 · Michael | Watch the 120 s seeded soak change patterns, transport, scenes, mutes and FX. Save `soak.json` and seed. | Actual changes, no new crash, stall, loader error or frozen UI/DSP. Trial rolls back and Part restores. | Pass / Fail ____ |
| 9 · Bob, USB | Check `device:price` in `price.json` against the same SHA. Record readings below. | Both states played through, no added skips, clean rollback and limits met. | Pass / Fail ____ |
| 10 · Bob, USB | Compare final inventory and Part restore log with 6, even after a failure. | Same set, bank, pattern, Part, saved and working copies, mutes and focus. STOP. | Pass / Fail ____ |

### 9 · Release readings — Bob with Michael, USB

`device:price` takes three 8 s readings per state on C01. Record percentage
points, spread and both DSP means/peaks. Keep raw `price.json`. The draft has
no FX slot or machine descriptor. The runner prices it unused and skips
automatic `inUse`, `--curve` and pick admission. Use the extra readings in 11
for active MIDI tracks. Label them **manual**. Leave automatic fields unmeasured.

| Reading | Compare | Result and notes |
| --- | --- | --- |
| Idle | Absent → installed unused. Frame interrupt ____ → ____ (increase ≤0.2 points), CPU ____ → ____ (change within ±2 points). | Pass / Fail ____ |
| Mean cost | Record `atRestAdds.frame` ____ and price `max(0, delta)` ____ % of frame. DSP T1–4 ____ T5–8 ____ spread ____. Confirm no skipped frames. | Pass / Fail ____ |

## 11 · Hands-on RAM trial — Bob with Michael, USB

**Panel key** · MIDI → track → FUNC+SRC. Set CHAN to the track number, DOWN
to SHIFTREG, YES, NO. AMP knobs **A** MODE, **B** LOCK, **C** LEN, **D** SCAL,
**E** DENS. FUNC+AMP, **release FUNC**, then A SCALE, B ROOT. NO returns.
To WRITE, set MODE ON, close overlays and push A without turning, then release.
**Restart** means STOP then PLAY. PLAY during playback pauses.

**Trial command** · Take the stock reference first. When asked to start a trial,
use another terminal in the same checkout with the same `PKG` path and run
`npm run device -- test "$PKG" --seconds 3600 --socket /tmp/modwerk-share.sock`.
Wait for the trial to start. In the command terminal check `msr_device do 'inventory inuse'`
for module `55c52567` before each handoff. **Undo** means close menus, STOP,
Ctrl-C the trial and wait for rollback. Discard observations after timeout.

For each load reading use `msr_device do 'STOP w500 PLAY w2000 guard w8000 stats guard STOP'`.
Read the second guard's mean and maximum. Compare cumulative skips and
`msr_device do health` before and after each run. No new stalls or skips.

| Check | Do and observe | Result and notes |
| --- | --- | --- |
| Stock reference | C01 without the package, longest frame ____%. Require ≥75% for the curve. If lighter, try the same trigs on T1–6, save and repeat from 1. | Pass / Fail ____ |
| Screens | Start trial. Capture chooser, AMP and page 2 with `msr_device do "png:$RUN/chooser.png"` (repeat as main.png and scale.png). Turn A–E, then SCALE/ROOT. Check SHIFTREG, labels, values, NO, stock SRC/LFO/FX and trig/scene overlays. | Pass / Fail ____ |
| Active mean | Reload saved Part 1. Measure unused, then MIDI T1 ON, LOCK 127, LEN 16, DENS 127. Repeat three times per state. Mean ____ → ____ delta ____ points. Confirm playback throughout and no new skips/stalls. | Pass / Fail ____ |
| Response curve | On C01 add MIDI T3, T6, T7 successively with T1's settings. Run the guard sequence at each count. Longest frame for 0/1/2/3/4 enabled ____ / ____ / ____ / ____ / ____%. Compare unused vs stock (rest), first track and each increment. First active <100%, no skipped renders or stalls. Stop on overload. | Pass / Fail ____ |
| Admission | SHIFTREG alone. RELOAD Part 1 before each try. Play C02 empty, STOP, choose SHIFTREG on MIDI T1, turn ON, run the guard sequence. Repeat on C01 medium. Both accept, play and keep responding, no CPU FULL, skips or stalls. | Pass / Fail · C02 ____ C01 ____ |
| MAIN and CUE | With USB Audio Main + Cue active, route a sustained loop to both. Play and run `~/.cache/modwerk-octatrack/tools/rec 8 "$RUN/take.wav" Octatrack`, then `python3 scripts/octatrack-clicks.py "$RUN/take.wav" --channels 0,1,2,3 --expect 8`. Inspect waveform for zero runs and repeated blocks. Four live channels, no gaps or duplicate blocks. | Pass / Fail ____ |
| Undo | STOP, return to C01, RELOAD Part 1, Undo. Compare identity, inventory, working Part, mutes and focus with 6. All match. | Pass / Fail ____ |

## 12 · Michael alone — hands, ears and persistence

Only after 1–11 pass. Renew the hold if needed. Power-cycle back to the flashed
release. Match `msr_device status` and `msr_device do inventory` to the release
baseline. **Pass / Fail** · Notes ____

Route MIDI OUT to a monitor and synth, no echo. Raise volume gently. Bank A,
16 steps, A01/A03 Part 1, A02 Part 2, A04 spare. Start with empty audio tracks.
Record each take from step 1. Use PROJ → PROJECT for SAVE / RELOAD PROJECT.

| Case | Do | Pass when | Result and notes |
| --- | --- | --- | --- |
| Stock reference | Before trial, A01 MIDI T1 ch 1, ARP off, trigs 1/5/9/13 with a velocity lock. Record two bars through STOP. SAVE PROJECT. | Four attacks per bar, note-offs, no hanging note. Keep the trace. | Pass / Fail ____ |
| MODE OFF | Start the same timed trial. Select SHIFTREG on T1, leave MODE OFF. Repeat the take. Toggle ON then OFF and restart. | Stock MIDI out matches both OFF takes in channel, pitches, velocity, timing, note-offs and rests. | Pass / Fail ____ |
| #30 NOTE centre | MODE ON, TRAN 0, LOCK 127, DENS 127, SCAL 0, SCALE OFF. Set SRC NOTE to MIDI 61. Change ROOT C → D. Try MAJ C, MAJ D, then MIN C with NOTE 64. | OFF gives 61 for either root. MAJ C gives 60, MAJ D gives 61, MIN C gives 63. SCAL 64, SCALE OFF, NOTE +12 moves the same locked contour up an octave. ROOT stays absolute. | Pass / Fail ____ |
| #29 page two | From AMP, try FUNC+AMP then release FUNC. NO back. Double-tap AMP ten times from page 1, stopped and playing. Film the transition. | SCALE/ROOT appear directly and edit correctly. Record any transient stock ARP menu, wrong knob or stuck page as Fail. The shared-base flash is still open here. Holding FUNC deliberately shows stock. | Pass / Fail · flashes ____ |
| Short LEN | Use a spare MIDI track with no NOTE locks or pitch LFO. Set MODE ON, default NOTE, TRAN 0, SCALE OFF, DENS 127, LOCK 127. At SCAL 0 check for one constant pitch over the whole pattern. Set SCAL 64 and restart at LEN 2, 3, 4, 5, 6, 7 and back. | Count two cycles each. Each repeats after LEN steps with the same shorter prefix. No silence or phase slip. | Pass / Fail · lengths ____ |
| LOCK and WRITE | A02 T1 ch 1, place a VEL lock on step 1. SHIFTREG ON, LOCK 127, LEN 16, DENS 64. Record a bar with notes and rests. STOP, push A. Restart ON, then OFF. | MIDI TRACK WRITTEN, MODE stays ON until turned off. Both takes match the bar. NOTE locks, rests and the VEL lock survive. Leave A02 OFF. | Pass / Fail ____ |

## PR #45 ear-checks

**Michael alone · #31 / #48 · RAM trial.** Return to A01 MIDI T1, SHIFTREG ON,
default NOTE, SCAL 64, SCALE OFF, DENS 127. Clear NOTE locks and pitch LFOs.
Record a reference from PLAY at LEN 32, then compare the slots below, numbered
from zero. Keep playing through live edits. Allow for already queued notes.
The index is the next slot to be evaluated, which can be ahead of what you hear.

### 8. LEN 2 → 16 → 2 at LOCK 127 keeps the phrase

| Retest | Do | Expected | Result |
| --- | --- | --- | --- |
| Prefix | Change 2 → 16 → 2 live. Then STOP and PLAY. | The same two slots return, possibly rotated. PLAY restores their opening order. | ____ |
| Grow | At LEN 8 with index 5 next, turn to 16. | Hear 5, 6, 7, then 8 through 15 before 0. The settled loop repeats every 16 steps. | ____ |
| Shrink | At LEN 16 turn to 8 with index 13 next. Repeat with index 5, then 8. | Next slots are 5, 5 and 0 respectively. The eight slots match the reference. | ____ |
| Large jump | Grow 8 → 32 with index 5 next. | Continue through slot 31, then wrap to 0. | ____ |
| Gradual sweep | Start at 8 with slot 5 next. Add one to LEN per note through 16. | Slots 5–12 in order during the eight turns, then 13–15 and 0. | ____ |
| SCALE | Mid-loop, switch FUNC+AMP page two from MAJ C to MIN C just before a known E. Leave SCAL alone. | The next E becomes E-flat. The contour continues at the same slot. | ____ |
| DENS, decision pending | LOCK 127, sweep DENS 64 → 0 → 127 → 64. Record attacks and rests. | Current build goes silent, plays every step, then restores the rhythm. Flag the difference from the proposed frozen gates. | ____ |
| WRITE | With a 16-step pattern at LEN 16 and index 13 next, turn down to 8 and immediately push A before evaluation. Compare ON with the written trigs OFF, aligned by pattern step. | WRITE starts on the next pattern step with slot 5. The live loop continues untouched. Repeat stopped and check slot 0 starts the written bar. | ____ |

Result: Pass / Fail / Not tested · Notes ____

### 9. LOCK 102, including jumps such as 16 → 3 → 16

| Retest | Do | Expected | Result |
| --- | --- | --- | --- |
| Live jumps | Record LEN 16 from PLAY. At index 11 jump to 3, then return to 16 with index 1 next. | Hear 2, 0, 1 in the short loop. Rejoin at 1 on growth. The original 16 slots still repeat. | ____ |
| Save and reload | STOP at LEN 16, SAVE PROJECT, change LEN to 2, RELOAD PROJECT, PLAY. | LOCK 102 and LEN 16 return. The first 16 notes match the opening reference from slot 0. | ____ |
| Stopped edit | STOP, set LEN 2 and PLAY. | Start with the same first two notes, regardless of the previous live index. | ____ |

Result: Pass / Fail / Not tested · Notes ____

### 10. LOCK below 96 at the default LEN 16

Set LOCK 64 and play at least eight bars. At least one step must change pitch.
A frozen melody fails even if rests move. Avoid 95 for this short listen as flips are rare.

Result: Pass / Fail / Not tested · Notes (changed step and pitches) ____

### 11. Texture at locked LEN 8 and above

LOCK 127. Listen for several bars each at LEN 8 ____, 16 ____ and 32 ____.
Each must repeat. The overlapping windows can sound different from the old
rotating phrase. Fail if any length drifts or LEN 16 is musically unusable.
Record the judgement even when all three repeat.

Result: Pass / Fail / Not tested · Notes (LEN 16 texture and verdict) ____

## 12 continued · Michael alone — first step, timing and saves

| Case | Do | Pass when | Result and notes |
| --- | --- | --- | --- |
| #46 / #55 NEI | A01 T1 ON, LOCK 127. Stock MIDI T2 ch 2, one note on step 1. In grid hold TRIG 1 + RIGHT for MICRO TIMING, select NEI with LEVEL. STOP at T1 DENS 127, change to 0 while stopped, PLAY. Reverse 0 → 127. Try 127 → 64. If step 1 sounds, let LOCK 64 mutate the phrase, relock at 127 and retry for a rest. | On the **first** step T2 fires only with a T1 note. No stale attack on a rest. At 64 judge the observed gate, never assume a rest. | Pass / Fail · 0 ____ 127 ____ 64 ____ |
| !NEI | Repeat with !NEI, including a small positive timing offset on T2. Try T2 SHIFTREG ON with a distinct conditional CC lock, then DENS 0 on T2. | Stock T2 fires only on T1 rests, with its offset. Enabled T2’s lock follows the inverse gate even at DENS 0. No extra note. Return T2 to ARP and clear its trig. | Pass / Fail ____ |
| Two tracks and scenes | Load a loop on audio T5. Set two scenes with different filter cutoffs. MIDI T1 ch 1 LEN 5, T2 ch 2 LEN 7, both ON, LOCK and DENS 127. Edit and mute T2, move the crossfader between two different audio scenes. | T1 stays in time and unchanged. T2 returns on grid. Scene locks work on stock pages. STOP releases both. Return T2 to ARP. | Pass / Fail ____ |
| External clock | Enable CLOCK and TRANSP RECV. From one source send START, change 90 → 130 BPM, try swing and half speed, queue A02 at the loop, STOP and restart. | Notes follow stock steps, speed and swing through transition, no doubling, drift or stuck notes. Disconnect clock, restore 1× and straight timing. | Pass / Fail ____ |
| Part and pattern | A01 T1 ON, LOCK 127, LEN 5, SCAL 64, DENS 127, MAJ C. Note five pitches, FUNC+PART → SAVE. Change all seven controls on A03, check A01, then FUNC+PART → RELOAD. | A01/A03 share edits and recover all saved controls and choice. A02 unaffected. Restart gives the original A01 five notes ____. | Pass / Fail ____ |
| Copy and clear | Give A04 its own locked phrase on Part 1. With grid off copy A01 (FUNC+REC), paste to A04 (FUNC+STOP), then clear A04 (FUNC+PLAY). Check grid and restart each time. | Stock trigs copy then clear. A04 keeps its own register. A01 unchanged. WRITE centres do not copy or clear with patterns. | Pass / Fail ____ |
| FX regression | A01 audio T5. FUNC+FX1, choose stock filter, YES. FUNC+FX2, choose SPRING REV, YES. Play, sweep mix, switch patterns and return. | Stock choices present, filter and spring tail audible, dry/wet responds, no glitch or lost MIDI. | Pass / Fail ____ |
| Project reload | A01 ON LEN 5. A02 LEN 7, MODE OFF with WRITE trigs. SAVE PROJECT, change both modes and lengths, RELOAD PROJECT. | Settings, A01's five notes, A02's written bar, FX and SPRING REV return. | Pass / Fail ____ |

## Stress and Keep · Michael alone

**Flood recipe** · Work on the saved scratch copy. Silence audio tracks. A01/Part 1
and A02/Part 2, T1 ch 1 ON in both, LOCK and DENS 127, LEN 5 and 7 respectively.
Enable CLOCK, TRANSP and PROG CH RECV, channel 11 for program changes. No other
clock. Start on A01. Start the MIDI bridge as in step 8. For each run set
`STATE=trace`, `STATE=ram` or `STATE=kept`. Run this, then stop the bridge.

```sh
python3 -B sdk/drafts/midi-shift-register/midi_flood.py --pc-channel 11 \
  --listen Octatrack --log "$RUN/flood-$STATE.json"
```

Require every line PASS, 10 s at 240 BPM, about 1,040 messages/s, A02 at 3 s,
STOP mid-note at 5 s, START at 5.5 s, A01 at 7 s. Both phrases resume, keys
respond, module remains loaded. Count and explain drops. No stuck notes after
final STOP + 2 s. No received notes means untested. If T1 leaves by DIN only, use the
computer’s DIN input name for `--listen` and keep DIN IN disconnected.

| Case | Do and observe | Result and notes |
| --- | --- | --- |
| Worst-event trace | RAM, separate take. With a ColdFire event counter, enable SHIFTREG on all 8 MIDI tracks in both Parts. Exercise first-step locks, WRITE and LOCK/LEN/DENS extremes under the flood. Log peak cycles and triggering event. No hangs or missed deadlines. Without a counter mark unmeasured. | Pass / Fail · trace ____ |
| RAM flood | RELOAD PROJECT. Run the recipe with just T1 enabled in each Part. Record sent, received note-ons, drops and hangs. RELOAD PROJECT to undo flood edits. | Pass / Fail ____ |
| Undo | SAVE PROJECT, STOP, exit menus, end trial. Verify original release inventory and stock playback. Do not save while the module is absent. | Pass / Fail ____ |
| Keep and power cycle | Confirm flashed identity, STOP, `msr_device install "$PKG"`. Wait for verified card write. RELOAD PROJECT, edit LEN and WRITE again with MODE ON, set A02 OFF. Record both takes ____. SAVE PROJECT, wait for card idle, power off/on. Expect normal startup. | Pass / Fail ____ |
| Restore from card | `msr_device do 'inventory restore'` lists the module loaded without LEFT OUT or MODULES HELD. Compare both patterns, written notes, saved edits and FX with the pre-reboot take. | Pass / Fail ____ |
| Kept flood | Repeat recipe after reboot. Same limits. Record totals and drops separately. RELOAD PROJECT. | Pass / Fail ____ |
| Removal | STOP, close menus, `msr_device uninstall "$PKG"`, wait for verified write, power-cycle. Check inventory against baseline. Open the project with ARP off. A02 plays stock written trigs. Restore any prior set from backup. | Pass / Fail ____ |

## Worst case and record — Bob offline, Michael supplies observations

Use separate matched CF METER captures for the benchmark. A MAIN/CUE take
or a MIDI flood log alone cannot give chip cycles. Mark missing inputs untested.

| Check | Action and acceptance | Result and notes |
| --- | --- | --- |
| ColdFire worst case | Compare the RAM trace peak with the static bound and event deadline. Record method and conditions. Measured cycles/event must fit both. | Pass / Fail · worst ____ budget ____ |
| Stock benchmark | Decode matched stock and candidate CF METER T8 captures under the same flood with `python3 sdk/octabam/tools/harness/cfmeter.py FILE.wav --lr 14,15` for 16-channel takes. Longest interrupt increase ≤36.28 µs per 362.8 µs frame, idle loss ≤10 points. | Pass / Fail · stock ____ build ____ |
| `perf:audit` | Start from `npm run --silent perf:audit -- template coldfire`. Fill module, version, cycles, load and measured stress in `sdk/drafts/midi-shift-register/evidence/performance.json`. Run `npm run perf:audit -- check sdk/drafts/midi-shift-register/evidence/performance.json --stamp` only with fresh evidence. Require no failures and a source stamp. | Pass / Fail · log ____ |
| Close | Michael releases the hold with `npm run unit -- release` after removal or on early exit. Keep `procedure.md`, `procedure.json`, logs, price, soak, captures and this sheet together. Check the original set and project are back. | Pass / Fail ____ |

Step 12 · Michael alone · **Pass / Fail** · Sound, timing and recovery in his own words ____

Actual image SHA-256 ____  Conditions and limitations ____  Untested cases and reasons ____

Local report path ____  Reviewed by / how ____  Tested on a unit ____

Keep firmware, cards, dumps and raw logs private. Transfer sanitized results to
TESTING.md with the tester, date, exact source, image and package hashes. Label
emulator evidence separately. A functional report stays **reported**. Missing
measurements stay open. Bob can copy the table below for the PR. Fill each result
with pass, fail or “not run” and the reason.

## Edge cases

| Case | Why this change makes it a risk | How run | Result |
| --- | --- | --- | --- |
| MODE OFF | A step hook could alter bypassed MIDI | Compare stock and OFF note traces through STOP | |
| LEN 2–7 | Short loops use separate byte masks | Sweep both ways and compare prefixes | |
| LOCK and WRITE | Printing could advance the register or lose locks | Compare locked live, written and OFF bars | |
| SCALE/ROOT #30 | Key snapping could move the NOTE centre | SCAL 0, NOTE 61/64, OFF, MAJ C/D and MIN C | |
| LEN 2→16→2 #31 | Growing the loop could overwrite its prefix | Ear-check 8 at LOCK 127 | |
| LOCK 102 | Partial lock or reload could change slots | Ear-check 9, 16→3→16 and reload after LEN 2 | |
| LOCK below 96 | Fixed slots could freeze pitch | Ear-check 10, eight bars at 64, LEN 16 | |
| Locked texture | Overlapping windows change the contour | Ear-check 11, LEN 8/16/32 and musical verdict | |
| First-step NEI #46 | STOP can leave a stale true gate | Change DENS while stopped, compare T1/T2 first notes | |
| First-step !NEI #55 | Inverted gate or CC lock could survive a rest | Reverse gates, offset T2 and test its lock at DENS 0 | |
| Page two #29 | Shared AMP handler may flash stock ARP | Film FUNC+AMP and repeated double taps | |
| Tracks and scenes | Shared controls could leak across tracks | Two channels, different LEN, mute and crossfade | |
| External clock | Generator might drift on a tempo or Part change | Follow one clock, swing, half speed, STOP and restart | |
| Part save/reload | Part controls could leak or reset | Edit shared A03, reload A01, compare A02 | |
| Pattern operations | Stock edits could overwrite private anchors | Copy, paste and clear A04, check both loops | |
| Stock FX | Generator pages could displace stock choices | Filter and SPRING REV, play and reload | |
| Project save/reload | New project hooks could lose anchors or WRITE centres | Recall opposite modes and compare both takes | |
| Load and admission | More generators could cause skipped renders | Manual 0–4 tracks on C01, select alone on C02 and C01 | |
| MIDI flood | Part changes mid-note could strand notes | Run 10 s in RAM and Kept, check final tail | |
| Undo | RAM trial might leave hooks active | End trial, compare inventory and stock playback | |
| Keep and power cycle | Card restore could lose the generator or edits | Verify install, save, cold boot, replay both patterns | |
| Removal | Saved project could depend on the package | Uninstall, reboot and play written trigs | |
