# MIDI Shift Register 0.6.0-experimental — on-unit test pack

Runnable sheet for the MKII re-test of this draft on Modwerk base 0.8.8.
Checklist steps 0–7 and ear-checks 8–11 are on this sheet; step 2's MIDI
flood commands are in TESTING.md. Record every row as **Pass**,
**Fail** or **Not tested**, with the date, model, base identity and package
SHA-256. A Fail ends the run. Never Keep a build whose trial failed.

This build has not run on a unit. Agents never send MIDI or SysEx to
hardware. An agent may drive USB (build, identify, RAM trial) only while
the person at the unit is present and agrees; that USB work is not MIDI
or SysEx. Keep, power cycle, flash and listening stay with the person at
the unit.

## Identity

| Field | Value |
| --- | --- |
| Module | MIDI Shift Register (`midi-shift-register`), 0.6.0-experimental |
| Generator | SHIFTREG in MIDI NOTE SETUP; ID 42 |
| Target base | Modwerk base 0.8.8, identity `577e1747…` |
| OS | 1.40C |
| Package | `/private/msr-0.8.8.mwrm` after `generate.py --check` and `npm run module:dev -- midi-shift-register --build-only --out /private/msr-0.8.8.mwrm` |
| SHA-256 | record `shasum -a 256 /private/msr-0.8.8.mwrm` before the trial |

Scratch project, CF card in, main volume down, DIN MIDI unplugged, clock
from one source only. SAVE before a power cycle: unsaved register anchors
are lost.

## Who runs what

| Step | Who |
| --- | --- |
| Build, identify, RAM trial over USB | the person at the unit, or an agent driving USB while that person is present and agrees. Agents still never send MIDI or SysEx |
| Checklist steps 1–4 and the ear-checks below | the person at the unit (listening is theirs alone) |
| Keep, power cycle, flash, removal | the person at the unit alone |

## Checklist

Each step has a result field. Copy the filled table into TESTING.md.

### 0. Build and identify

`python3 -B sdk/drafts/midi-shift-register/generate.py --check`, then the
package command above. RAM-trial the package. **Pass:** the unit reports
base `577e1747…`, the module is active, no crash or stall.

Result: ________  SHA-256: ________  Base: ________

### 1. Project

Pattern A01 on Part 1 and A02 on Part 2, both 16 steps. MIDI track T1 on
channel 1 with SHIFTREG chosen in each Part, MODE ON, DENS 127, LOCK 127,
LEN 5 on Part 1 and LEN 7 on Part 2. CLOCK RECV, TRANSP RECV and PROG CH
RECV on. SAVE PROJECT.

Result: ________

### 2. 10 s MIDI flood

RAM trial, then again after Keep (step 5). See TESTING.md step 2 for the
bridge commands. **Pass:** the script prints PASS on every line, the unit
keeps responding, T1 plays the phrase after each program change, no restart.

Result RAM: ________  Result Kept: ________

### 3. Part save and reload

On A01 change MODE, LOCK, LEN, SCAL, DENS, SCALE and ROOT, FUNC+PART >
SAVE, change them again, FUNC+PART > RELOAD. **Pass:** saved values return,
A02 is unchanged, and at LOCK 127 the phrase repeats from step 1 when PLAY
restarts.

Result: ________

### 4. Project save and reload

MODE ON on A01, OFF on A02, WRITE on A02, note T1's first five pitches on
A01. SAVE PROJECT, change MODE and LEN, RELOAD PROJECT. **Pass:** MODE,
settings, WRITE trigs, A01's five pitches and stock audio FX including
SPRING REV return.

Result: ________

### 5. Keep and reboot

Remove any earlier Kept Turing Machine or MIDI Shift Register first, then
install `/private/msr-0.8.8.mwrm` and wait for STOP before the card write.
SAVE PROJECT, power off, power on. **Pass:** inventory lists the module,
restore loads it, edited patterns play as saved. Repeat step 2 on the Kept
set.

Result: ________

### 6. Restore

