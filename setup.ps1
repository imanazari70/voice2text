# TinyASR Persian + English — lightweight setup
# Run from this directory in PowerShell:
#   Set-ExecutionPolicy -Scope Process Bypass
#   .\setup.ps1

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

$ProjectDir = $PSScriptRoot
$TempDir = Join-Path $env:TEMP ("tinyasr-web-" + [guid]::NewGuid().ToString("N"))
$RepoUrl = "https://github.com/dkaraush/tinyasr.git"
$HfBase = "https://huggingface.co/TelegramMessenger/TinyASR/resolve/main/models"
$ModelsDir = Join-Path $ProjectDir "models"

function Get-File {
    param([string]$Url, [string]$Path)
    if (Test-Path $Path) {
        Write-Host "Already exists: $(Split-Path $Path -Leaf)" -ForegroundColor DarkGray
        return
    }
    Write-Host "Downloading $(Split-Path $Path -Leaf) ..." -ForegroundColor Cyan
    Invoke-WebRequest -Uri $Url -OutFile $Path
    if (!(Test-Path $Path) -or (Get-Item $Path).Length -lt 1024) {
        throw "Download failed or file is unexpectedly small: $Url"
    }
}

try {
    if (!(Get-Command git -ErrorAction SilentlyContinue)) {
        throw "Git for Windows is required. Install Git, reopen PowerShell, and retry."
    }

    New-Item -ItemType Directory -Force -Path $ModelsDir | Out-Null

    # CRITICAL: sparse checkout fetches only /web from GitHub, not the repository's
    # large models/checkpoints/training assets.
    Write-Host "Fetching only the TinyASR web client (sparse checkout)..." -ForegroundColor Cyan
    git clone --depth 1 --filter=blob:none --sparse $RepoUrl $TempDir
    if ($LASTEXITCODE -ne 0) { throw "Could not clone TinyASR web source." }
    git -C $TempDir sparse-checkout set web
    if ($LASTEXITCODE -ne 0) { throw "Could not select the upstream web folder." }

    $WebDir = Join-Path $TempDir "web"
    if (!(Test-Path (Join-Path $WebDir "index.html"))) {
        throw "The upstream web/index.html was not found; upstream structure may have changed."
    }
    Get-ChildItem $ProjectDir -File | Where-Object {
        $_.Name -notin @("setup.ps1", "deploy.ps1", "README.md", "manifest.webmanifest", "icon.svg", "sw-custom.js", ".gitignore")
    } | Remove-Item -Force
    Copy-Item (Join-Path $WebDir "*") $ProjectDir -Recurse -Force

    # These are the only language model packs used by the app:
    # en-ru-uk contains English plus other bundled languages; UI mapping enables English only.
    # fa.tzf is the Persian model. No other model packs/checkpoints are downloaded.
    $Assets = @(
        "en-ru-uk.tzf.gz",
        "fa.tzf.gz",
        "silero_vad.onnx.gz",
        "tinylid.bin.gz"
    )
    foreach ($asset in $Assets) {
        Get-File "$HfBase/$asset" (Join-Path $ModelsDir $asset)
    }

    $IndexPath = Join-Path $ProjectDir "index.html"
    $html = Get-Content -LiteralPath $IndexPath -Raw

    # Keep the model filenames expected by the official browser demo.
    $basePattern = 'const BASE\s*=\s*"../models/";'
    if ($html -notmatch $basePattern) {
        throw 'Could not find upstream model BASE setting. Review upstream changes before continuing.'
    }
    $html = [regex]::Replace($html, $basePattern, 'const BASE = "./models/";', 1)

    $modelsPattern = '(?s)const MODELS\s*=\s*\[.*?\];'
    $modelsBlock = @'
const MODELS = [
  { file: "en-ru-uk.tzf", name: "English", langs: ["en"], mb: 33.4 },
  { file: "fa.tzf", name: "فارسی", langs: ["fa"], mb: 35.8 },
];
'@
    $patched = [regex]::Replace($html, $modelsPattern, $modelsBlock, 1)
    if ($patched -eq $html) { throw "Could not patch upstream MODELS list." }
    $html = $patched

    $mapPattern = '(?s)const MODEL_OF\s*=\s*\{.*?\};'
    $patched = [regex]::Replace($html, $mapPattern, 'const MODEL_OF = { en: 0, fa: 1 };', 1)
    if ($patched -eq $html) { throw "Could not patch upstream language mapping." }
    $html = $patched

    $html = $html.Replace('<title>tinyasr on device</title>', '<title>آوا | تبدیل گفتار به متن</title>')
    $html = $html.Replace('<html lang="en">', '<html lang="fa" dir="rtl">')

    # Inject a visual redesign without replacing the upstream audio/WASM logic.
    $ui = @'
<style>
:root{color-scheme:dark;--bg:#080d19;--panel:#111a2b;--panel2:#172338;--line:rgba(160,185,220,.16);--muted:#91a2bd;--ink:#f4f7ff;--cyan:#65e2d0;--blue:#7b9cff}
*{box-sizing:border-box}
html{min-height:100%;background:var(--bg)}
body{margin:0!important;min-height:100vh!important;padding:42px 20px 60px!important;background:radial-gradient(ellipse at 15% 0%,rgba(63,112,202,.22),transparent 38%),radial-gradient(ellipse at 90% 12%,rgba(44,190,169,.13),transparent 30%),var(--bg)!important;color:var(--ink)!important;font-family:Tahoma,"Segoe UI",sans-serif!important;line-height:1.8!important}
body>*{max-width:900px;margin-left:auto!important;margin-right:auto!important}
h1{font-size:clamp(27px,4vw,42px)!important;line-height:1.35!important;letter-spacing:-1px;color:#fff!important;margin:0 0 8px!important}
h1:before{content:"";display:inline-block;width:11px;height:11px;margin-left:12px;border-radius:50%;background:var(--cyan);box-shadow:0 0 22px var(--cyan)}
p{color:var(--muted)!important}
button,input,select,textarea{font:inherit!important}
button{border:1px solid var(--line)!important;border-radius:13px!important;padding:11px 18px!important;background:var(--panel2)!important;color:var(--ink)!important;cursor:pointer;transition:.18s ease}
button:hover{transform:translateY(-1px);border-color:rgba(101,226,208,.55)!important}
button:focus-visible,input:focus-visible,textarea:focus-visible{outline:2px solid var(--cyan)!important;outline-offset:3px}
textarea{width:100%!important;min-height:210px!important;padding:18px!important;border-radius:18px!important;border:1px solid var(--line)!important;background:#0b1322!important;color:var(--ink)!important;line-height:2!important}
input,select{max-width:100%;border-radius:12px!important;border:1px solid var(--line)!important;background:#0b1322!important;color:var(--ink)!important;padding:10px!important}
main,section,.container,.card{border-radius:22px}
a{color:var(--cyan)}
hr{border:0;border-top:1px solid var(--line);margin:25px 0}
@media(max-width:600px){body{padding:25px 14px 40px!important}button{padding:10px 13px!important}}
</style>
'@
    if ($html -notmatch 'آوا \| تبدیل گفتار به متن') {
        $html = $html.Replace('</head>', "$ui`n</head>")
    }
    $html = $html.Replace('</body>', '<script>if("serviceWorker" in navigator){addEventListener("load",()=>navigator.serviceWorker.register("./sw.js").catch(console.warn));}</script>' + "`n</body>")
    Set-Content -LiteralPath $IndexPath -Value $html -Encoding utf8

    # PWA files, Vercel headers and offline cache worker.
    # Copy-Item (Join-Path $PSScriptRoot "manifest.webmanifest") $ProjectDir -Force
    # Copy-Item (Join-Path $PSScriptRoot "icon.svg") $ProjectDir -Force
    Copy-Item (Join-Path $PSScriptRoot "sw-custom.js") (Join-Path $ProjectDir "sw.js") -Force

    $license = Join-Path $TempDir "LICENSE"
    if (Test-Path $license) { Copy-Item $license (Join-Path $ProjectDir "TINYASR-LICENSE.txt") -Force }

    Write-Host ""
    Write-Host "Ready. Only English + Persian model packs were selected." -ForegroundColor Green
    Write-Host "Models folder: $ModelsDir"
    $sum = (Get-ChildItem $ModelsDir -File | Measure-Object Length -Sum).Sum
    Write-Host ("Downloaded model assets: {0:N1} MB" -f ($sum / 1MB))
    Write-Host "Run: py -m http.server 8000"
}
finally {
    if (Test-Path $TempDir) { Remove-Item $TempDir -Recurse -Force -ErrorAction SilentlyContinue }
}
