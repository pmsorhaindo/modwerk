# CUBE

A wavetable source machine for Octatrack audio tracks 1-4. It has two oscillators over an original
8 x 8 x 8 cube of single cycles (made by `generate_cube.py`, with no third-party wavetables), X/Y/Z
morphing, thru-zero FM from B into A, unison, TONE quantisation, and trig and hard sync.

This is a **source draft for the emulator**. Its private OS 1.40C build uses static stock
(`OCTABAM_STATIC_STOCK=1`) with no DSP loader. Both FX choosers keep every stock effect,
including SPRING REV. The draft has no USB package or library entry. The current base would
need a shared machine registration and a different way to load the voice before this could
be installed alongside other modules. Do not use `module:dev` or flash the emulator image.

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
take a long time. Replace `all` with a comma-separated selection from `fx,fxaudio,fxid,
dspmem,ui,four,save,clock` to repeat specific sections.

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

The SRC parameters sit in FLEX's playback slots, so LFOs and parameter locks reach them as they
reach FLEX's (the LFO PMTR names are checked in the emulator; locks are not tested). The values
live in the track's FLEX and NEIGHBOR Part bytes, with the signature `CU\x01` in NEIGHBOR's unused playback bytes, so a
project saves and reloads as stock does.

## How it fits the stock OS

- **Builder.** `manifest.py` describes the draft. Only the private build stages
  `static_manifest.py` and `static_remix.py` with the SDK's tools. The card builder sees
  CUBE and stock effects only. USB effect IDs outside its 32-entry table cannot alias
  a card entry. The build reuses the platform loader's pre-boot upload. It reserves
  1,707 arena pages, including the runtime and the 256 KiB wave bank.
- **DSP.** The seam stub and engine form one extra program record in payload B. The
  459 words occupy P:0x1d9f through P:0x1f69, leaving 150 words. The stock source call
  at P:0x1a2 branches to the stub, which keeps the stock path for other machines.
  Payload A is byte-identical to stock.
- **Why tracks 1-4.** Core 1 runs tracks 1-4. Core 0 (tracks 5-8) has 33 free words, and a static
  build could only make room there by taking a stock effect's code. Four CUBE voices are charged
  616 cycles/sample against core 1's 829 remainder (`verify.py dsp`, step 4a).
- **ColdFire.** These are DRAM units (`machine.s`, `cube.c`): the chooser and Part seams Analog BD
  measured, the SRC page select, the knob routine, the track strip letter and the LFO PMTR name.
  `cube_rows` gives six machine rows on T1-T4 and five on T5-T8.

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
