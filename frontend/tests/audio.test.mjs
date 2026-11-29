import test from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const { encodePcm16Wav, resampleMono, MAX_AUDIO_BYTES, MAX_RECORDING_SECONDS } = require("../.audio-test-build/wav.js");

test("resamples 48 kHz mono audio to 16 kHz", () => {
  const input = new Float32Array(48000).fill(0.25);
  const output = resampleMono(input, 48000);
  assert.equal(output.length, 16000);
  assert.ok(Math.abs(output[100] - 0.25) < 0.0001);
});

test("encodes a valid 16 kHz mono PCM16 WAV", async () => {
  const blob = encodePcm16Wav(new Float32Array(16000).fill(0.2));
  const bytes = new DataView(await blob.arrayBuffer());
  assert.equal(blob.type, "audio/wav");
  assert.equal(bytes.getUint16(20, true), 1);
  assert.equal(bytes.getUint16(22, true), 1);
  assert.equal(bytes.getUint32(24, true), 16000);
  assert.equal(bytes.getUint16(34, true), 16);
  assert.equal(blob.size, 32044);
});

test("keeps capture limits explicit", () => {
  assert.equal(MAX_RECORDING_SECONDS, 15);
  assert.equal(MAX_AUDIO_BYTES, 2 * 1024 * 1024);
});

