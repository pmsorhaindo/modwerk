# Gate Baseline Report: Clean Upstream 0.8.6 vs. Turing / MIDI Shift Register

Recorded 22 December 2026 for fork issue
[#47](https://github.com/pmsorhaindo/modwerk/issues/47)
(*"Baseline the red gates against clean upstream 0.8.6 before pre-flight"*),
feeding pre-flight issue
[#40](https://github.com/pmsorhaindo/modwerk/issues/40).

**Fork-only record.** Nothing here was posted, opened or pushed to
`repeat98/modwerk` or `modwerk.app`. No module C or assembly code was modified.

## Summary Verdict

- **Zero failures are caused by Turing / MIDI Shift Register.**
  Every red in `npm run check`, `npm run check -- --base 0cb848239`, and
  `npm run module:doctor -- --all` is **pre-existing** (reproduced on
  unmodified upstream `origin/upstream-main-0.8.6` or introduced by upstream
  0.8.8 tests/environment prerequisites outside `sdk/drafts/midi-shift-register/`).
- `npm run module:doctor -- --draft midi-shift-register` exits **`0`** (all
  experimental gates green; cross-compatibility green beside every active
  module and the base).
- The standalone `module:doctor` CLI control
  (`MODWERK_BOARD=off node scripts/module-doctor.mjs --all --base <upstream-sha>`)
  exits **`0`** with **zero `✗` lines** on both unmodified
  `origin/upstream-main-0.8.6` (`--base e68348a10`) and the tested
  `turing-0.8.8-staging` snapshot `9d1aa2c73` (`--base 0cb848239`). By
  contrast, the catalogue Vitest case in `scripts/module-doctor.test.mjs` calls
  `doctor('--all')` without forwarding `--base`, so it still fails locally
  whenever `origin/main` is stale and no `upstream` remote is configured.
- The PR #45 handwritten-page-helper failure (`scripts/module-doctor.test.mjs`)
  is a **pre-existing 30 s timeout**: on `upstream-main-0.8.6` it timed out
  **5/5** runs at `30011–30021 ms` (actual uncapped wall time `48.09 s`); on
  the tested `turing-0.8.8-staging` snapshot (`9d1aa2c73`) it passed **7/7**
  runs (2 original runs + 2 automatic single-worker retries in full/scoped
  checks, plus 3 isolated runs that finished in `14.30–16.37 s`).

---

## Test Environment

| Item | Value |
| --- | --- |
| OS | macOS (Darwin, Apple Silicon) |
| Node.js | `v24.22.2` (`~/.nvm/versions/node/v24.22.2/bin`; `v24.13.1` is rejected on `0.8.8-staging` by `scripts/require-node.mjs` because `node:sqlite` lacks `DatabaseSync#serialize`) |
| Python | `3.15.2` (`/opt/homebrew/bin/python3`) |
| ColdFire toolchain | `m68k-elf-gcc` present (`/opt/homebrew/bin/m68k-elf-gcc`) |
| Rust / Cargo | Not installed (`cargo` missing from `PATH`) |
| Git | `git version 2.34.0` (predates `git merge-tree --write-tree`, added in Git 2.38) |
| Git remotes | `origin` only (`pmsorhaindo/modwerk`); no configured `upstream` remote (`origin/main` is at `15aabc668`, 20 Nov 2026; merge-base with tested branches is `7b2f35abb`) |

---

## Commits, Commands, and Exit Codes

### 1. Clean Unmodified `origin/upstream-main-0.8.6`

- **Commit:** `e68348a10d4e3632e88d37e5b269d54c55145df3` (`Octatrack base 0.8.6: a pattern you played keeps its CPU answer, cleaner Part changes, and seven more (#2473)`)
- **Worktree:** detached `/tmp/modwerk-upstream-086` (installed with `npm ci --prefer-offline`, removed after runs)

| Command | Exit | Duration | Summary |
| --- | ---: | ---: | --- |
| `npm run check` | `1` | `1475.38s` | Contract, generate, `lint`, `typecheck`, `build:bundle`, and deferred draft doctor (`3/3`) passed. `test`: 2 failed files / 3 failed tests (`4928` passed, `23` skipped; rerun alone on 1 worker still failed 2 files / 3 tests). `sdk:check`: `1036` executed, `96` skips in `165` jobs; 1 failed (`test_own_builder_core.py`). |
| `npm run module:doctor -- --all` | `1` | — | `191` `✗` lines: `180× module rules` (stale fork `origin/main` base) + `11× board claim` (live claims on unrelated catalog modules). |
| `MODWERK_BOARD=off node scripts/module-doctor.mjs --all --base e68348a10` | `0` | — | Diagnostic control: `0` `✗` lines across all 180 modules when compared against its true base without live board claims. |
| `npx vitest run scripts/module-doctor.test.mjs -t "tells a module that writes its page descriptor by hand"` (3×) | `1, 1, 1` | `31.42s`, `31.15s`, `31.20s` | Timed out `3/3` at `30017 ms`, `30021 ms`, `30017 ms` (`moduleCheckTimeout = 30_000`). |
| `MODWERK_BOARD=off node scripts/module-doctor.mjs analog-bassdrum` (uncapped timing) | `1` | `48.09s` | Exceeds 30 s `moduleCheckTimeout` (`22.98s` user + `11.31s` sys); exits `1` only for stale `origin/main` `module rules`. |
| `npx vitest run scripts/lane.test.mjs` (3×) | `1, 1, 1` | — | Failed `3/3` deterministically (`git 2.34.0` lacks `git merge-tree --write-tree`). |

### 2. Tested Turing Staging Snapshot (`neon/issue-47` / `turing-0.8.8-staging` snapshot `9d1aa2c73`)

- **Commit:** `9d1aa2c73c891f2789721dfecdaf334e995c416d` (`Docs: MIDI Shift Register provenance and licence record (#54)`) — tested snapshot of `turing-0.8.8-staging` (the staging branch subsequently advanced to `4a30b7854` via PR #55)
- **Upstream merge parent:** `0cb848239592f3c4fa98a8b4dd718f69eddc229f` (`Merge pull request #3110 from repeat98/codex/johnson-dice`)
- **Branch diff vs. `0cb848239`:** strictly 35 files, all under `sdk/drafts/midi-shift-register/` (`0` files modified outside the draft folder)

| Command | Exit | Duration | Summary |
| --- | ---: | ---: | --- |
| `npm run check` | `1` | `1495.84s` | All contract, base, changelog, docs, generate, `lint`, `typecheck`, `build:bundle`, and deferred draft doctor (`6/6`) steps passed. `test`: 2 failed files / 2 failed tests (`6509` passed, `26` skipped; rerun alone on 1 worker still failed 2 files / 2 tests). `sdk:check`: `1207` executed, `147` skips in `216` jobs; 2 failed (`test_dt2_build_package.py`, `test_own_builder_core.py`). |
| `npm run check -- --base 0cb848239` | `1` | `833.16s` | PR-scoped run (`PR check scope: module`): `modules:check` passed (`5.82s`), `board` passed (`1.38s`), `lint`/`typecheck`/`build:bundle` passed, deferred draft doctor passed (`3/3`). `test` (`506` affected files): 1 failed (`module-doctor.test.mjs`; `5487` passed, `26` skipped; `lane.test.mjs` not triggered). `sdk:check` (`213` jobs; `test_own_builder_*.py` skipped via `MODWERK_SKIP_OWN_BUILDER=1`): 1 failed (`test_dt2_build_package.py`). |
| `npm run module:doctor -- --all` | `1` | — | `207` `✗` lines: `207× module rules` (stale fork `origin/main` base because no `upstream` remote is configured). `0× board claim` (downgraded to info `·` upstream between 0.8.6 and 0.8.8). |
| `MODWERK_BOARD=off node scripts/module-doctor.mjs --all --base 0cb848239` | `0` | — | Diagnostic control: `0` `✗` lines across all 207 modules. |
| `npm run module:doctor -- --draft midi-shift-register` | `0` | — | All experimental gates green (`category guide`, `lint`, `cross-compatibility`, `ui claims`, `cost at rest`). |
| `npm run module:doctor -- --draft midi-shift-register --release` | `1` | — | Expected for an unlisted draft: 7 `✗` release-only lines (`catalog entry`, `sleeve`, `cpu price`, `module rules`, `packages`, `usb package`, `package fingerprint`); tracked by #37/#38/#40. |
| `npx vitest run scripts/module-doctor.test.mjs -t "tells a module that writes its page descriptor by hand"` (3×) | `0, 0, 0` | `16.37s`, `14.30s`, `14.48s` | Passed `3/3` isolated (`14.30–16.37 s`), plus `4/4` across full + scoped checks (2 original runs + 2 automatic single-worker retries) = `7/7` pass on `9d1aa2c73`. |
| `npx vitest run scripts/lane.test.mjs` (3×) | `1, 1, 1` | — | Failed `3/3` deterministically (`git 2.34.0` lacks `git merge-tree --write-tree`). |
| `for seed in 0 1 42; do PYTHONHASHSEED=$seed python3 -B -m unittest sdk.tests.test_own_builder_core.Store.test_allocation_chains; done` | `1, 1, 1` | — | Failed `3/3` isolated on `9d1aa2c73` with the identical `FROZEN['store']` SHA-256 mismatch (`c0dbecd5… != e54229dc…`) on Python `3.15.2`. |

### Note on `origin/turing-module-0.8.6` (`7246781bf`)

`origin/turing-module-0.8.6` (`7246781bf`) is branched directly from
`origin/upstream-main-0.8.6` (`e68348a10`) and touches only 30 files (29 under
`sdk/drafts/turing-machine/` plus one removed hook entry in
`sdk/machines/octatrack/unused-hooks.json`). It inherits the exact `e68348a10`
pre-existing reds above (as already observed in PR #45 on `c70a21731`).

---

## Classification Table: Every Red and Flake

| Gate / Test | Label | `upstream-0.8.6` (`e68348a10`) | `turing-0.8.8-staging` snapshot (`9d1aa2c73`) | Observed Rate | Root Cause |
| --- | --- | --- | --- | --- | --- |
| `scripts/module-doctor.test.mjs` › *finds every catalog module and every Digitakt and Digitone module integrated with the existing workflows* | **Pre-existing** (fork base mismatch) | FAIL (`2/2` full + auto-rerun) | FAIL (`4/4` full + scoped + auto-reruns) | `100%` (`6/6`) when `origin/main` is stale and no `upstream` remote is configured (Vitest calls `doctor('--all')` without forwarding `--base`, so `--base <upstream-sha>` on `npm run check` still fails this case) | On 0.8.6 `scripts/module-doctor.mjs:107` hardcodes `origin/main`. On 0.8.8 `localBase()` prefers `upstream/main`, but this clone has no configured `upstream` remote, so `doctor('--all')` still diffs against the fork's stale `origin/main` (`15aabc668`, 20 Nov 2026) and flags ~39 unrelated upstream modules' `TESTING.md` records. The demonstrated `RC=0` belongs to the standalone CLI control in the next row, not this Vitest case. |
| Standalone CLI `npm run module:doctor -- --all` (`module rules`, 180× on 0.8.6 / 207× on 0.8.8) | **Pre-existing** (fork base mismatch) | FAIL (`180×`) without `--base`; PASS (`0×`) with `--base e68348a10` + `MODWERK_BOARD=off` | FAIL (`207×`) without `--base`; PASS (`0×`) with `--base 0cb848239` + `MODWERK_BOARD=off` | `100%` fail without `--base`; **`0%` (`RC=0`)** in standalone CLI control (`MODWERK_BOARD=off node scripts/module-doctor.mjs --all --base <upstream-sha>`) | Same stale-`origin/main` root cause when invoked without `--base`; passing `--base <upstream-sha>` and `MODWERK_BOARD=off` directly to the CLI exits `0` with zero `✗` lines on both commits. |
| `npm run module:doctor -- --all` (`board claim`, 11× on 0.8.6) | **Pre-existing** (fixed upstream by 0.8.8) | FAIL (`11×`) | PASS (`0×`, info `·`) | `100%` on 0.8.6 when live board is enabled; `0%` on 0.8.8 | 0.8.6 treated active board claims on unrelated catalog modules (`@repeat98`, `@zac-kyoti`) as `✗` errors; upstream downgraded them to `·` info before 0.8.8. |
| `scripts/module-doctor.test.mjs` › *tells a module that writes its page descriptor by hand about the shared helper* | **Pre-existing flake (timeout)** | FAIL (`5/5`: full + rerun + 3× isolated, `30011–30021 ms`) | PASS (`7/7`: full + auto-retry + scoped + auto-retry + 3× isolated; isolated runs took `14.30–16.37 s`) | `5/5` fail on 0.8.6; `0/7` fail (`7/7` pass) on `9d1aa2c73` (PR #45 saw 1/2 fail under load) | `scripts/module-doctor.test.mjs` caps `doctor('analog-bassdrum')` at `moduleCheckTimeout = 30_000 ms`. On 0.8.6 the uncapped run takes `48.09 s`, so `spawnSync` kills it with empty `stdout`. Upstream speedups between 0.8.6 and 0.8.8 cut isolated runtime to `14.30–16.37 s` (`~15 s`), resolving the timeout in normal runs (though load can still push toward 30 s). |
| `scripts/lane.test.mjs` › *tidies a low disk of only the pushed worktrees nobody used for a day* | **Pre-existing** (local Git version) | FAIL (`5/5`: full + rerun + 3× isolated) | FAIL (`5/5` in full check + 3× isolated; not selected in `--base 0cb848239`) | `10/10` (`100%` on Git 2.34.0) | `scripts/lane.mjs` `inMain()` runs `git merge-tree --write-tree` (added in Git 2.38). On local `git version 2.34.0`, that command exits `128` (`fatal: unknown rev --write-tree`), `inMain()` catches and returns `false`, and the `squashed` worktree is never pruned. |
| `sdk/tests/test_own_builder_core.py` › `Store.test_allocation_chains` | **Pre-existing** (Python 3.15 / frozen digest) | FAIL (`1/1` full check) | FAIL (`4/4`: `1/1` full check + `3/3` isolated on `9d1aa2c73` via `PYTHONHASHSEED=<0,1,42> python3 -B -m unittest sdk.tests.test_own_builder_core.Store.test_allocation_chains`; skipped by `--base 0cb848239`) | `100%` (`5/5` across both branches) on Python 3.15.2 | Deterministic SHA-256 mismatch on `FROZEN['store']` (`c0dbecd5…` vs expected `e54229dc…`) in `npm run check` on both unmodified `e68348a10` (`1/1`) and `9d1aa2c73` (`1/1`), plus `3/3` seeded isolated runs on `9d1aa2c73`. Neither `sdk/firmware_builder/store.py` nor `test_own_builder_core.py` is touched by Turing. |
| `sdk/tests/test_dt2_build_package.py` › `test_the_site_s_packages_are_what_their_sources_build` | **Pre-existing** (upstream 0.8.8 test + missing `cargo`) | N/A (file absent on 0.8.6) | FAIL (`2/2`: full + scoped check) | `100%` when `cargo` is absent | Added upstream before `0cb848239` (Digitakt II `airwindows-chorus` package rebuild). Calls `scripts/selache.mjs`, which throws `spawnSync cargo ENOENT` when Rust/Cargo is not installed instead of skipping. |
| `npm run module:doctor -- --draft midi-shift-register --release` (7 `✗` lines) | **Turing (expected draft-only)** | N/A | FAIL (`7` `✗` release-only lines) | `100%` while unlisted in `sdk/drafts/` | Expected until listing/qualification (#37, #38, #40): catalog entry, sleeve, 0.6.0 CPU price, module rules, committed/USB packages, and package fingerprint. All experimental lines pass (`--draft` exits `0`). |

---

## Concise Failure Excerpts

### 1. `scripts/module-doctor.test.mjs` — catalogue doctor (`e68348a10` & `9d1aa2c73`)

```text
FAIL  scripts/module-doctor.test.mjs > module doctor > finds every catalog module and every Digitakt and Digitone module integrated with the existing workflows
AssertionError: expected '\nminiverb (Octatrack)\n  ✓ catalog e…' not to contain '✗'
+   ✗ module rules        npm run modules:check fails: sdk/analog-rytm-mkii/modules/improved-fltr/TESTING.md has no record of `npm run test:procedure -- improved-fltr` for 0.1.0-experimental. sdk/analog-rytm-mkii/modules/silent-pad-trig/TESTING.md has no record of `npm run t
+                         fix: fix what it names, then run npm run modules:check -- --base origin/main
```

### 2. `scripts/module-doctor.test.mjs` — handwritten page descriptor timeout (`e68348a10` only; passed `7/7` on `9d1aa2c73`)

```text
FAIL  scripts/module-doctor.test.mjs > module doctor > tells a module that writes its page descriptor by hand about the shared helper
AssertionError: expected '' to match /· page controls\s+control\.c writes i…/
- Expected: /· page controls\s+control\.c writes its page descriptor by hand/
+ Received: ""
 ❯ scripts/module-doctor.test.mjs:33:46
 (test duration across 5/5 runs: 30015ms / 30011ms / 30017ms / 30021ms / 30017ms; moduleCheckTimeout = 30_000)
```

### 3. `scripts/lane.test.mjs` — `git merge-tree --write-tree` on Git 2.34.0 (`e68348a10` & `9d1aa2c73`)

```text
FAIL  scripts/lane.test.mjs > lanes > tidies a low disk of only the pushed worktrees nobody used for a day
AssertionError: expected true to be false // Object.is equality
 ❯ scripts/lane.test.mjs:73:65
     73|     expect(existsSync(at('old')) || existsSync(at('squashed'))).toBe(false)
```

Direct check:

```text
$ git --version
git version 2.34.0
$ git merge-tree --write-tree HEAD HEAD
fatal: unknown rev --write-tree   (exit 128)
```

### 4. `sdk/tests/test_own_builder_core.py` — `Store.test_allocation_chains` (`e68348a10` & `9d1aa2c73`)

```text
FAIL: test_allocation_chains (test_own_builder_core.Store.test_allocation_chains)
AssertionError: 'c0dbecd5c104ed5113900b3ab243b8dbed5dde248f9ef06d73e5d61ae2c32f60' != 'e54229dcba159ad33c1ec119ba76868567eff1a796795e309bc02650fd512044'
 : store: the builder's results changed (FROZEN['store'] = 'c0dbecd5c104ed5113900b3ab243b8dbed5dde248f9ef06d73e5d61ae2c32f60')
```

### 5. `sdk/tests/test_dt2_build_package.py` — missing `cargo` (`9d1aa2c73`, added upstream before `0cb848239`)

```text
FAIL: test_the_site_s_packages_are_what_their_sources_build (test_dt2_build_package.BuildPackage.test_the_site_s_packages_are_what_their_sources_build)
subprocess.CalledProcessError: Command ['.../python3.15', '-B', '.../sdk/machines/digitakt-ii/tools/build_package.py', '.../sdk/digitakt-ii/modules/airwindows-chorus', '-o', '.../airwindows-chorus.mwrm'] returned non-zero exit status 1.
# Direct invocation stderr:
Error: Could not build vendor/selache (spawnSync cargo ENOENT)
```

---

## Ready-to-Paste "Pre-existing Failures" Paragraph (for #40 PR Body)

> **Pre-existing local gate failures (none caused by MIDI Shift Register):**
> Local runs on this fork (`npm run check` and `npm run module:doctor -- --all`) hit four pre-existing, non-module failures that reproduce on unmodified upstream (`e68348a10`) or stem from local toolchain gaps rather than this branch:
> (1) `scripts/module-doctor.test.mjs` (*"finds every catalog module…"*) and `npm run module:doctor -- --all` fail `module rules` against unrelated catalog modules (`improved-fltr`, `silent-pad-trig`, etc.) because this fork clone has no configured `upstream` remote, so `localBase()` falls back to the fork's stale `origin/main` (`15aabc668`). Because the Vitest case invokes `doctor('--all')` without forwarding `--base`, it still fails even in scoped `npm run check -- --base 0cb848239` whenever `origin/main` is stale and no `upstream` remote is configured. By contrast, the standalone `module:doctor` CLI control (`MODWERK_BOARD=off node scripts/module-doctor.mjs --all --base <upstream-sha>`) exits `0` with zero `✗` lines on both `e68348a10` and `9d1aa2c73` (and upstream CI compares against `repeat98/modwerk`'s `main`).
> (2) `sdk/tests/test_dt2_build_package.py` fails locally because `vendor/selache` requires `cargo` (`spawnSync cargo ENOENT`), which is not installed on this machine.
> (3) In unscoped `npm run check`, `scripts/lane.test.mjs` fails deterministically on local Git 2.34.0 (which lacks `git merge-tree --write-tree`, added in Git 2.38), and `sdk/tests/test_own_builder_core.py` (`Store.test_allocation_chains`) hits a deterministic `FROZEN['store']` digest mismatch under Python 3.15.2 (`c0dbecd5…` vs `e54229dc…`) that reproduces identically on clean `e68348a10`; neither runs in PR-scoped checks (`--base <upstream-main>`).
> (4) The earlier 0.8.6 timeout flake in `scripts/module-doctor.test.mjs` (*"tells a module that writes its page descriptor by hand…"*, `5/5` timeouts at `30 s` on `e68348a10`) passed `7/7` on the tested `0.8.8-staging` snapshot (`9d1aa2c73`: 2 original runs + 2 automatic single-worker retries across full/scoped checks, plus 3 isolated runs in `14.30–16.37 s`). All MIDI Shift Register experimental gates (`npm run module:doctor -- --draft midi-shift-register`), `modules:check --base 0cb848239`, `modules:compat`, `board`, `lint`, `typecheck`, `build:bundle`, and deferred draft doctor tests pass.

---

## Upstream Bug & Tooling Notes for Michael (Do Not Post Upstream)

Listed here solely for Michael's review — **nothing has been posted to `repeat98/modwerk` or `modwerk.app`**:

1. **`scripts/module-doctor.test.mjs` tight 30 s timeout (`moduleCheckTimeout = 30_000`)**:
   - `doctor('analog-bassdrum')` took `48.09 s` uncapped on `0.8.6` (`5/5` timeouts) and `14.30–16.37 s` across the 3 isolated Vitest runs on the tested `0.8.8-staging` snapshot `9d1aa2c73` (`7/7` passes total, including full/scoped checks and their automatic retries). Also, `doctor()` only adds `hostTestTimeout` (`120 s`) when `args.includes('--draft')`, even though single-module runs of listed modules also execute `test_*.py` host tests (`scripts/module-doctor.mjs`). Raising `moduleCheckTimeout` (or adding `hostTestTimeout` for single-module runs) would eliminate load-induced timeouts.
2. **`sdk/tests/test_dt2_build_package.py` missing `cargo` skip guard (0.8.8)**:
   - Unlike other optional-toolchain SDK tests (which emit `[toolchain]` skips when `dsp_asm`, Linux host compiler, etc. are absent), `test_dt2_build_package.py` invokes `scripts/selache.mjs` -> `cargo build` and fails with `CalledProcessError` (`spawnSync cargo ENOENT`) on any machine without Rust/Cargo.
3. **`scripts/lane.mjs` silently fails `inMain()` on Git < 2.38**:
   - `inMain()` catches `git merge-tree --write-tree` errors and returns `false`, causing `scripts/lane.test.mjs` to fail on Git 2.34.0 without stating the minimum Git version (≥ 2.38).
4. **`sdk/tests/test_own_builder_core.py` (`Store.test_allocation_chains`) digest drift on Python 3.15.2**:
   - Reproduces identically (`c0dbecd5c104ed5113900b3ab243b8dbed5dde248f9ef06d73e5d61ae2c32f60` vs `e54229dcba159ad33c1ec119ba76868567eff1a796795e309bc02650fd512044`) in `npm run check` on both `e68348a10` (`1/1`) and the tested staging snapshot `9d1aa2c73` (`1/1`), plus `3/3` isolated seeded runs on `9d1aa2c73` (`for seed in 0 1 42; do PYTHONHASHSEED=$seed python3 -B -m unittest sdk.tests.test_own_builder_core.Store.test_allocation_chains; done`; `5/5` failures total across both branches), while `devices`, `elemod versions`, `elemod parts`, and `mkmod` all pass. `Store.test_allocation_chains` is the only test in that file calling `rnd.sample(...)`; worth checking on Python 3.15 vs 3.12/3.14 before filing anything upstream.
5. **Local fork tip for #40 pre-flight (not an upstream bug on 0.8.8)**:
   - Upstream already fixed `module-doctor.mjs` (0.8.6's hardcoded `origin/main` -> 0.8.8's `localBase()` preferring `upstream/main`, and 0.8.6's `✗ board claim` -> 0.8.8's `· board claim`). For local `#40` pre-flight runs to go completely green on `module-doctor.test.mjs`, configure a read-only `upstream` remote (or update `origin/main` to match upstream `main`) — keeping `git push` strictly pointed at `origin` (`pmsorhaindo/modwerk`).
6. **Non-fatal budget notice on unscoped `npm run check` (`0.8.8-staging`)**:
   - Running `npm run check` without `--base` prints `Budget: modules:check: the step ran and counted no gitSpawns (<= 30); see docs/CHECKS.md` (currently report-only while `scripts/check-policy.json` sets `"budget": "report"`).
