#!/usr/bin/env python3
# Apply Persian-first defaults, UTF-8 text fixes, and a refreshed responsive UI
# Run this script in the same folder as index.html: python apply_improvements.py
from pathlib import Path
import re, shutil, sys

p = Path("index.html")
if not p.exists():
    sys.exit("ERROR: index.html not found. Put this script beside index.html and run it there.")

src = p.read_text(encoding="utf-8-sig")
shutil.copy2(p, Path("index.html.backup"))

css = r"""
:root {
  color-scheme: light;
  --bg:#f4f6fb; --surface:#fff; --surface-2:#f8f9fd; --text:#172033;
  --muted:#69748a; --line:#e4e9f2; --accent:#6558e8; --accent-2:#5145d3;
  --live:#e34d68; --hl:#fff0bd; --shadow:0 18px 55px rgba(30,42,80,.09);
}
@media (prefers-color-scheme: dark) {
  :root { color-scheme:dark; --bg:#101522; --surface:#171f30; --surface-2:#202a3d;
    --text:#edf1fb; --muted:#a5b0c5; --line:#2b3850; --accent:#9a8cff;
    --accent-2:#8172f3; --live:#f06b80; --hl:#514522; --shadow:0 18px 55px rgba(0,0,0,.24); }
}
* { box-sizing:border-box; }
html { min-height:100%; background:var(--bg); }
body { margin:0; min-height:100vh; padding:32px 16px 56px; background:
  radial-gradient(ellipse at 12% 0%,rgba(101,88,232,.10),transparent 34%),var(--bg);
  color:var(--text); font:15px/1.7 Tahoma,"Vazirmatn","Segoe UI",sans-serif; }
main { width:min(920px,100%); margin:0 auto; padding:28px; border:1px solid var(--line);
  border-radius:26px; background:var(--surface); box-shadow:var(--shadow); }
h1 { margin:0; font-size:clamp(25px,4vw,34px); font-weight:850; letter-spacing:-.6px; }
a { color:var(--accent); text-decoration:none; }
a:hover { text-decoration:underline; }
.sub { margin-top:5px; color:var(--muted); font-size:13px; }
.bar { display:flex; flex-wrap:wrap; gap:10px; align-items:center; margin:24px 0 16px; }
button,select,label.file { max-width:100%; min-height:44px; padding:10px 15px; border:1px solid var(--line);
  border-radius:13px; background:var(--surface-2); color:var(--text); font:inherit; transition:.18s ease; }
button,label.file { cursor:pointer; }
button:hover,select:hover,label.file:hover { border-color:var(--accent); transform:translateY(-1px); }
button.primary { min-width:150px; background:linear-gradient(135deg,var(--accent),var(--accent-2));
  border-color:transparent; color:white; font-weight:750; box-shadow:0 8px 20px rgba(101,88,232,.22); }
button.on { background:var(--live); border-color:var(--live); color:#fff; }
button:disabled,select:disabled { opacity:.48; cursor:not-allowed; transform:none; }
label.file input { display:none; }
#status { min-height:26px; margin:12px 2px; color:var(--muted); font-size:13px; }
#lid { margin:0 2px 12px; color:var(--muted); font-size:12px; }
#dl { position:sticky; top:10px; z-index:5; margin:12px 0; padding:13px 15px;
  border:1px solid var(--line); border-radius:14px; background:var(--surface-2); font-size:13px; }
#player { width:100%; margin:12px 0; display:none; max-height:360px; border-radius:14px; }
#out { min-height:260px; max-height:62vh; overflow:auto; padding:22px; border:1px solid var(--line);
  border-radius:18px; background:var(--surface-2); unicode-bidi:plaintext; direction:auto;
  text-align:start; white-space:pre-wrap; overflow-wrap:anywhere; font-size:18px; line-height:2;
}
.tail { color:var(--muted); }
.w.click { cursor:pointer; border-radius:4px; }
.w.now { background:var(--hl); }
.empty { display:block; color:var(--muted); font-size:15px; text-align:center; padding:58px 12px; }
progress { width:min(180px,40vw); height:8px; vertical-align:middle; accent-color:var(--accent); }
select { min-width:130px; }
@media(max-width:600px) {
  body { padding:12px 10px 28px; }
  main { padding:20px 15px; border-radius:20px; }
  .bar { display:grid; grid-template-columns:1fr 1fr; gap:9px; }
  .bar > * { width:100%; min-width:0; text-align:center; }
  button.primary { grid-column:1/-1; }
  #out { min-height:230px; padding:16px; font-size:17px; }
}
"""

