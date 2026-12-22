# Provenance and licences

Recorded 22 December 2026 for MIDI Shift Register 0.6.0-experimental
(`sdk/drafts/midi-shift-register/`, named Turing Machine through 0.5.2).
This file lists every source the draft's code, tests and docs came from,
with the repository, the exact commit, the licence, and whether any code
was copied or only the behaviour was re-implemented.

**No CC-BY-SA or GPL source was copied.** Music Thing Modular's published
Turing Machine design files are CC-BY-SA. The Workshop Computer Turing
Machine program card is GPL-3.0-or-later. Neither tree's files appear in
this draft, in the M1 prototype, or in the later generator-host port.
The looping shift-register idea is credited as inspiration. The C, assembly,
tests and docs here were written in this fork.

Issue [#49](https://github.com/pmsorhaindo/modwerk/issues/49) asked for this
record. [#37](https://github.com/pmsorhaindo/modwerk/issues/37)'s
credits-and-licences line can be ticked from it: MIT, author credit, and
every ported or linked source pinned below.

## Verdict

| Question | Finding |
| --- | --- |
| Was any Music Thing Modular source copied? | No. See the two Music Thing rows. |
| Was any CC-BY-SA source copied? | No. |
| Was any GPL source copied? | No. |
| Was an octabam Turing module ported? | No. `sambanks/octabam` has no `modules/turing-machine`. This draft is original module source, built with this repository's octabam SDK. |
| Does this folder vendor octamax source? | No. `LICENSE` keeps octabam's octamax notice because the SDK is built with that tree. |
| Does Michael need to decide a share-alike or GPL conflict? | No copied share-alike or GPL code turned up. |

## Sources

### 1. Music Thing Modular Turing Machine hardware design files

| Field | Record |
| --- | --- |
| What | Eurorack Turing Machine Mk 2 design files and documentation |
| Repo | [TomWhitwell/TuringMachine](https://github.com/TomWhitwell/TuringMachine) |
| Commit | `ad812bba9c28e91fdcb269df54e30a257cfe9c7e` (HEAD of `master`, 11 March 2021, "Update README.md") |
| Licence | CC-BY-SA 3.0, as the repository README states. GitHub reports no SPDX licence file; the tree has no `LICENSE`. |
| Copied? | **No.** At that commit the tree holds Eagle `.brd` / `.sch` files, Gerbers, PDFs, images, BOM notes and the README. It holds no C, assembly or other software. This draft contains none of those hardware files, no schematic text, and no panel artwork. |
| Used as | Inspiration only. The README names Music Thing Modular's Turing Machine and its looping shift register. The published behaviour (a looping register, LOCK from locked to random, an eight-bit window as the note) is the idea. Ideas and published algorithms are free to use. |

The product page [musicthing.co.uk/Turing-Machine](https://www.musicthing.co.uk/Turing-Machine/) describes the same hardware. No page text, image or schematic from it is copied here.

### 2. Music Thing Modular Workshop Computer Turing Machine program card

| Field | Record |
| --- | --- |
| What | Workshop Computer program card `releases/03_Turing_Machine` (C++ for the Pico SDK) |
| Repo | [TomWhitwell/Workshop_Computer](https://github.com/TomWhitwell/Workshop_Computer) |
| Commit | Card path last changed at `bdc854b97c6088b0822ef74322204d2f45dc6564` (6 October 2026). Inspected again at repository HEAD `54adbe5742e3d291930fb004ef953cddb921637a` (21 December 2026). `Turing.cpp` is the same at both commits. |
| Licence | GPL-3.0-or-later, as `releases/03_Turing_Machine/info.yaml` states (`License: GPL-3.0-or-later`, creator Tom Whitwell, version 1.5.3). |
| Copied? | **No.** Compared `Rev_1_5_Code/Turing.cpp` and `Turing.h` with this draft's `turing.c` / `turing.h` and with the M1 prototype at `a8ce3b25c45762925b0163a030981759382677de`. The card is a C++ `Turing` class with `bitRotateL` / `bitRotateLflip`, an Arduino-style LCG (`1103515245`, `12345`), `DAC_8` / `note_pool` and `ComputerCard.h`. None of those names, constants or files appear in this draft. This draft's engine is C: xorshift (`x ^= x << 13; x ^= x >> 17; x ^= x << 5`), a 64-bit register in two 32-bit halves, and `tm_step` / `tm_flip_chance`. |
| Used as | Not used. Listed because #49 asked for every Turing reference implementation whose licence could clash with MIT. |

### 3. Fork feasibility study (PR #1)

| Field | Record |
| --- | --- |
| What | Documentation only: `docs/turing-machine-feasibility.md`. No module source. |
| Repo | [pmsorhaindo/modwerk](https://github.com/pmsorhaindo/modwerk) |
| Commit | PR [#1](https://github.com/pmsorhaindo/modwerk/pull/1) head `d4cf38d72816d331d986ad69f8e8650b41ac1705` (`cursor/turing-machine-feasibility-06d4`) |
| Licence | This repository's terms. The study describes the published Music Thing behaviour; it does not paste Music Thing files. |
| Copied? | The study is not in this draft folder. Later READMEs dropped the link when the draft moved. Behaviour described there was implemented in original C in M1. |

### 4. Fork M1 draft (PR #2)

| Field | Record |
| --- | --- |
| What | First module source: `sdk/drafts/turing-machine/` (`turing.c`, `turing.h`, `hooks.s`, `generate.py`, tests, README, MIT `LICENSE`) |
| Repo | [pmsorhaindo/modwerk](https://github.com/pmsorhaindo/modwerk) |
| Commit | First add `a8ce3b25c45762925b0163a030981759382677de`. PR [#2](https://github.com/pmsorhaindo/modwerk/pull/2) head `572a5be704b0e15147fb1ee68b62abb860bc0797` (`cursor/turing-machine-m1-06d4`) |
| Licence | MIT. `LICENSE` already credited pmsorhaindo, Sam Banks (octabam) and the octamax notice. |
| Copied? | Original C written in this fork. M1's `tm_step` rotated a 16-bit loop and inverted the returning bit with a LOCK chance, which is the published Turing Machine behaviour, written as new C. It is not a paste of the Workshop Computer card or of the hardware design files. |

### 5. Fork M2 draft (PR #3)

| Field | Record |
| --- | --- |
| What | Per-track registers, PLAY-time seed, per-project `#TURING_` lines |
| Repo | [pmsorhaindo/modwerk](https://github.com/pmsorhaindo/modwerk) |
| Commit | PR [#3](https://github.com/pmsorhaindo/modwerk/pull/3) head `e9c36a9662e8a9e56e429fa2f902295003e66e44` (`cursor/turing-machine-m2-06d4`) |
| Licence | MIT, same `LICENSE` as M1 |
| Copied? | Continues the M1 original source. No new third-party tree. |

Later fork drafts on the same original line, still MIT, still no Music Thing files:

| Step | Commit | PR |
| --- | --- | --- |
| Static-stock build on upstream `b5ac6142` | `c38c311d67a3d5b8cace3f3a8d3854e74372b59e` (`turing-machine`) | [#6](https://github.com/pmsorhaindo/modwerk/pull/6) |
| MIDI generator module on base 0.7.9 | `e0b7b154e5d7d38d69fef70604ecca37430dea73` (`turing-module`) | [#25](https://github.com/pmsorhaindo/modwerk/pull/25) |
| Port to base 0.8.5 | `20160c3e86f41fd7204bd2eca837d237561a42cf` (`turing-module-0.8.5`) | [#28](https://github.com/pmsorhaindo/modwerk/pull/28) |
| Base 0.8.6 | `7246781bf28591c8681363816c237fb4c048d6f1` (`turing-module-0.8.6`) | [#44](https://github.com/pmsorhaindo/modwerk/pull/44) |
| Generator-host / USB runtime port | `f8c20120fae6bf8b713b2342f2d1c6ebc1fc1137` | (on the 0.8.5 line) |
| Kept in `sdk/drafts/` | `e68185ea6aea89bf4662793498d335ab686bc72f` | |
| Rename to MIDI Shift Register | `d82f3a1812e844b6e141677646e0f412d238f9d3` | |
| This staging branch before this record | `abbb083e259ef8cb8dc03fca01d69ce13a2cfebb` (`turing-0.8.8-staging`) | [#51](https://github.com/pmsorhaindo/modwerk/pull/51) |

`test_port.py` can compare against a read-only `TURING_REFERENCE_DIR` checkout of an earlier tree of this same module (`turing-arpgen/.../turing-machine`). That is this fork's own earlier source, not a third-party Turing implementation. No public `turing-arpgen` repository was found.

### 6. octabam SDK (build system, not a Turing port)

| Field | Record |
| --- | --- |
| What | octabam remixer, schema, ColdFire codegen and firmware builder that this draft is compiled with. `manifest.py` imports `remix.schema` and `remix.stock_guard`. `generate.py` uses `sdk/runtime/m68k_codegen.py`. |
| Repo | [sambanks/octabam](https://github.com/sambanks/octabam), carried in this repository as `sdk/octabam/` |
| Commit | Initial SDK pin in `sdk/UPSTREAM.json`: `b8deefc88b2c3e5f3c6158e364eb741df1924e1d`. Later infrastructure imports keep their own pins in that file. This draft does not vendor a second octabam copy. |
| Licence | MIT, Copyright (c) 2026 Sam Banks, with the octamax notice. Full text in this draft's `LICENSE`, copied from `sdk/octabam/LICENSE`. |
| Copied? | **No octabam Turing module was ported.** A listing of `sambanks/octabam` `modules/` on 22 December 2026 has no `turing-machine`. The draft uses octabam as the build SDK, the same way other original Octatrack drafts do. `LICENSE` keeps Sam Banks's copyright for that SDK. |

### 7. octamax tooling notice

| Field | Record |
| --- | --- |
| What | Firmware analysis tooling that octabam's `LICENSE` and `THIRD_PARTY.md` credit |
| Repo | [mxldyn/octamax](https://github.com/mxldyn/octamax) |
| Commit | Public HEAD inspected 22 December 2026: `2cc66d40df4a651de0e933f636aca85b700fdff6` (11 November 2026). This draft does not pin or vendor octamax files. |
| Licence | octabam's `LICENSE` states MIT, Copyright (c) 2025-2026 Maxolydian. The public octamax tree at that commit has no `LICENSE` file at the repository root. |
| Copied? | **No.** This folder contains no octamax source. The notice stays because `LICENSE` follows octabam's. |

### 8. Shared scale SDK

| Field | Record |
| --- | --- |
| What | `scale.c` calls `modwerk_scale_snap` from `sdk/machines/octatrack/modwerk_scale.s`. The snap is Scale Quantizer's; the 52-ID mask table is octabam's catalogue. |
| Repo | Scale Quantizer: Tim Hastie, via octabam's quantizer. Masks: [sambanks/octabam](https://github.com/sambanks/octabam) `modules/scales`, vendored at `vendor/octabam-scales/` |
| Commit | Masks and octabam `LICENSE`: `755a02accbfa450b7fecfc38ad8b7bd58c6c33b0` (`sdk/imports/octabam-scales-755a02ac.json`) |
| Licence | MIT. Copyright (c) 2026 Tim Hastie (snap). Copyright (c) 2026 Sam Banks (masks). |
| Copied? | Linked from the shared SDK, not copied into this draft. `scale.c` is this module's wrapper (OFF/MAJ/MIN, historical drop at note zero). Catalogue IDs 1 (MAJ) and 6 (natural MIN). |

### 9. Published algorithms used as algorithms

| Field | Record |
| --- | --- |
| What | xorshift32 in `tm_random`; MurmurHash3 32-bit finalizer in `tm_mix` (`0x85ebca6b`, `0xc2b2ae35`) |
| Repo | Published algorithms, not a Music Thing or octabam file |
| Commit | Not applicable |
| Licence | Used as algorithms. The C in `turing.c` is this module's. |
| Copied? | The constants and the published mixing steps are the algorithm. They are not taken from Music Thing source (the Workshop card uses a different LCG). |

### 10. Modwerk base, host tests, LCD captures

| Field | Record |
| --- | --- |
| What | MIDI-generator host, project hooks and USB runtime from Modwerk base 0.8.8. Host and package tests in this folder. LCD captures in `media/`. |
| Repo | This repository |
| Commit | Staging `abbb083e259ef8cb8dc03fca01d69ce13a2cfebb` for the 0.6.0 draft this record describes. Capture identity is in `media/capture.json` (0.5.2 package `ab26f21b…`). |
| Licence | Base and builder keep their own licences. Captures: `LicenseRef-OT-UI-Documentation`, as `octamod.module.json` records. |
| Copied? | Original test and documentation files in this draft. No Elektron firmware, extracted routines or tables. Stock sites are address, length and SHA-256. |

## What this record does not do

It does not change module behaviour, generator ID 42, or the 0.6.0-experimental version. It is documentation for credits and licences. Hardware qualification of 0.6.0 remains as `TESTING.md` records it.
