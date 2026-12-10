// Pre-render every line in web/data/dialogue.json with Kokoro TTS.
//   node tools/make_voices.mjs            render what is missing or whose text/voice changed
//   node tools/make_voices.mjs --force    render everything again
//   --shard=i/n       render only every n-th line (run n processes side by side)
//   --max-seconds=s   stop cleanly after s seconds; run again to continue
// Emotion: tools/voice_direction.json holds {lineId: [[emotion, phrase], ...]}. Kokoro has no
// emotion tags, so each phrase is shaped with its own pace, pitch, loudness, pause and voice blend.
// Output: web/assets/audio/voice/<lineId>.m4a (AAC 64 kbit/s via macOS afconvert).
import { KokoroTTS } from "kokoro-js";
import { Tensor } from "@huggingface/transformers";
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const TOOLS = path.dirname(fileURLToPath(import.meta.url));
const WEB = path.join(TOOLS, "..", "web");
const OUT = path.join(WEB, "assets", "audio", "voice");
const CACHE = path.join(TOOLS, "voice_cache.json"); // lineId -> hash of what was rendered
const MIN_BYTES = 3000;

// All adult voices. bf_* are British, af_* American.
const VOICES = {
  knight:    { voice: "bf_emma",     speed: 0.97 },
  roxy:      { voice: "af_bella",    speed: 1.10 },
  witch:     { voice: "bf_isabella", speed: 0.90 },
  pirate:    { voice: "af_kore",     speed: 0.92 },
  princess:  { voice: "af_heart",    speed: 0.94 },
  valkyrie:  { voice: "af_nova",     speed: 1.00 },
  announcer: { voice: "af_sarah",    speed: 0.92 },
  darkness:  { voice: "bf_lily",     speed: 0.97 }, // the wanderer (web/src/people/wanderer.js)
};
const SHOW_SPEAKER = {
  soundcheck: "roxy", changing: "knight", paperstar: "witch", watch: "pirate",
  cabaret: "princess", parade: "announcer", fireworks: "announcer",
};

// speed and pitch are multipliers, gain is relative loudness, pause scales the gap after a phrase,
// mix = [voice whose style colours the delivery, how much of it].
const EMOTIONS = {
  teasing:   { speed: 0.97, pitch: 1.030, gain: 1.00, pause: 1.10, mix: ["af_bella", 0.22] },
  flirty:    { speed: 0.91, pitch: 0.990, gain: 0.90, pause: 1.15, mix: ["af_nicole", 0.20] },
  excited:   { speed: 1.11, pitch: 1.055, gain: 1.15, pause: 0.70, mix: ["af_bella", 0.30] },
  tender:    { speed: 0.88, pitch: 0.985, gain: 0.82, pause: 1.25, mix: ["af_heart", 0.35] },
  hushed:    { speed: 0.87, pitch: 0.970, gain: 0.68, pause: 1.35, mix: ["af_nicole", 0.42] },
  proud:     { speed: 0.94, pitch: 0.972, gain: 1.10, pause: 1.05, mix: ["bf_emma", 0.22] },
  amused:    { speed: 1.04, pitch: 1.035, gain: 1.00, pause: 0.90, mix: ["af_aoede", 0.25] },
  surprised: { speed: 1.06, pitch: 1.070, gain: 1.08, pause: 0.90, mix: ["af_sky", 0.28] },
  wistful:   { speed: 0.86, pitch: 0.965, gain: 0.80, pause: 1.40, mix: ["af_nicole", 0.22] },
  warm:      { speed: 0.95, pitch: 1.000, gain: 0.95, pause: 1.00, mix: ["af_heart", 0.22] },
  deadpan:   { speed: 0.93, pitch: 0.955, gain: 0.90, pause: 1.30, mix: ["af_kore", 0.22] },
  hype:      { speed: 1.07, pitch: 1.045, gain: 1.18, pause: 0.80, mix: ["af_bella", 0.26] },
};
const RATE = 24000;
const DIRECTION = path.join(TOOLS, "voice_direction.json");
const VOICE_DIR = path.join(TOOLS, "node_modules", "kokoro-js", "voices");

function speakerOf(id) {
  if (id.startsWith("pa_")) return "announcer";
  const show = /^show_([a-z]+)_/.exec(id);
  const who = show ? SHOW_SPEAKER[show[1]] : id.split("_")[0];
  if (!VOICES[who]) throw new Error(`no voice for line ${id}`);
  return who;
}

