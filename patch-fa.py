
from pathlib import Path
import re

p = Path(__file__).with_name("index.html")
if not p.exists():
    raise SystemExit("index.html پیدا نشد؛ ابتدا setup.ps1 را اجرا کنید.")
s = p.read_text(encoding="utf-8")

def sub(pattern, replacement, label):
    global s
    result, count = re.subn(pattern, replacement, s, count=1, flags=re.S)
    if count != 1:
        raise SystemExit(f"بخش «{label}» پیدا نشد؛ فایل تغییر نکرد.")
    s = result

sub(r'const MODELS\s*=\s*\[.*?\];', """const MODELS = [
  { file: "fa.tzf", name: "فارسی", langs: ["fa"], mb: 35.8 },
];""", "مدل‌ها")
sub(r'const MODEL_OF\s*=\s*\{.*?\};', 'const MODEL_OF = { fa: 0 };', "نگاشت زبان")
sub(r'const auto\s*=\s*\(\)\s*=>\s*\$\("model"\)\.value\s*===\s*"auto";', 'const auto = () => false;', "تشخیص خودکار")
sub(r'\$\("model"\)\.insertAdjacentHTML\("beforeend",\s*`<option value="auto">.*?</option>`\);\s*', '', "گزینه خودکار")
sub(r'\$\("model"\)\.value\s*=\s*"\d+";', '$("model").value = "0";', "مدل پیش‌فرض")
sub(r'async function boot\(\)\s*\{.*?\n\}', """async function boot() {
  $("model").innerHTML = '<option value="0">فارسی</option>';
  $("model").value = "0";
  fillLangs();
  ["mic", "model", "lang", "clear", "file"].forEach(id => $(id).disabled = true);
  $("prepare").disabled = false;
  status("برای دریافت و آماده‌سازی مدل فارسی، دکمه زیر را بزنید.");
}""", "راه‌اندازی")
sub(r'const get\s*=\s*f\s*=>\s*fetch\(f\).*?;\nfunction engineWorker', """const ASSET_CACHE = "ava-fa-assets-v1";
async function cachedBytes(url) {
  const cache = await caches.open(ASSET_CACHE);
  let r = await cache.match(url);
  if (!r) {
    r = await fetch(url);
    if (!r.ok) throw new Error("دریافت ناموفق: " + url + " (" + r.status + ")");
    await cache.put(url, r.clone());
  }
  return r.arrayBuffer();
}
const get = f => cachedBytes(f);
function engineWorker""", "کش فایل‌های موتور")
sub(r'async function fetchModelFile\(name\)\s*\{.*?\n\}', """async function fetchModelFile(name) {
  const url = name + ".gz";
  const cache = await caches.open(ASSET_CACHE);
  let r = await cache.match(url);
  if (!r) {
    r = await fetch(url);
    if (!r.ok) throw new Error(url + ": " + r.status);
    await cache.put(url, r.clone());
  }
  return r;
}""", "کش مدل")
sub(r'<div class="bar">\s*', '<div class="bar">\\n    <button id="prepare" class="primary">دانلود و آماده‌سازی مدل فارسی</button>\\n', "دکمه آماده‌سازی")
sub(r'// download a model \(with progress\).*?\n\}\n\n// words as HTML', """function getModel(i) {
  const M = MODELS[i];
  if (loaded[M.file]) return Promise.resolve();
  if (loading[M.file]) return loading[M.file].p;
  let resolve, reject;
  const p = new Promise((a,b) => { resolve=a; reject=b; });
  loading[M.file] = { p, done: resolve, fail: reject };
  (async () => {
    try {
      const r = await fetchModelFile(BASE + M.file);
      const buf = await gunzip(await r.arrayBuffer());
      worker.postMessage({ type: "model", file: M.file, buf }, [buf]);
    } catch (err) { loading[M.file].fail(err); throw err; }
  })();
  return p;
}

let preparing = false;
async function prepareApp() {
  if (preparing || ready) return;
  preparing = true;
  const button = $("prepare");
  button.disabled = true;
  try {
    status("در حال دریافت موتور تشخیص و فایل VAD…");
    $("dl").hidden = false;
    $("dl").textContent = "دریافت موتور تشخیص و فایل VAD…";
    const [wasm, vad, mt] = await Promise.all([
      pick("tinyasr"),
      fetchModelFile(BASE + "silero_vad.onnx").then(r => r.arrayBuffer()).then(gunzip),
      threads > 1 ? pick("tinyasr-mt").catch(() => null) : null
    ]);
    worker = engineWorker("worker-src");
    worker.onmessage = onWorker;
    const vb = vad.slice(0);
    worker.postMessage({ type: "init", wasm, vad: vb, para: null, mt, threads, helper: $("helper-src").textContent },
      [wasm, vb].concat(mt ? [mt] : []));
    await new Promise((resolve, reject) => {
      const timer = setTimeout(() => reject(new Error("زمان راه‌اندازی موتور تمام شد.")), 60000);
      window.__faEngineResolve = () => { clearTimeout(timer); resolve(); };
    });
    await getModel(0);
    ready = true;
    ["mic", "model", "lang", "clear", "file"].forEach(id => $(id).disabled = false);
    button.hidden = true;
    $("dl").hidden = true;
    status("مدل فارسی آماده است؛ می‌توانید ضبط یا انتخاب فایل را آغاز کنید.");
  } catch (err) {
    status("آماده‌سازی ناموفق بود: " + esc(err.message) + "؛ دوباره تلاش کنید.");
    button.disabled = false;
  } finally { preparing = false; }
}
$("prepare").addEventListener("click", prepareApp);

// words as HTML""", "آماده‌سازی مرحله‌ای")
sub(r'if \(m\.type === "ready"\) \{\s*ready = true;.*?\n  \} else if \(m\.type === "loaded"\) \{', """if (m.type === "ready") {
    status("موتور آماده شد؛ مدل فارسی در حال بارگذاری است…");
    window.__faEngineResolve?.();
  } else if (m.type === "loaded") {""", "رویداد آماده موتور")
