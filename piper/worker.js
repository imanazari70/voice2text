importScripts("../tiny-ava/ort.wasm.min.js", "./piper_phonemize.js");

ort.env.wasm.wasmPaths = new URL("../tiny-ava/", self.location.href).href;
ort.env.wasm.numThreads = 1;

const voices = new Set(["amir", "reza_ibrahim", "gyro"]);
const models = "https://huggingface.co/rhasspy/piper-voices/resolve/8d2c956a41f53fda9e69322732b123196795ab29/fa/fa_IR/";
const phonemizerData = "https://cdn.jsdelivr.net/npm/@diffusionstudio/piper-wasm@1.0.0/build/piper_phonemize.data";
let loadedVoice, session, config, phonemizerFiles;

async function fetchAsset(url, start, span) {
  const cache = await caches.open("ava-piper-assets-v1").catch(() => null);
  const cached = await cache?.match(url);
  if (cached) return cached.arrayBuffer();
  const response = await fetch(url, { signal: AbortSignal.timeout(300000) });
  if (!response.ok) throw new Error(`HTTP ${response.status}: ${url}`);
  const total = Number(response.headers.get("content-length"));
  let bytes;
  if (total && response.body) {
    const reader = response.body.getReader();
    const chunks = [];
    let received = 0;
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      chunks.push(value);
      received += value.byteLength;
      postMessage({ type: "status", progress: start + span * Math.min(1, received / total) });
    }
    bytes = await new Blob(chunks).arrayBuffer();
  } else {
    postMessage({ type: "status", progress: start });
    bytes = await response.arrayBuffer();
  }
  if (cache) await cache.put(url, new Response(bytes)).catch(() => {});
  return bytes;
}

async function phonemize(text) {
  if (!phonemizerFiles) {
    phonemizerFiles = [
      await fetchAsset(phonemizerData, 0, 0.24),
      await fetchAsset(new URL("./piper_phonemize.wasm", self.location.href).href, 0.24, 0.02),
    ];
  }
  const sentences = [];
  const module = await createPiperPhonemize({
    noInitialRun: true,
    wasmBinary: phonemizerFiles[1],
    getPreloadedPackage: () => phonemizerFiles[0],
    print: line => {
      const result = JSON.parse(line);
      if (result.phoneme_ids?.length) sentences.push(result.phoneme_ids);
    },
    printErr: message => console.warn(message),
  });
  module.callMain(["-l", config.espeak.voice, "--input", JSON.stringify([{ text }]), "--espeak_data", "/espeak-ng-data"]);
  if (!sentences.length) throw new Error("No pronounceable text.");
  return sentences;
}

self.onmessage = async ({ data }) => {
  if (data.type !== "speak") return;
  const { id, voice, text } = data;
  try {
    if (!voices.has(voice) || typeof text !== "string" || !text.trim() || text.length > 100) {
      throw new Error("Invalid voice or text.");
    }
    const path = `${models}${voice}/medium/fa_IR-${voice}-medium.onnx`;
    if (loadedVoice !== voice) {
      await session?.release();
      loadedVoice = session = null;
      config = JSON.parse(new TextDecoder().decode(await fetchAsset(path + ".json", 0, 0.01)));
    }
    const sentences = await phonemize(text);
    if (!session) {
      session = await ort.InferenceSession.create(await fetchAsset(path, 0.26, 0.72));
      loadedVoice = voice;
    }
    postMessage({ type: "ready", id });

    const chunks = [];
    for (const ids of sentences) {
      const { noise_scale, length_scale, noise_w } = config.inference;
      const feeds = {
        input: new ort.Tensor("int64", BigInt64Array.from(ids, BigInt), [1, ids.length]),
        input_lengths: new ort.Tensor("int64", BigInt64Array.of(BigInt(ids.length)), [1]),
        scales: new ort.Tensor("float32", Float32Array.of(noise_scale, length_scale, noise_w), [3]),
      };
      if (session.inputNames.includes("sid")) feeds.sid = new ort.Tensor("int64", BigInt64Array.of(0n), [1]);
      const { output } = await session.run(feeds);
      chunks.push(output.data);
    }
    const sampleRate = config.audio.sample_rate;
    const gap = Math.round(sampleRate / 10);
    const audio = new Float32Array(chunks.reduce((total, chunk) => total + chunk.length, 0) + gap * (chunks.length - 1));
    let offset = 0;
    for (const chunk of chunks) {
      audio.set(chunk, offset);
      offset += chunk.length + gap;
    }
    postMessage({ type: "done", id, audio, sampleRate }, [audio.buffer]);
  } catch (error) {
    postMessage({ type: "error", id, message: String(error) });
  }
};
