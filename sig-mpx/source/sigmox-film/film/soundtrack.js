import { random } from "../src/random.js";
import { Sound } from "../src/sound.js";
import { DURATION, FPS, separationSounds } from "./script.js";

const SAMPLE_RATE = 48000;
const SOUND_AFTER_PICTURE = 1 / FPS;
const PART_CLICKS = { partOut: { frequency: 2300, gain: 2.6 }, partIn: { frequency: 1250, gain: 3 }, label: { frequency: 3600, gain: 0.7 } };
const BULLET_TIME = 0.01;
const HEARD_IN_BULLET_TIME = { fire: "dryFire", muzzle: "fire" };
const LEVELS = { handlePull: 1.5, handleRear: 1.5, boltClosed: 1.3, fire: 2 };

class Soundtrack extends Sound {
  get now() {
    return this.cue;
  }

  slowShot() {
    this.tone(95, 0.55, 1.1, 0.3, "sine");
    this.burst({ frequency: 700, seconds: 0.5, gain: 0.9, type: "lowpass", quality: 0.5, sweep: 0.1, wet: 1 });
  }

  part(type) {
    const { frequency, gain } = PART_CLICKS[type];
    this.burst({ frequency: frequency * (0.85 + random() * 0.3), seconds: 0.022, gain, quality: 2.2, wet: 0.5 });
  }

  bed(seconds) {
    const { context, now } = this;
    for (const [frequency, gain] of [[58, 0.016], [87.3, 0.009], [116.4, 0.006], [174.8, 0.003]]) {
      const source = new OscillatorNode(context, { type: "triangle", frequency });
      const level = new GainNode(context, { gain: 0 });
      level.gain.setValueAtTime(0, now);
      level.gain.linearRampToValueAtTime(gain, now + 1.6);
      level.gain.setValueAtTime(gain, now + seconds - 1.2);
      level.gain.linearRampToValueAtTime(0, now + seconds);
      source.connect(level).connect(this.output);
      source.start(now);
      source.stop(now + seconds);
    }
  }

  whoosh(seconds, gain, from, to) {
    const { context, now } = this;
    const source = new AudioBufferSourceNode(context, { buffer: this.noise, loop: true });
    const filter = new BiquadFilterNode(context, { type: "bandpass", frequency: from, Q: 0.8 });
    filter.frequency.exponentialRampToValueAtTime(to, now + seconds);
    const level = new GainNode(context, { gain: 0 });
    level.gain.setValueAtTime(0, now);
    level.gain.linearRampToValueAtTime(gain, now + seconds * 0.55);
    level.gain.linearRampToValueAtTime(0, now + seconds);
    source.connect(filter).connect(level).connect(this.output);
    level.connect(this.roomSend);
    source.start(now);
    source.stop(now + seconds);
  }
}

function wav(buffer) {
  const channels = [buffer.getChannelData(0), buffer.getChannelData(1)];
  const bytes = new DataView(new ArrayBuffer(44 + buffer.length * 4));
  const text = (at, value) => [...value].forEach((letter, index) => bytes.setUint8(at + index, letter.charCodeAt(0)));
  text(0, "RIFF"); bytes.setUint32(4, 36 + buffer.length * 4, true); text(8, "WAVEfmt ");
  bytes.setUint32(16, 16, true); bytes.setUint16(20, 1, true); bytes.setUint16(22, 2, true); bytes.setUint32(24, SAMPLE_RATE, true);
  bytes.setUint32(28, SAMPLE_RATE * 4, true); bytes.setUint16(32, 4, true); bytes.setUint16(34, 16, true); text(36, "data"); bytes.setUint32(40, buffer.length * 4, true);
  for (let index = 0; index < buffer.length; index += 1) {
    channels.forEach((channel, side) => bytes.setInt16(44 + index * 4 + side * 2, Math.max(-1, Math.min(1, channel[index])) * 32767, true));
  }
  return bytes.buffer;
}

export async function renderSoundtrack(events) {
  const context = new OfflineAudioContext({ numberOfChannels: 2, length: DURATION * SAMPLE_RATE, sampleRate: SAMPLE_RATE });
  const sound = new Soundtrack();
  sound.connect(context);
  const at = (time) => (sound.cue = time + SOUND_AFTER_PICTURE);
  for (const { type, time, speed, landing } of events) {
    at(time);
    sound.setTimeScale(speed);
    if (landing) {
      sound.land(...landing);
      continue;
    }
    const heard = speed < BULLET_TIME ? (HEARD_IN_BULLET_TIME[type] ?? type) : type;
    const isSlowShot = heard === "fire" && speed < 0.5;
    for (let layer = isSlowShot ? 1 : LEVELS[heard] ?? 1; layer > 0; layer -= 1) sound.play(heard);
    if (isSlowShot) sound.slowShot();
  }
  sound.pitch = 1;
  for (const { type, time } of separationSounds()) {
    at(time);
    sound.part(type);
  }
  for (const { dataset } of document.querySelectorAll(".label")) {
    at(Number(dataset.shows));
    sound.part("label");
  }
  at(5.3); sound.bed(12.1);
  at(5.4); sound.whoosh(1.5, 0.1, 300, 1400);
  at(10.9); sound.whoosh(1.9, 0.12, 250, 1800);
  at(16.35); sound.whoosh(1.2, 0.14, 1800, 260);
  return wav(await context.startRendering());
}