const lines = JSON.parse(fs.readFileSync(path.join(WEB, "data", "dialogue.json"), "utf8")).lines;
// everything spoken on a date (hand-in-hand walks and the private scenes) lives in its own file
const datesFile = path.join(WEB, "data", "dates.json");
if (fs.existsSync(datesFile)) Object.assign(lines, JSON.parse(fs.readFileSync(datesFile, "utf8")).lines);
// the wanderer's few lines (and their direction) live with her: web/data/wanderer.json
const wandererFile = path.join(WEB, "data", "wanderer.json");
const wanderer = fs.existsSync(wandererFile) ? JSON.parse(fs.readFileSync(wandererFile, "utf8")) : {};
Object.assign(lines, wanderer.lines);
const force = process.argv.includes("--force");
const opt = (name) => process.argv.find((a) => a.startsWith(`--${name}=`))?.split("=")[1];
const [shard, shards] = (opt("shard") ?? "0/1").split("/").map(Number);
const skip = opt("skip"); // leave out the ids containing this text (another renderer owns them)
const only = opt("only"); // render just the ids containing this text, e.g. --only=_date_
const deadline = Date.now() + Number(opt("max-seconds") ?? Infinity) * 1000;
const direction = fs.existsSync(DIRECTION) ? JSON.parse(fs.readFileSync(DIRECTION, "utf8")) : {};
Object.assign(direction, wanderer.direction);
const words = (t) => t.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, "");
// Direction for a line, or a punctuation-based guess when it is missing or the text changed since.
function phrasesOf(id) {
  const d = direction[id];
  if (d && words(d.map((p) => p[1]).join(" ")) === words(lines[id]) && d.every((p) => EMOTIONS[p[0]])) return d;
  return (lines[id].match(/[^.!?]+[.!?]*["')]*\s*/g) ?? [lines[id]]).map((t) => [
    /!/.test(t) ? "excited" : /\?/.test(t) ? "teasing" : /\.\.\./.test(t) ? "hushed" : "warm", t.trim()]);
}

const styles = new Map();
function styleOf(name) {
  if (!styles.has(name)) {
    const b = fs.readFileSync(path.join(VOICE_DIR, `${name}.bin`));
    styles.set(name, new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength)));
  }
  return styles.get(name);
}

// Cubic resample: reading `factor` times faster raises the pitch by that factor.
function resample(x, factor) {
  const out = new Float32Array(Math.floor(x.length / factor));
  const at = (i) => x[Math.min(Math.max(i, 0), x.length - 1)];
  for (let n = 0; n < out.length; n++) {
    const t = n * factor, i = Math.floor(t), f = t - i;
    const a = at(i - 1), b = at(i), c = at(i + 1), d = at(i + 2);
    out[n] = b + 0.5 * f * (c - a + f * (2 * a - 5 * b + 4 * c - d + f * (3 * (b - c) + d - a)));
  }
  return out;
}

// Trim the model's padding silence and set the loudness of one phrase.
function shape(x, gain) {
  let first = 0, last = x.length - 1;
  while (first < last && Math.abs(x[first]) < 0.004) first++;
  while (last > first && Math.abs(x[last]) < 0.004) last--;
  const y = x.slice(Math.max(first - 480, 0), Math.min(last + 960, x.length));
  let sum = 0, peak = 1e-6;
  for (const v of y) { sum += v * v; peak = Math.max(peak, Math.abs(v)); }
  const k = Math.min((0.085 * gain) / Math.max(Math.sqrt(sum / y.length), 1e-6), 0.97 / peak);
  const fade = Math.min(120, y.length >> 1);
  for (let i = 0; i < y.length; i++) y[i] *= k * Math.min(1, i / fade, (y.length - 1 - i) / fade);
  return y;
}

function writeWav(file, chunks) {
  const n = chunks.reduce((s, c) => s + c.length, 0);
  const b = Buffer.alloc(44 + n * 2);
  b.write("RIFF", 0); b.writeUInt32LE(36 + n * 2, 4); b.write("WAVEfmt ", 8);
  b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(1, 22);
  b.writeUInt32LE(RATE, 24); b.writeUInt32LE(RATE * 2, 28); b.writeUInt16LE(2, 32); b.writeUInt16LE(16, 34);
  b.write("data", 36); b.writeUInt32LE(n * 2, 40);
  let o = 44;
  for (const c of chunks) for (const v of c) { b.writeInt16LE(Math.round(Math.max(-1, Math.min(1, v)) * 32767), o); o += 2; }
  fs.writeFileSync(file, b);
}