sub(r'loaded\[m\.file\]\s*=\s*true;\s*\$\("dl"\)\.hidden\s*=\s*true;\s*loading\[m\.file\]\.done\(\);', 'loaded[m.file] = true; $("dl").hidden = true; loading[m.file]?.done();', "مدل بارگذاری‌شده")
sub(r'lidBoot\(\)\.catch\(err\s*=>\s*console\.warn\("tinylid:",\s*err\)\);\s*', '', "حذف راه‌اندازی tinylid")
sub(r'const theLang\s*=\s*\(\)\s*=>\s*auto\(\)\s*\?\s*lastLang\(\)\s*:\s*\$\("lang"\)\.value;', 'const theLang = () => "fa";', "زبان ثابت")
sub(r'const startLang\s*=\s*auto\(\)\s*\?\s*lastLang\(\)\s*:\s*null;', 'const startLang = "fa";', "زبان ضبط")
sub(r'const mi\s*=\s*auto\(\)\s*\?\s*MODEL_OF\[startLang\]\s*:\s*\+?\$\("model"\)\.value;', 'const mi = 0;', "مدل ضبط")
sub(r'let L = auto\(\) \? null : theLang\(\), file = MODELS\[mi\]\?\.file;', 'let L = "fa", file = MODELS[0].file;', "زبان فایل")

s = s.replace('<div id="status">در حال بارگذاری…</div>', '<div id="status">برای شروع، مدل فارسی را آماده کنید.</div>')
s = s.replace('<title>tinyasr on device</title>', '<title>آوا | تبدیل گفتار به متن فارسی</title>')
s = s.replace('<html lang="en">', '<html lang="fa" dir="rtl">')
s = s.replace('boot().catch(err => status("Failed to start: " + esc(err.message)));',
              'boot().catch(err => status("خطا در شروع برنامه: " + esc(err.message)));')
p.write_text(s, encoding="utf-8")
print("Patch اعمال شد.")
