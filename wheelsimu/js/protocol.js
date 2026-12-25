const clamp = (value, min, max) => Math.max(min, Math.min(max, value))
const percent = value => Number.isFinite(value) ? Math.round(clamp(value, 0, 100)) : 0
const NEUTRAL = Object.freeze({ angle: 0, throttle: 0, brake: 0, clutch: 0, handbrake: 0, up: false, down: false })

function encode(state, sequence, options) {
  const angle = Number.isFinite(state.angle) ? state.angle : 0
  const pedal = value => options.pedalMode === 1 ? Number(value > 0) : percent(value)
  const fields = [
    'A=' + clamp(angle, -900, 900).toFixed(3),
    'T=' + pedal(state.throttle), 'B=' + pedal(state.brake),
    'C=' + pedal(state.clutch), 'H=' + pedal(state.handbrake),
    'Gu=' + Number(Boolean(state.up)), 'Gd=' + Number(Boolean(state.down)),
    'S=0', 'SR=0', 'TB=' + options.pedalMode, 'TS=' + options.step, 'CC=' + sequence
  ]
  if (options.compact) fields.push('PV=2', 'AF=' + effectiveAckHz(options))
  return fields.join(',') + '@'
}

function effectiveAckHz(options) {
  return options.compact && options.sendMode === 'stream' ? options.ackHz : 0
}

function bytesToText(value) {
  if (typeof value === 'string') return value
  const bytes = value instanceof ArrayBuffer ? new Uint8Array(value) : value
  if (!(bytes instanceof Uint8Array) || bytes.length > 65536) return ''
  let text = ''
  for (let i = 0; i < bytes.length; i++) text += String.fromCharCode(bytes[i])
  return text
}

class Framer {
  constructor() {
    this.pending = ''
    this.discard = false
  }

  feed(data) {
    const results = []
    for (const char of bytesToText(data)) {
      if (char === '\0') continue
      if (char === '@') {
        if (!this.discard) {
          const match = /^OK:FF=(-?\d+),CC=(\d+)$/.exec(this.pending)
          if (match) {
            const force = Number(match[1])
            const seq = Number(match[2])
            if (seq <= 2147483647 && force >= -2147483648 && force <= 2147483647) results.push({ force, seq })
          }
        }
        this.pending = ''
        this.discard = false
      } else if (!this.discard) {
        this.pending += char
        if (this.pending.length > 512) {
          this.pending = ''
          this.discard = true
        }
      }
    }
    return results
  }
}

module.exports = { clamp, NEUTRAL, encode, effectiveAckHz, Framer }
