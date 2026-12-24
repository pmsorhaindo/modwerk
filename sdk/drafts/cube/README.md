# CUBE

A wavetable source machine for Octatrack audio tracks 1-4. It has two oscillators over an original
8 x 8 x 8 cube of single cycles (made by `generate_cube.py`, with no third-party wavetables), X/Y/Z
morphing, thru-zero FM from B into A, unison, TONE quantisation, and trig and hard sync.

This is a **source draft for the emulator**. Its private OS 1.40C build uses static stock
(`OCTABAM_STATIC_STOCK=1`) with no DSP loader. Both FX choosers keep every stock effect,
including SPRING REV. The draft has no USB package or library entry. The current base would
need a shared machine registration and a different way to load the voice before this could
be installed alongside other modules. Do not use `module:dev` or flash the emulator image.

**Back up projects first.** Saving makes the CU/1 to CU/2 conversion permanent.
CUBE settings on tracks 5–8 are removed. Test only on copies.

## Build and test

Run from the repository root with Node 24, Python 3, a C++17 compiler, CMake and
m68k-elf GCC 16.2.0. Install the repository dependencies with `npm ci`. These checks
need no firmware.

```sh
python3 -B sdk/drafts/cube/test_cube.py -v
python3 -B sdk/drafts/cube/generate.py --check
npm run module:doctor -- --draft cube
```

For the DSP host and emulator, build the SDK's pinned tools in a temporary directory.
Keep the directory outside all checkouts. Skip the subshell if `tools` already points
to an Octabam root with the patched assembler, disassembler, libraries and emulator.

```sh
scratch=$(mktemp -d)
tools="$scratch/ot"
mkdir "$tools"
cp -R sdk/octabam/tools sdk/octabam/scripts "$tools/"
# The emulator CMake project also declares a Tape Echo CPU test.
mkdir "$tools/modules"
cp -R sdk/octatrack/modules/tapeecho "$tools/modules/"
(
  set -e
  cd "$tools"
  bash scripts/vendor.sh dsp56300 mc68k
  cmake -S vendor/dsp56300 -B vendor/dsp56300/build -DCMAKE_BUILD_TYPE=Release
  cmake --build vendor/dsp56300/build --target dsp56kDisassemble dsp_asm -j4
  cmake -S tools/emu/ot_emu -B out/emu
  cmake --build out/emu --target ot_emu -j4
)
CUBE_WORK="$scratch/host" CUBE_TOOLS="$tools" python3 -B sdk/drafts/cube/verify.py dsp
```

For the full comparison, set `STOCK` to your own unmodified Octatrack 1.40C BIN file.
Use a fresh work directory each time. The builder checks the input hash, the DSP seam
and the stock payloads, then verifies BIN and SysEx round trips in memory. It writes
the raw OS for the emulator, not install media. The exhaustive stock comparisons can
take a long time. To repeat individual sections, replace `all` with a comma-separated
list of steps from `verify_static.py`. Run `part` to check migration and stock acceptance.

```sh
work="$scratch/image"
python3 -B sdk/drafts/cube/build_static.py --stock "$STOCK" --work "$work" --tools "$tools"
(
  cd "$work" || exit 1
  mkdir scratch
  TMPDIR="$PWD/scratch" python3 -B modules/cube/verify_static.py all \
    out/mainos_bus.bin out/platform/runtime/runtime.elf out/raw/section_3_MAIN_OS.bin
)
```

Delete the temporary directory after testing. It contains firmware, scratch cards,
diagnostics and generated output. Keep all of it out of Git.

## Where it is

- **Tracks 1-4.** Pick CUBE in the machine list (FUNC+SRC, or the main chooser). It is the sixth
  row, after PICKUP. On tracks 5-8 the lists keep stock's five rows.
- **SRC page:** `PTCH FM MIX` / `X Y Z`.
- **Press SRC again (OSC B):** `BPCH LAW LINK` / `BX BY BZ`. A further press goes back to SRC.
- **Double press SRC, or FUNC+SRC (SETUP):** `FINE OCT UNI` / `TONE MORPH SYNC`. This page is
  never in the single-press cycle.
- **UNI target:** in SETUP, push the UNI encoder (C) without turning it. Each push cycles the
  target A -> B -> BOTH, and the UNI label shows it. BOTH detunes A down and B up by the UNI
  amount. A new CUBE track starts on B.
- **The track letter** is `c`. FLEX's is `F`.
- **LFO SETUP PMTR** names CUBE's own SRC parameters on a CUBE track.

