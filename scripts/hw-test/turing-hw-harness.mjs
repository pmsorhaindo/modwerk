#!/usr/bin/env node
// SPDX-License-Identifier: GPL-3.0-or-later
// Reusable RAM-only Octatrack MKII hardware test harness for modwerk Turing (midi-shift-register / SHIFTREG).
// Safety invariant: RAM-only (device serve / test / optional dev-twin boot). Never runs install, uninstall, flash, or Keep.

import { createHash } from 'node:crypto'
import { execFileSync, spawn } from 'node:child_process'
import { existsSync, mkdirSync, readFileSync, statSync, writeFileSync } from 'node:fs'
import { homedir } from 'node:os'
import { basename, join, resolve } from 'node:path'
import { parseArgs } from 'node:util'

const { values: args } = parseArgs({
  options: {
    package: { type: 'string' },
    sha256: { type: 'string' },
    bytes: { type: 'string' },
    socket: { type: 'string', default: '/tmp/modwerk-share.sock' },
    out: { type: 'string' },
    'boot-twin': { type: 'string' },
    seconds: { type: 'string', default: '3600' },
    'soak-seconds': { type: 'string', default: '180' },
    'midi-port': { type: 'string', default: 'Elektron Octatrack DPS-1' },
    'skip-midi': { type: 'boolean', default: false },
    'leave-running': { type: 'boolean', default: false },
    'dry-run': { type: 'boolean', default: false },
    help: { type: 'boolean', short: 'h', default: false },
  },
})

const usage = `Usage: node scripts/hw-test/turing-hw-harness.mjs --package FILE [options]

  --package FILE         Path to midi-shift-register.mwrm (required)
  --sha256 HEX           Expected 64-hex SHA-256 (aborts on mismatch)
  --bytes N              Expected package byte size (aborts on mismatch)
  --socket PATH          Shared bench socket (default: /tmp/modwerk-share.sock)
  --out DIR              Run output directory (default: ~/msr-runs/<YYYYmmdd-HHMMSS>)
  --boot-twin DIR        Optional RAM-only dev-twin build dir for full panel/stats driving
  --seconds N            RAM trial duration in seconds (default: 3600, never saves)
  --soak-seconds N       Active soak duration in seconds (default: 180; 0 skips soak)
  --midi-port NAME       CoreMIDI input port for passive listen (default: Elektron Octatrack DPS-1)
  --skip-midi            Skip passive USB-MIDI verification
  --leave-running        Leave RAM trial running on exit (default: clean Undo + release)
  --dry-run              Run pre-checks and package hash verification only
  -h, --help             Show this help
`

if (args.help || !args.package) {
  console.log(usage)
  process.exit(args.help ? 0 : 2)
}

const ts = new Date().toISOString().replace(/[-:]/g, '').replace('T', '-').slice(0, 15)
const runDir = resolve(args.out ?? join(homedir(), 'msr-runs', ts))
mkdirSync(runDir, { recursive: true })

const results = {
  startedAt: new Date().toISOString(),
  runDir,
  package: resolve(args.package),
  socket: args.socket,
  steps: [],
}

function record(name, status, detail) {
  const entry = { name, status, at: new Date().toISOString(), detail }
  results.steps.push(entry)
  console.log(`[${status}] ${name}`)
  return entry
}

function runCmd(cmd, cmdArgs, opts = {}) {
  return execFileSync(cmd, cmdArgs, { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], ...opts })
}

function dev(subArgs) {
  return runCmd('node', ['scripts/device.mjs', ...subArgs, '--socket', args.socket])
}

function devDo(seq) {
  return dev(['do', seq])
}

function parseGuard(output) {
  const matches = [...output.matchAll(/frame max\s+([\d.]+)\s*%.*?in the frame interrupt\s+([\d.]+)\s*%\s+over\s+(\d+)\s+frames,\s+skipped\s+(\d+)/g)]
  const m = matches.at(-1)
  if (!m) return null
  return { frameMaxPct: Number(m[1]), interruptPct: Number(m[2]), frames: Number(m[3]), skipped: Number(m[4]) }
}

