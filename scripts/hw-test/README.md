# Octatrack Hardware Test Harness (Fork-only)

Reusable RAM-only hardware test harness for `midi-shift-register` (SHIFTREG / Turing Machine) on Elektron Octatrack MKII.

## Safety invariants
- **RAM-only**: uses `device serve`, `device test`, and optional `device boot <dev-twin>`. Never runs `install`, `uninstall`, `flash`, or Keep.
- **No duplicate sessions**: aborts if any `device serve` / `device test` process is running or the bench socket already exists.
- **Package integrity**: verifies exact byte size and SHA-256 before loading.
- **Passive MIDI**: `midi_listen.py` only opens a MIDI *input* port and never transmits MIDI or SysEx.

## Usage

```sh
# Pre-check & hash verify only
node scripts/hw-test/turing-hw-harness.mjs \
  --package /Users/mikey/Developer/msr-0.8.13-packages/midi-shift-register.mwrm \
  --sha256 0552005fa80eb5ab28c76726bfc885e8e61c6d2ff8da8601a508dc77e91fde88 \
  --bytes 23160 \
  --dry-run

# Full scripted run on a matching --dev twin in RAM (includes Screens, Active mean, Response curve, Admission, Soak, Undo)
node scripts/hw-test/turing-hw-harness.mjs \
  --package /Users/mikey/Developer/msr-0.8.13-packages/midi-shift-register.mwrm \
  --sha256 0552005fa80eb5ab28c76726bfc885e8e61c6d2ff8da8601a508dc77e91fde88 \
  --bytes 23160 \
  --boot-twin /path/to/dev-twin-0.8.13 \
  --soak-seconds 180
```

