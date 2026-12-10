import { appendFileSync } from 'node:fs'
import { Socket, BlockList } from 'node:net'

const origin = process.env.VR005_SINK
if (!/^http:\/\/127\.0\.0\.1:[0-9]+$/.test(origin ?? '')) throw Error('Expected a local capture origin')
const port = Number(new URL(origin).port)
const allowed = new BlockList()
allowed.addAddress('127.0.0.1')
const nativeConnect = Socket.prototype.connect
Socket.prototype.connect = function (...args) {
  const input = Array.isArray(args[0]) ? args[0][0] : args[0]
  const options = typeof input === 'object' && input !== null ? input : { port: input, host: args[1] }
  if (!options.path && (Number(options.port) !== port || !allowed.check(options.host ?? ''))) {
    throw Error('VR005_OUTBOUND_SOCKET_BLOCKED')
  }
  return nativeConnect.apply(this, args)
}
const fetchOriginal = globalThis.fetch
globalThis.fetch = (input, init) => {
  const url = new URL(input instanceof Request ? input.url : String(input))
  if (url.origin !== origin) throw Error('VR005_OUTBOUND_FETCH_BLOCKED')
  return fetchOriginal(input, { ...init, redirect: 'error' })
}
for (const probe of [
  () => globalThis.fetch('https://example.invalid/'),
  () => new Socket().connect({ host: '192.0.2.1', port: 443 }),
]) {
  try {
    probe()
    throw Error('Negative control did not block')
  } catch (error) {
    if (!String(error.message).startsWith('VR005_OUTBOUND_')) throw error
    appendFileSync(process.env.VR005_GUARD_RESULT, error.message + '\n')
  }
}