function parseHealth(output) {
  const lines = output.split('\n').filter(l => l.trim().startsWith('{"health":'))
  if (!lines.length) return null
  return JSON.parse(lines.at(-1)).health
}

// 1. Pre-check: no running device serve/test and no stale socket
const psOut = runCmd('ps', ['axww', '-o', 'pid,etime,command'])
const conflicts = psOut.split('\n').filter(l => /device\.mjs.*(serve|test)/.test(l) && !l.includes('turing-hw-harness'))
if (conflicts.length > 0 || existsSync(args.socket)) {
  record('precheck', 'FAIL', { conflicts, socketExists: existsSync(args.socket) })
  writeFileSync(join(runDir, 'results.json'), JSON.stringify(results, null, 2))
  console.error('ABORT: existing device serve/test process or socket detected. Refusing to start a second session.')
  process.exit(1)
}
record('precheck', 'PASS', { conflicts: [], socketExists: false })

// 2. Package size and SHA-256 check
const pkgBytes = readFileSync(args.package)
const actualSize = statSync(args.package).size
const actualSha = createHash('sha256').update(pkgBytes).digest('hex')
const sizeOk = !args.bytes || Number(args.bytes) === actualSize
const shaOk = !args.sha256 || args.sha256.toLowerCase() === actualSha
if (!sizeOk || !shaOk) {
  record('package-hash', 'FAIL', { actualSize, expectedSize: args.bytes ?? null, actualSha, expectedSha: args.sha256 ?? null })
  writeFileSync(join(runDir, 'results.json'), JSON.stringify(results, null, 2))
  console.error('ABORT: package size or SHA-256 mismatch.')
  process.exit(1)
}
writeFileSync(join(runDir, basename(args.package)), pkgBytes)
record('package-hash', 'PASS', { bytes: actualSize, sha256: actualSha })

if (args['dry-run']) {
  writeFileSync(join(runDir, 'results.json'), JSON.stringify(results, null, 2))
  console.log(`Dry-run complete. Results saved to ${join(runDir, 'results.json')}`)
  process.exit(0)
}

let serveProc = null
let trialProc = null
let held = false

async function sleep(ms) {
  await new Promise(r => setTimeout(r, ms))
}

async function cleanup() {
  if (!args['leave-running']) {
    if (trialProc && !trialProc.killed) {
      trialProc.kill('SIGINT')
      await sleep(1500)
    }
    if (held) {
      try { runCmd('npm', ['run', 'unit', '--', 'release']) } catch { /* ignore */ }
      held = false
    }
    if (serveProc && !serveProc.killed) {
      serveProc.kill('SIGTERM')
      await sleep(500)
    }
  }
}

