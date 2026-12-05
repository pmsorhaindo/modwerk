// Emulator-only persistent bench: same UsbVendorTransport and UploadSession as device.mjs try.
// Keeping the socket open lets the Python panel gate inspect the actual post-Undo state.
import assert from 'node:assert/strict'
import console from 'node:console'
import process from 'node:process'
import { setTimeout } from 'node:timers'
import { readFileSync, statSync } from 'node:fs'
import { isAbsolute } from 'node:path'
import { createInterface } from 'node:readline'
import { Bench, device, enumerate } from '../../../scripts/usb-bench.mjs'
import { sha } from '../../../src/engine/elektron/bytes.ts'
import { UploadSession } from '../../../src/engine/elekloader/upload-session.ts'
import { findVendorInterface, UsbVendorTransport } from '../../../src/engine/elekloader/upload-usb.ts'
import { removal } from '../../../src/dev/octatrack-usb-lifecycle.ts'

const [socket, filename, expectedBase] = process.argv.slice(2)
assert(process.env.MODWERK_UNIT === 'emulator' && isAbsolute(socket) && statSync(socket).isSocket(),
  'Only a private Unix emulator bench socket is permitted')
const bench = new Bench(socket)
const emit = value => console.log(JSON.stringify(value))
try {
  await bench.ready()
  const unit = device(bench), index = findVendorInterface(await enumerate(bench, false))
  const transport = new UsbVendorTransport(unit, index, { pollMs: 5 })
  const identity = await transport.identify()
  assert.equal(identity.base, expectedBase)
  const bytes = new Uint8Array(readFileSync(filename)), id = new DataView(bytes.buffer).getUint32(28)
  const pkg = { base: expectedBase, data: bytes, sha256: sha(bytes) }
  const inventory = async () => (await transport.inventory()).map(row => row.module)
  emit({ ready: true, base: identity.base })
  for await (const verb of createInterface({ input: process.stdin, crlfDelay: Infinity })) {
    if (verb === 'close') break
    assert(['install','replace','replace-used','remove'].includes(verb))
    const before = await inventory(), previousSet = await transport.setIdentity()
    assert.deepEqual(before, verb === 'install' ? [] : [id.toString(16).padStart(8,'0')])
    const session = await UploadSession.connect(transport, identity.base, { timeoutMs: 60000 })
    const offer = verb === 'remove' ? removal(identity.base,id) : pkg
    // Same bounded busy retry as device.mjs. A rejected commit leaves the
    // previous set intact; retry after the current engine/UI call returns.
    const started = Date.now()
    let refused = false
    for (;;) {
      await session.stage(offer)
      try {
        await session.activate()
        break
      } catch (error) {
        const refusal = (await transport.selftest(false).catch(() => undefined))?.refusal
        console.error('Loader activation refusal:', refusal)
        if (refusal !== 5) throw error
        if (Date.now() - started >= 5000) {
          if (verb !== 'replace-used') throw error
          refused = true
          break
        }
        await new Promise(resolve => setTimeout(resolve, 300))
      }
    }
    if (!refused) {
      await session.startTrial()
      await new Promise(resolve => setTimeout(resolve, 1000))
      await session.holdTrial()
      if (verb.startsWith('replace')) await session.rollback()
      else await session.accept()
    }
    await session.leaveUploadMode()
    const after = await inventory()
    assert.deepEqual(after, verb === 'remove' ? [] : [id.toString(16).padStart(8,'0')])
    if (verb.startsWith('replace')) assert.equal(await transport.setIdentity(),previousSet,'Undo did not retain the previous set')
    emit({ verb, before, after, refused, phase: session.status.phase })
  }
} finally {
  bench.socket.end()
}