async function perform(tts, id) {
  const base = VOICES[speakerOf(id)];
  const phrases = phrasesOf(id);
  const chunks = [];
  for (let i = 0; i < phrases.length; i++) {
    const [emotion, text] = phrases[i];
    const e = EMOTIONS[emotion];
    const [other, w] = e.mix;
    // tts.generate() phonemizes, then calls this hook; here the style is blended.
    tts.generate_from_ids = async (input_ids) => {
      const at = 256 * Math.min(Math.max(input_ids.dims.at(-1) - 2, 0), 509);
      const a = styleOf(base.voice), b = styleOf(other);
      const style = new Float32Array(256);
      for (let k = 0; k < 256; k++) style[k] = a[at + k] * (1 - w) + b[at + k] * w;
      const { waveform } = await tts.model({
        input_ids,
        style: new Tensor("float32", style, [1, 256]),
        speed: new Tensor("float32", [(base.speed * e.speed) / e.pitch], [1]),
      });
      return waveform.data;
    };
    const spoken = /[.!?,;:\u2026\u2014-]["')]*$/.test(text.trim()) ? text.trim() : `${text.trim()},`;
    chunks.push(shape(resample(await tts.generate(spoken, { voice: base.voice }), e.pitch), e.gain));
    if (i < phrases.length - 1) {
      const gap = /(\.\.\.|\u2026)["')]*$/.test(spoken) ? 0.40 : /[.!?]["')]*$/.test(spoken) ? 0.26 : 0.10;
      chunks.push(new Float32Array(Math.round(RATE * gap * e.pause)));
    }
  }
  return chunks;
}

const readCache = () => (fs.existsSync(CACHE) ? JSON.parse(fs.readFileSync(CACHE, "utf8")) : {});
const cache = readCache();
// merge-then-rename so that parallel shards do not clobber each other
function remember(id, hash) {
  cache[id] = hash;
  const tmpFile = `${CACHE}.${process.pid}`;
  fs.writeFileSync(tmpFile, JSON.stringify({ ...readCache(), [id]: hash }, null, 1));
  fs.renameSync(tmpFile, CACHE);
}
const fileFor = (id) => path.join(OUT, `${id}.m4a`);
const sizeOf = (f) => (fs.existsSync(f) ? fs.statSync(f).size : 0);
const hashOf = (id) => {
  const v = VOICES[speakerOf(id)];
  const how = phrasesOf(id).map(([e, t]) => [EMOTIONS[e], t]);
  return createHash("sha1").update(JSON.stringify([v, how])).digest("hex");
};

fs.mkdirSync(OUT, { recursive: true });
const todo = Object.keys(lines).filter(
  (id, i) => i % shards === shard && (!only || id.includes(only)) && !(skip && id.includes(skip)) && (force || sizeOf(fileFor(id)) < MIN_BYTES || cache[id] !== hashOf(id)),
);
console.log(`${Object.keys(lines).length} lines, ${todo.length} to render`);

if (todo.length) {
  const tts = await KokoroTTS.from_pretrained("onnx-community/Kokoro-82M-v1.0-ONNX", { dtype: "q8", device: "cpu" });
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "nocturne-voice-"));
  let n = 0;
  for (const id of todo) {
    if (Date.now() > deadline) break;
    const wav = path.join(tmp, `${id}.wav`);
    const part = path.join(tmp, `${id}.m4a`);
    writeWav(wav, await perform(tts, id));
    execFileSync("afconvert", ["-f", "m4af", "-d", "aac", "-b", "64000", wav, part]);
    fs.copyFileSync(part, fileFor(id));
    fs.rmSync(wav);
    fs.rmSync(part);
    remember(id, hashOf(id));
    if (++n % 25 === 0 || n === todo.length) console.log(`  ${n}/${todo.length}`);
  }
  fs.rmSync(tmp, { recursive: true, force: true });
}

if (shards === 1 && !only) {
  // Verify: every line has a non-trivial file; drop files for lines that no longer exist.
  for (const f of fs.readdirSync(OUT)) {
    if (f.endsWith(".m4a") && !(f.slice(0, -4) in lines)) fs.rmSync(path.join(OUT, f));
  }
  const bad = Object.keys(lines).filter((id) => sizeOf(fileFor(id)) < MIN_BYTES);
  const total = Object.keys(lines).reduce((s, id) => s + sizeOf(fileFor(id)), 0);
  console.log(`verified ${Object.keys(lines).length - bad.length}/${Object.keys(lines).length}, ${(total / 1e6).toFixed(1)} MB`);
  if (bad.length) {
    console.error("missing or trivial:", bad.join(" "));
    process.exitCode = 1;
  }
} else {
  console.log(`shard ${shard}/${shards} finished its slice`);
}
