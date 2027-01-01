const form = document.querySelector("#speech");
const voice = document.querySelector("#voice");
const input = document.querySelector("#text");
const speak = document.querySelector("#speak");
const statusLine = document.querySelector("#status");
const progress = document.querySelector("#progress");
const result = document.querySelector("#result");
const output = document.querySelector("#output");
const download = document.querySelector("#download");
let worker, audioUrl, requestId = 0, active = false;
let engine;
const piperVoices = new Set(["amir", "reza_ibrahim", "gyro"]);
const limit = document.querySelector("#text-limit");
const countFormat = new Intl.NumberFormat("fa");
input.addEventListener("input", () => {
  limit.textContent = `${countFormat.format(input.value.length)} از ${countFormat.format(input.maxLength)} کاراکتر`;
});

function encodeWav(samples, rate) {
  const buffer = new ArrayBuffer(44 + samples.length * 2);
  const view = new DataView(buffer);
  const tag = (offset, value) => [...value].forEach((char, index) => view.setUint8(offset + index, char.charCodeAt(0)));
  tag(0, "RIFF"); tag(8, "WAVE"); tag(12, "fmt "); tag(36, "data");
  view.setUint32(4, buffer.byteLength - 8, true);
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, 1, true);
  view.setUint32(24, rate, true);
  view.setUint32(28, rate * 2, true);
  view.setUint16(32, 2, true);
  view.setUint16(34, 16, true);
  view.setUint32(40, samples.length * 2, true);
  samples.forEach((sample, index) => view.setInt16(44 + index * 2, Math.round(Math.max(-1, Math.min(1, sample)) * 32767), true));
  return new Blob([buffer], { type: "audio/wav" });
}

function finish(message) {
  active = false;
  speak.disabled = voice.disabled = false;
  progress.hidden = true;
  statusLine.textContent = message;
}

function fail(error) {
  console.warn("آوا:", error);
  worker?.terminate();
  worker = null;
  finish("ساخت صدا انجام نشد. اتصال اینترنت و دسترسی به فایل‌های مدل را بررسی و دوباره تلاش کنید.");
}

function receive({ data }) {
  if (!active || (data.id !== undefined && data.id !== requestId)) return;
  if (data.type === "status" && Number.isFinite(data.progress)) {
    progress.hidden = false;
    progress.value = data.progress;
    statusLine.textContent = "مدل در حال بارگیری و آماده‌سازی است…";
  } else if (data.type === "ready") {
    progress.hidden = true;
    statusLine.textContent = "در حال ساخت صدا…";
  } else if (data.type === "done") {
    audioUrl = URL.createObjectURL(encodeWav(data.audio, data.sampleRate));
    output.src = download.href = audioUrl;
    download.download = `ava-${voice.value}.wav`;
    result.hidden = false;
    finish("صدا آماده است.");
  } else if (data.type === "error") {
    fail(data.message);
  }
}

form.addEventListener("submit", event => {
  event.preventDefault();
  if (active) return;
  if (input.value.length > input.maxLength) {
    statusLine.textContent = "حداکثر ۱۰۰ کاراکتر در هر تبدیل.";
    input.focus();
    return;
  }
  const content = input.value.trim();
  if (!/\p{L}/u.test(content)) {
    statusLine.textContent = "متنی برای خواندن وارد کنید.";
    input.focus();
    return;
  }
  output.pause();
  output.removeAttribute("src");
  output.load();
  if (audioUrl) URL.revokeObjectURL(audioUrl);
  audioUrl = null;
  result.hidden = true;
  speak.disabled = voice.disabled = active = true;
  statusLine.textContent = "در حال آماده‌سازی موتور صدا…";
  try {
    const selectedEngine = piperVoices.has(voice.value) ? "piper" : "tiny-ava";
    if (!worker || engine !== selectedEngine) {
      worker?.terminate();
      worker = null;
      engine = selectedEngine;
      worker = new Worker(`./${engine}/worker.js`);
      worker.onmessage = receive;
      worker.onerror = fail;
    }
    worker.postMessage({ type: "speak", id: ++requestId, text: content, voice: voice.value });
  } catch (error) { fail(error); }
});
