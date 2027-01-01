import { random } from "./random.js";

const CLICKS = {
  sear: [[2600, 0.012, 0.22]],
  dryFire: [[1900, 0.03, 0.5], [900, 0.045, 0.35]],
  triggerReset: [[3400, 0.01, 0.16]],
  unlock: [[1500, 0.012, 0.14]],
  boltRear: [[620, 0.05, 0.42], [1500, 0.03, 0.25]],
  boltClosed: [[1150, 0.045, 0.55], [2700, 0.025, 0.35], [420, 0.06, 0.35]],
  boltStopped: [[980, 0.05, 0.5], [2100, 0.03, 0.3]],
  handlePull: [[1700, 0.05, 0.22]],
  handleRear: [[760, 0.05, 0.42]],
  magazineReleasePressed: [[2300, 0.018, 0.32]],
  magazineSeated: [[540, 0.07, 0.6], [1900, 0.03, 0.4]],
  boltReleasePressed: [[2500, 0.016, 0.28]],
  selector: [[3000, 0.014, 0.38], [1700, 0.018, 0.22]],
  coverOpen: [[2100, 0.022, 0.18]],
  coverClose: [[1300, 0.03, 0.4]],
  stock: [[800, 0.05, 0.4], [2000, 0.025, 0.22]],
};
const SLOWEST_PITCH = 0.32;
const CLICK_LEVEL = 5;

export const AUDIO_GESTURES = ["pointerup", "touchend", "click", "keydown"];

export class Sound {
  constructor() {
    this.isMuted = false;
    this.pitch = 1;
  }

  wake() {
    if (this.context) {
      if (this.context.state !== "running") this.context.resume().catch(() => {});
      return;
    }
    if (navigator.audioSession) navigator.audioSession.type = "playback";
    this.connect(new AudioContext());
  }

  get now() {
    return this.context.currentTime;
  }

  connect(context) {
    this.context = context;
    const limiter = new DynamicsCompressorNode(context, { threshold: -14, knee: 8, ratio: 9, attack: 0.001, release: 0.12 });
    this.output = new GainNode(context, { gain: 0.75 });
    this.output.connect(limiter).connect(context.destination);
    const length = context.sampleRate;
    this.noise = new AudioBuffer({ length, sampleRate: context.sampleRate });
    const samples = this.noise.getChannelData(0);
    for (let index = 0; index < length; index += 1) samples[index] = random() * 2 - 1;
    this.room = new ConvolverNode(context, { buffer: this.roomResponse() });
    this.roomSend = new GainNode(context, { gain: 0.32 });
    this.roomSend.connect(this.room).connect(this.output);
  }

  roomResponse() {
    const { sampleRate } = this.context;
    const buffer = new AudioBuffer({ length: sampleRate * 1.3, sampleRate, numberOfChannels: 2 });
    for (const channel of [0, 1]) {
      const data = buffer.getChannelData(channel);
      for (let index = 0; index < data.length; index += 1) data[index] = (random() * 2 - 1) * Math.exp((-index / sampleRate) * 6.5);
    }
    return buffer;
  }

  setTimeScale(scale) {
    this.pitch = Math.max(SLOWEST_PITCH, scale ** 0.35);
  }

  burst({ frequency, seconds, gain, type = "bandpass", quality = 1.2, sweep = 1, wet = 0.4 }) {
    const { context, pitch, now } = this;
    const length = seconds / pitch;
    const source = new AudioBufferSourceNode(context, { buffer: this.noise, playbackRate: pitch });
    const filter = new BiquadFilterNode(context, { type, frequency: frequency * pitch, Q: quality });
    filter.frequency.exponentialRampToValueAtTime(Math.max(frequency * pitch * sweep, 30), now + length);
    const level = new GainNode(context, { gain });
    level.gain.setValueAtTime(gain, now);
    level.gain.exponentialRampToValueAtTime(0.0004, now + length);
    source.connect(filter).connect(level);
    level.connect(this.output);
    level.connect(new GainNode(context, { gain: wet })).connect(this.roomSend);
    source.start(now, random() * 0.4, length * pitch + 0.05);
  }

  tone(frequency, seconds, gain, sweep = 1, type = "sine") {
    const { context, pitch, now } = this;
    const length = seconds / pitch;
    const source = new OscillatorNode(context, { type, frequency: frequency * pitch });
    source.frequency.exponentialRampToValueAtTime(Math.max(frequency * pitch * sweep, 20), now + length);
    const level = new GainNode(context, { gain });
    level.gain.exponentialRampToValueAtTime(0.0004, now + length);
    source.connect(level);
    level.connect(this.output);
    level.connect(this.roomSend);
    source.start(now);
    source.stop(now + length);
  }

  play(type) {
    if (this.isMuted || !this.context) return;
    if (type === "fire") {
      this.burst({ frequency: 5200, seconds: 0.05, gain: 1.5, type: "highpass", quality: 0.4, sweep: 0.3, wet: 0.8 });
      this.burst({ frequency: 1900, seconds: 0.2, gain: 1.9, type: "lowpass", quality: 0.5, sweep: 0.12, wet: 1 });
      this.tone(165, 0.13, 1.2, 0.28, "triangle");
      return;
    }
    for (const [frequency, seconds, gain] of CLICKS[type] ?? []) {
      this.burst({ frequency: frequency * (0.96 + random() * 0.08), seconds, gain: gain * CLICK_LEVEL, quality: 2.5 });
      this.tone(frequency * 1.31, seconds * 0.8, gain * 0.16, 0.94, "square");
    }
  }

  land(type, impact, kind) {
    if (this.isMuted || !this.context) return;
    const level = Math.min(impact / 3, 1);
    if (type === "magazine") {
      this.burst({ frequency: 420, seconds: 0.09, gain: level * 0.9, quality: 1.5 });
      this.burst({ frequency: 1700, seconds: 0.04, gain: level * 0.35, quality: 4 });
      return;
    }
    const base = (kind === "spent" ? 4300 : 2700) * (0.9 + random() * 0.25);
    this.tone(base, 0.13, level * 0.075, 0.99);
    this.tone(base * 1.62, 0.09, level * 0.05, 0.99);
  }
}