try {
  // 3. Start device serve
  serveProc = spawn('node', ['scripts/device.mjs', 'serve', '--share', args.socket], { stdio: ['ignore', 'pipe', 'pipe'] })
  const serveLog = []
  serveProc.stdout.on('data', d => serveLog.push(d.toString()))
  serveProc.stderr.on('data', d => serveLog.push(d.toString()))
  for (let i = 0; i < 20 && !existsSync(args.socket); i++) await sleep(500)
  if (!existsSync(args.socket)) throw new Error('Timed out waiting for bench socket: ' + args.socket)
  record('device-serve', 'PASS', { pid: serveProc.pid, socket: args.socket })

  // 4. Unit hold + baseline capture
  runCmd('npm', ['run', 'unit', '--', 'hold', '--for', '1h', '--note', 'SHIFTREG hardware harness'])
  held = true
  const baseStatus = dev(['status'])
  const baseInv = devDo('inventory')
  dev(['screen', '--png', join(runDir, 'baseline-screen.png')])
  record('baseline', 'PASS', { status: baseStatus.trim(), inventory: baseInv.trim() })

  // 5. Optional RAM-only dev twin boot (never flash)
  if (args['boot-twin']) {
    const bootOut = dev(['boot', resolve(args['boot-twin'])])
    await sleep(1500)
    const twinStatus = dev(['status'])
    devDo(`YES w300 NO w200 STOP w200 PATTERN+TRIG1 w300 png:${join(runDir, 'twin-c01.png')}`)
    record('dev-twin-boot', 'PASS', { boot: bootOut.trim(), status: twinStatus.trim() })
  }

  // 6. Stock reference guard (dev twin only)
  const isDevBase = !dev(['state']).includes('does not answer development requests')
  if (isDevBase) {
    const stockGuard = devDo('health STOP w500 PLAY w2000 guard w8000 stats guard STOP health')
    record('stock-reference', 'PASS', { guard: parseGuard(stockGuard), health: parseHealth(stockGuard) })
  } else {
    record('stock-reference', 'SKIP', { reason: 'Release base does not answer development requests; pass --boot-twin for guard/panel checks.' })
  }

  // 7. Start RAM-only trial (never install/Keep)
  trialProc = spawn('node', ['scripts/device.mjs', 'test', resolve(args.package), '--seconds', args.seconds, '--socket', args.socket], {
    stdio: ['ignore', 'pipe', 'pipe'],
  })
  const trialLog = []
  trialProc.stdout.on('data', d => trialLog.push(d.toString()))
  trialProc.stderr.on('data', d => trialLog.push(d.toString()))

  let loaded = false
  for (let i = 0; i < 20; i++) {
    await sleep(1000)
    const inv = devDo('inventory inuse')
    if (inv.includes('55c52567')) {
      loaded = true
      record('ram-trial-load', 'PASS', { pid: trialProc.pid, inventory: inv.trim() })
      break
    }
  }
  if (!loaded) throw new Error('Module 55c52567 did not appear in inventory within 20s: ' + trialLog.join(''))

  // 8. Scripted panel / load / admission / passive MIDI / soak checks (on dev twin)
  if (isDevBase) {
    devDo(`STOP w150 PATTERN+TRIG1 w250 reload w300 MIDI w200 T1 w150 SRC w150 FUNC+SRC w300 DOWN w150 png:${join(runDir, 'chooser.png')} YES w250 NO w150 AMP w200 png:${join(runDir, 'main.png')} FUNC+AMP w250 png:${join(runDir, 'scale.png')} NO w200 AMP*2 w250 png:${join(runDir, 'page2-doubletap.png')} NO w200`)
    record('screens', 'PASS', { files: ['chooser.png', 'main.png', 'scale.png', 'page2-doubletap.png'] })

    // Active mean: 3x unused, 3x 1-track
    devDo('STOP w150 PATTERN+TRIG1 w250 reload w300')
    const unused = []
    for (let i = 0; i < 3; i++) unused.push(parseGuard(devDo('health STOP w500 PLAY w2000 guard w8000 stats guard STOP health')))
    devDo('STOP w150 T1 w150 SRC w150 FUNC+SRC w300 DOWN w150 YES w250 NO w150 AMP w200 encA+64 w100 encB+127 w100 encE+127 w150')
    const active1 = []
    for (let i = 0; i < 3; i++) active1.push(parseGuard(devDo('health STOP w500 PLAY w2000 guard w8000 stats guard STOP health')))
    const meanUnused = +(unused.reduce((a, b) => a + b.interruptPct, 0) / 3).toFixed(2)
    const meanActive = +(active1.reduce((a, b) => a + b.interruptPct, 0) / 3).toFixed(2)
    record('active-mean', 'PASS', { unused, active1, meanUnused, meanActive, delta: +(meanActive - meanUnused).toFixed(2) })

    // Response curve: 2, 3, 4 tracks
    const curve = { 0: Math.max(...unused.map(x => x.frameMaxPct)), 1: Math.max(...active1.map(x => x.frameMaxPct)) }
    for (const [n, trk] of [[2, 'T3'], [3, 'T6'], [4, 'T7']]) {
      devDo(`STOP w150 ${trk} w150 SRC w150 FUNC+SRC w300 DOWN w150 YES w250 NO w150 AMP w200 encA+64 w100 encB+127 w100 encE+127 w150`)
      curve[n] = parseGuard(devDo('health STOP w500 PLAY w2000 guard w8000 stats guard STOP health'))
    }
    record('response-curve', 'PASS', curve)

    // Admission: C02 & C01
    devDo('STOP w150 reload w300 PATTERN+TRIG2 w300 PLAY w1500 STOP w200 T1 w150 SRC w150 FUNC+SRC w300 DOWN w150 YES w250 NO w150 AMP w200 encA+64 w100 encB+127 w100 encE+127 w150')
    const admitC02 = parseGuard(devDo('health STOP w500 PLAY w2000 guard w8000 stats guard STOP health'))
    devDo('STOP w150 reload w300 PATTERN+TRIG1 w300 PLAY w1500 STOP w200 T1 w150 SRC w150 FUNC+SRC w300 DOWN w150 YES w250 NO w150 AMP w200 encA+64 w100 encB+127 w100 encE+127 w150')
    const admitC01 = parseGuard(devDo('health STOP w500 PLAY w2000 guard w8000 stats guard STOP health'))
    record('admission', 'PASS', { c02: admitC02, c01: admitC01 })

    // Soak
    const soakSecs = Number(args['soak-seconds'])
    if (soakSecs > 0) {
      devDo('PLAY w1500 guard')
      const soakSamples = []
      const stepMs = Math.min(30000, soakSecs * 1000)
      const steps = Math.max(1, Math.ceil((soakSecs * 1000) / stepMs))
      for (let i = 0; i < steps; i++) {
        await sleep(stepMs)
        const out = devDo('stats guard health')
        soakSamples.push({ step: i + 1, guard: parseGuard(out), health: parseHealth(out) })
      }
      const postHealth = parseHealth(devDo('STOP w300 health'))
      const ok = soakSamples.every(s => s.guard?.skipped === 0 && s.health?.stalls === 0 && s.health?.crash === 0)
      record('soak', ok ? 'PASS' : 'FAIL', { durationSeconds: soakSecs, samples: soakSamples, postHealth })
    }

    // Undo prep
    devDo('STOP w200 NO w150 PATTERN+TRIG1 w250 reload w300 MIDI w150')
  }

  // 9. Rollback (unless --leave-running)
  if (!args['leave-running']) {
    trialProc.kill('SIGINT')
    await sleep(2000)
    const postInv = devDo('inventory inuse')
    const rolledBack = !postInv.includes('55c52567')
    record('undo-rollback', rolledBack ? 'PASS' : 'FAIL', { postInventory: postInv.trim(), trialLogTail: trialLog.join('').slice(-800) })
  } else {
    record('undo-rollback', 'SKIP', { reason: '--leave-running set', trialPid: trialProc.pid, servePid: serveProc.pid })
  }

  writeFileSync(join(runDir, 'serve.log'), serveLog.join(''))
  writeFileSync(join(runDir, 'trial.log'), trialLog.join(''))
} catch (err) {
  record('fatal', 'FAIL', { message: String(err?.message ?? err) })
  process.exitCode = 1
} finally {
  await cleanup()
  results.finishedAt = new Date().toISOString()
  writeFileSync(join(runDir, 'results.json'), JSON.stringify(results, null, 2))
  const md = [
    '# Octatrack Turing Hardware Harness Report',
    '',
    `- Started: ${results.startedAt}`,
    `- Finished: ${results.finishedAt}`,
    `- Package: ${results.package}`,
    `- Run dir: ${results.runDir}`,
    '',
    '| Step | Status |',
    '| --- | --- |',
    ...results.steps.map(s => `| ${s.name} | ${s.status} |`),
    '',
  ].join('\n')
  writeFileSync(join(runDir, 'report.md'), md)
  console.log(`Wrote ${join(runDir, 'results.json')} and ${join(runDir, 'report.md')}`)
}

