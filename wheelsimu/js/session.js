const { encode, effectiveAckHz, Framer, NEUTRAL } = require('./protocol')

const ACK_TIMEOUT = 1500
const CONNECT_TIMEOUT = 3000
const SLOT_TIMEOUT = 500
class Ledger {
  constructor(options, start) {
    this.pending = new Map()
    this.limit = options.sendMode === 'stop' ? 1 : options.sendMode === 'window' ? options.window : Infinity
    this.limitedAck = effectiveAckHz(options) > 0
    this.latest = 0
    this.sent = 0
    this.ack = 0
    this.expired = 0
    this.skipped = 0
    this.rtt = null
    this.lastReport = { start, sent: 0, ack: 0 }
    this.txHz = 0
    this.ackHz = 0
  }

  expire(now) {
    for (const [seq, time] of this.pending) {
      if (now - time < SLOT_TIMEOUT) break
      this.pending.delete(seq)
      if (this.limitedAck) this.skipped++
      else this.expired++
    }
  }

  reserve(seq, now) {
    if (this.pending.size >= this.limit) return false
    this.pending.set(seq, now)
    this.sent++
    return true
  }

  accept(seq, now) {
    this.expire(now)
    const time = this.pending.get(seq)
    if (time === undefined) return false
    this.pending.delete(seq)
    this.ack++
    if (seq <= this.latest) return false
    this.latest = seq
    this.rtt = Math.max(0, now - time)
    if (this.limitedAck) {
      for (const previous of this.pending.keys()) {
        if (previous >= seq) break
        this.pending.delete(previous)
        this.skipped++
      }
    }
    return true
  }

  snapshot(now) {
    const last = this.lastReport
    if (now - last.start >= 500) {
      const seconds = (now - last.start) / 1000
      this.txHz = (this.sent - last.sent) / seconds
      this.ackHz = (this.ack - last.ack) / seconds
      this.lastReport = { start: now, sent: this.sent, ack: this.ack }
    }
    return {
      rtt: this.rtt, sent: this.sent, ack: this.ack, expired: this.expired, skipped: this.skipped,
      txHz: this.txHz, ackHz: this.ackHz, inFlight: this.pending.size
    }
  }
}

class Session {
  constructor(api, endpoint, options, handlers, now = Date.now) {
    this.api = api
    this.endpoint = endpoint
    this.options = options
    this.handlers = handlers
    this.now = now
    this.sequence = 0
    this.running = false
    this.ready = false
    this.framer = new Framer()
  }

  open() {
    this.running = true
    this.lastAck = this.now()
    this.ledger = new Ledger(this.options, this.lastAck)
    this.watchdog = setInterval(() => {
      if (!this.running) return
      this.checkTimeout(this.now())
    }, 50)
    try {
      this.socket = this.api.openRTC(data => this.receive(data), () => this.fail('socketError'))
      this.write = packet => this.socket.write(packet)
      this.startSending()
    } catch (_) { this.fail('socketError') }
  }

  startSending() {
    if (!this.running || this.ready) return
    this.ready = true
    this.lastAck = this.now()
    this.writer = setInterval(() => this.tick(), this.options.period)
    this.tick()
  }

  checkTimeout(now) {
    const connected = this.ledger.latest > 0
    if (now - this.lastAck < (connected ? ACK_TIMEOUT : CONNECT_TIMEOUT)) return false
    this.fail(connected ? 'ackTimeout' : 'connectTimeout')
    return true
  }

  tick() {
    if (!this.running || !this.ready) return
    const now = this.now()
    if (this.checkTimeout(now)) return
    if (this.ledger.latest && !this.handlers.sensorReady()) return this.fail('sensorLost')
    try {
      this.ledger.expire(now)
      if (this.ledger.reserve(this.sequence + 1, now)) {
        this.sequence++
        this.write(encode(this.ledger.latest ? this.handlers.state() : NEUTRAL, this.sequence, this.options))
      }
    } catch (_) {
      this.fail('socketError')
    }
  }

  receive(event) {
    if (!this.running || !this.ready) return
    const frames = this.framer.feed(event)
    for (const frame of frames) {
      const now = this.now()
      if (this.checkTimeout(now)) return
      const first = this.ledger.latest === 0
      if (!this.ledger.accept(frame.seq, now)) continue
      if (!this.handlers.sensorReady()) return this.fail('sensorLost')
      this.lastAck = now
      if (first) this.handlers.connected()
      if (this.running && !first) this.handlers.feedback(frame.force)
    }
  }

  fail(reason) {
    if (!this.running) return
    this.close()
    this.handlers.closed(reason)
  }

  close() {
    if (!this.running) return
    this.running = false
    clearInterval(this.writer)
    clearInterval(this.watchdog)
    if (!this.socket) return
    try { this.write(encode(NEUTRAL, ++this.sequence, this.options)) } catch (_) {}
    this.socket.close()
  }
}

module.exports = { Session, Ledger }
