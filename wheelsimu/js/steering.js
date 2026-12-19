const { clamp } = require('./protocol')
const DEGREES = 180 / Math.PI
const RADIANS = Math.PI / 180
const FILTER_SECONDS = 0.014
const GRAVITY = 9.80665
const ORIENTATION_MIN_PLANE_G = 0.5
const ORIENTATION_MAX_STEP_DEGREES = 45

class Steering {
  constructor(options) {
    this.options = options
    this.last = null
    this.relative = 0
    this.offset = 0
    this.orientationOrigin = null
    this.orientationUnwrapped = null
    this.orientationRaw = null
    this.angle = 0
    this.valid = false
    this.vector = null
    this.sampleHz = 0
    this.rateStart = null
    this.samples = 0
    this.sampleGap = 0
    this.peakGap = 0
  }

  orientation({ beta, gamma }, now) {
    if (!Number.isFinite(beta) || !Number.isFinite(gamma)) return
    this.orientationRaw = { beta, gamma }
    beta *= RADIANS
    gamma *= RADIANS
    if (Math.abs(beta) > Math.PI + 0.05 || Math.abs(gamma) > Math.PI / 2 + 0.05) {
      this.orientationError = 'range'
      this.valid = false
      return
    }
    this.orientationError = null
    // Heading alpha does not affect the gravity direction or wheel rotation.
    const cosBeta = Math.cos(beta)
    this.reference({
      x: cosBeta * Math.sin(gamma),
      y: -Math.sin(beta),
      z: -cosBeta * Math.cos(gamma)
    }, now)
  }

  reference(sample, now) {
    // The native bridge can deliver multiple callbacks in the same JS clock tick.
    if (this.last !== null && now <= this.last) return
    const dt = this.last === null ? 0 : (now - this.last) / 1000
    if (this.rateStart === null) this.rateStart = now
    else {
      this.samples++
      this.peakGap = Math.max(this.peakGap, dt * 1000)
      if (now - this.rateStart >= 500) {
        this.sampleHz = this.samples * 1000 / (now - this.rateStart)
        this.sampleGap = this.peakGap
        this.peakGap = 0
        this.samples = 0
        this.rateStart = now
      }
    }

    const vector = [sample.x, sample.y, sample.z].map(value => -value * GRAVITY)
    this.last = now
    const minPlane = ORIENTATION_MIN_PLANE_G * GRAVITY
    if (vector.some(value => !Number.isFinite(value)) || Math.hypot(vector[0], vector[1]) < minPlane) {
      this.valid = false
      this.vector = null
      return
    }
    const alpha = this.vector && dt > 0 && dt <= 0.5 ? dt / (FILTER_SECONDS + dt) : 1
    this.vector = vector.map((value, i) => this.vector ? this.vector[i] + alpha * (value - this.vector[i]) : value)
    const [x, y] = this.vector
    this.valid = Math.hypot(x, y) >= minPlane
    if (!this.valid) return
    const wrapped = Math.atan2(y, x) * DEGREES
    if (this.orientationOrigin === null) this.orientationOrigin = wrapped
    // Anchor each reading to the calibrated pose. Unwrap only to select the
    // nearest complete turn; never sum incremental sensor errors into drift.
    let relative = (wrapped - this.orientationOrigin + 540) % 360 - 180
    if (this.orientationUnwrapped !== null) {
      relative += 360 * Math.round((this.orientationUnwrapped - relative) / 360)
      if (dt > 0 && dt < 0.1 && Math.abs(relative - this.orientationUnwrapped) > ORIENTATION_MAX_STEP_DEGREES) {
        this.valid = false
        this.vector = null
        return
      }
    }
    this.orientationUnwrapped = relative
    this.relative = relative
    this.angle = relative - this.offset
  }

  sampleGapMs(now) {
    return this.last === null ? null : Math.max(this.sampleGap, this.peakGap, now - this.last)
  }

  fresh(now) {
    return this.last !== null && now - this.last <= 500
  }

  ready(now) {
    return this.valid && this.fresh(now)
  }

  zero() {
    this.offset = this.relative
    this.angle = 0
  }

  output() {
    return clamp(this.angle * (this.options.reverse ? -1 : 1), -this.options.range / 2, this.options.range / 2)
  }
}

module.exports = Steering