The six SRC controls use FLEX playback slots. OSC B and SETUP values are
Part settings and cannot be parameter-locked or modulated. The PMTR screen
comparison checks that the drawing changes. Actual LFO modulation and step
locks still need testing.

PTCH 64 is C4. Five FLEX units make a semitone, so 4 and 124 give one octave
down and up. **Earlier CU/1 and CU/2 patches now play one fifth of their old
PTCH transposition** (+10 semitones becomes +2). This unreleased draft keeps
the saved byte and signature. Retune affected patches. OCT, FINE and BPCH
keep their previous units.

### Saved Parts

CUBE tracks carry a CU/2 signature in NEIGHBOR playback bytes. SETUP lives in
NEIGHBOR's six unused SETUP slots. LINK, LAW and BPCH fit FLEX SETUP slots A,
E and F. Two flags in B and C select the UNI target. This keeps all saved values
inside the ranges stock 1.40C checks even without CUBE installed.

The previous CU/1 layout put values such as FINE 64 in a four-position FLEX
slot. Stock can reject the bank. Use a copy of an old project for testing. The
private image converts CU/1 settings on T1–T4 before validation. Only the new
image understands CU/2. Loading it in older CUBE builds is unsupported.

Plain 1.40C sees FLEX with the CUBE playback bytes. X becomes RATE, Y
becomes RTRG and Z becomes RTIM. If the signature survives stock edits,
returning to CUBE reuses the edited bytes. In the emulator, editing RATE
and saving on stock changed X when the project reopened in CUBE. Avoid
saving over your original.

## How it fits the stock OS

- **Builder.** `manifest.py` describes the draft. Only the private build stages
  `static_manifest.py` and `static_remix.py` with the SDK's tools. The card builder sees
  CUBE and stock effects only. USB effect IDs outside its 32-entry table cannot alias
  a card entry. The build reuses the platform loader's pre-boot upload. It reserves
  1,707 arena pages, including the runtime and the 256 KiB wave bank.
- **DSP.** The seam stub and engine form one extra program record in payload B. The
  444 words occupy P:0x1d9f through P:0x1f5a, leaving 165 words. The stock source call
  at P:0x1a2 branches to the stub, which keeps the stock path for other machines.
  Payload A is byte-identical to stock.
- **Why tracks 1-4.** Core 1 runs tracks 1-4. Core 0 (tracks 5-8) has 33 free words, and a static
  build could only make room there by taking a stock effect's code. Four CUBE voices are charged
  640 cycles/sample against core 1's 829 remainder (`verify.py dsp`, step 4a).
- **ColdFire.** These are DRAM units (`machine.s`, `cube.c`): the chooser and Part seams Analog BD
  measured, the SRC page select, the knob routine, the track strip letter and the LFO PMTR name.
  `cube_rows` gives six machine rows on T1-T4 and five on T5-T8.

Each waveform takes 16 blocks to send. Pending oscillators take turns, with
a refresh after 96 quiet blocks per oscillator. The DSP checks the transfer
serial, destination and chunk order, and publishes only a complete cycle.
If a commit went missing and the sender names the playing buffer, the DSP
uses the inactive one. New voices mute each oscillator and its FM contribution
until its cycle is ready. The control ring starts at X:$2878, clear of the USB
load meter at X:$2840.

## Compatibility

- The standalone image takes no other module. Analog BD uses the same machine row,
  track source seam and payload B upload. Track Solo also claims a double tap of
  the track key. Both conflicts are declared in `octamod.module.json`.
- **Saved work.** A Part from the CUBE1 test build with CUBE on tracks 5-8 loads with those tracks
  as FLEX at FLEX's defaults, and their CUBE settings are dropped. The same happens to a CUBE track
  pasted onto tracks 5-8. Tracks 1-4 keep their CUBE settings.

## Changes to stock flows

- The machine lists of tracks 1-4 have a sixth row (CUBE). Tracks 5-8 are unchanged.
- On a CUBE track only, these work differently: a single SRC press toggles SRC and OSC B, a double
  press opens SETUP, a push of SETUP's UNI encoder cycles UNI's target, and a double tap of the
  track key opens no sample pool (CUBE has none). The code paths are keyed on the CUBE signature,
  so FLEX tracks keep stock's behaviour (CUBE1's gate checked the double tap; this build's gate
  does not).

## Verification

`PORT`: emulator only (`verify.py dsp`, `verify_static.py`). This build has not run on hardware.
MKII hardware verification is pending. See [TESTING.md](TESTING.md) for results by build.