src, n = re.subn(r"<style>.*?</style>", "<style>\n"+css+"\n</style>", src, count=1, flags=re.S)
if n != 1:
    sys.exit("ERROR: could not locate the main style block; backup was created.")

# UI copy fixes (the original file contains UTF-8 mojibake in these labels).
replacements = {
    '<h1>tinyasr on device</h1>': '<h1>آوا؛ تبدیل گفتار به متن</h1>',
    'Speech recognition running in this page (WebAssembly): no audio leaves the device.': 'تبدیل گفتار روی همین دستگاه انجام می‌شود؛ فایل صوتی به سرور ارسال نمی‌شود.',
    'â— Record': '● شروع ضبط',
    'â–  Stop': '■ توقف ضبط',
    'Transcribe a fileâ€¦': 'انتخاب فایل صوتی یا ویدیویی',
    '>Clear</button>': '>پاک‌کردن متن</button>',
    '>Save audio</button>': '>ذخیره فایل صوتی</button>',
    'Loadingâ€¦': 'در حال بارگذاری…',
    'Transcript appears here. Record, or drop an audio or video file on the page.': 'متن تشخیص‌داده‌شده اینجا نمایش داده می‌شود. ضبط را شروع کنید یا فایل صوتی/ویدیویی انتخاب کنید.',
    'Auto-detect language': 'تشخیص خودکار زبان',
    'English': 'انگلیسی',
    'Ready${m.threads > 1 ? ` (${m.threads} threads)` : ""}. The speech model downloads when you first use it (about 31 MB).':
      'آماده‌به‌کار${m.threads > 1 ? ` (${m.threads} رشته پردازشی)` : ""}. مدل هنگام اولین استفاده دانلود می‌شود.',
    'Error: ': 'خطا: ',
    'Stopped.': 'ضبط متوقف شد.',
    'Downloading the ${esc(M.name)} modelâ€¦': 'در حال دانلود مدل ${esc(M.name)}…',
    'Loading the ${esc(M.name)} modelâ€¦': 'در حال آماده‌سازی مدل ${esc(M.name)}…',
    'Transcribingâ€¦': 'در حال تبدیل گفتار…',
    'Decoding ${esc(f.name)}â€¦': 'در حال پردازش ${esc(f.name)}…',
    'Listeningâ€¦': 'در حال گوش‌دادن…',
    'Downloading the modelâ€¦': 'در حال دانلود مدل…',
    'fa: "ÙØ§Ø±Ø³ÛŒ"': 'fa: "فارسی"',
}
for old, new in replacements.items():
    src = src.replace(old, new)

# Persian must be the initial choice, regardless of browser locale or old saved preference.
src = src.replace('return l || (ui in MODEL_OF ? ui : "en");', 'return l || "fa";')
src = src.replace('$("model").value = "auto";', '$("model").value = "1";')
# In manual mode use Persian rather than the browser UI language when selecting the initial option.
src = src.replace('const ui = (navigator.language || "en").slice(0, 2);\n  const v = variantOf(M, ui);',
                  'const ui = "fa";\n  const v = variantOf(M, ui);')

# Ensure UTF-8 declaration remains explicit and document defaults to Persian RTL.
src = src.replace('<html lang="fa" dir="rtl">', '<html lang="fa" dir="rtl">')
src = src.replace('<meta charset="utf-8">', '<meta charset="UTF-8">')

p.write_text(src, encoding="utf-8", newline="\n")
print("Done. Updated index.html; original saved as index.html.backup")