Remove the module, power-cycle. **Pass:** the project opens and plays on
stock trigs.

Result: ________

## PR #45 ear-checks

These four checks are the #31 LEN-under-LOCK listening list. Use a RAM
trial of the package named above, T1 SHIFTREG, MODE ON, DENS 127, SCAL 64,
SCALE OFF, default NOTE. After each setting press STOP, then PLAY: PLAY
while the sequencer is already running pauses it. Listen on the MIDI
destination for T1.

### 8. LEN 2 → 16 → 2 at LOCK 127 keeps the phrase

1. LOCK 127, LEN 2. PLAY. Write down the two repeating notes.
2. Turn LEN to 16. STOP, then PLAY. Write down the sixteen-note loop.
3. Turn LEN back to 2. STOP, then PLAY.

**Pass:** the two notes at LEN 2 are the same pitches, in the same order,
as before LEN 16, and they are the first two notes of the LEN 16 loop.
**Fail:** either LEN 2 note changed, or LEN 16 no longer starts with those
two notes.

Heard at LEN 2 before: ________ ________
Heard at LEN 16 (first two): ________ ________
Heard at LEN 2 after: ________ ________
Result: Pass / Fail / Not tested

### 9. LOCK 102, including jumps such as 16 → 3 → 16

1. LOCK 102, LEN 16. PLAY. Write down the sixteen-note loop.
2. Jump LEN to 3, then back to 16. After each change press STOP, then PLAY.
3. SAVE PROJECT, turn LEN to 2, RELOAD PROJECT, PLAY.

**Pass:** at LOCK 102 the stored bits do not change: LEN 3 plays the first
three notes of the LEN 16 loop, LEN 16 returns the same sixteen notes, and
RELOAD PROJECT after the LEN 2 edit brings back LEN 16 and that same loop.
**Fail:** any of those phrases changed, or RELOAD restored a different LEN
or loop.

LEN 16 loop: ________
LEN 3: ________
LEN 16 after the jump: ________
After RELOAD (LEN and first notes): ________
Result: Pass / Fail / Not tested

### 10. LOCK below 96 at the default LEN 16: the melody still changes

LOCK 64, LEN 16, DENS 127. PLAY for at least eight bars. LOCK 95 is still
below 96, but its flip chance is low enough that an eight-bar listen can
show no pitch change.

**Pass:** pitches at one or more steps change over those bars; the loop is
not a frozen melody with only rests wandering.
**Fail:** every step keeps the same pitch for the whole listen.

What changed: ________
Result: Pass / Fail / Not tested

### 11. Texture at locked LEN 8 and above

LOCK 127, LEN 8, then LEN 16, then LEN 32. After each length press STOP,
then PLAY, and listen for several bars.

**Pass:** each length repeats a stable loop, and the listener records
whether the locked contour still sounds like a usable Turing-style phrase
at LEN 16 (the overlapping-window order is expected to differ from the old
consecutive bit shifts).
**Fail:** a locked length does not repeat, or the LEN 16 loop is musically
unusable. Record the judgement even when the loop is stable.

LEN 8 repeats: ________  LEN 16 repeats: ________  LEN 32 repeats: ________
LEN 16 texture judgement: ________
Result: Pass / Fail / Not tested

### 7. Record

Paste each result into TESTING.md with the date, model, base identity and
package SHA-256. Emulator results are not hardware evidence.

## Edge cases for the pull request

| Case | Why this change makes it a risk | How run | Result |
| --- | --- | --- | --- |
| LEN 2→16→2 at LOCK 127 | Locked LEN must keep the stored prefix | Unit ear-check 8 | |
| LOCK 102, 16→3→16, reload after LEN | Locked range includes 102; reload must restore LEN and phrase | Unit ear-check 9; emulator `len-prefix` / `len-reload` | |
| LOCK below 96 at LEN 16 | Unlocked mutation must still move pitch | Unit ear-check 10; host distribution check | |
| Locked LEN ≥ 8 texture | Fixed-slot contour differs from the old rotating history | Unit ear-check 11 | |
