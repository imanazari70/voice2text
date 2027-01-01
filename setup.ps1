# دریافت فقط کد وب TinyASR؛ بدون مدل و فایل مدل
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$ProjectDir = $PSScriptRoot
$TempDir = Join-Path $env:TEMP ("tinyasr-web-" + [guid]::NewGuid().ToString("N"))
$RepoUrl = "https://github.com/dkaraush/tinyasr.git"
try {
  if (!(Get-Command git -ErrorAction SilentlyContinue)) { throw "Git for Windows لازم است." }
  git clone --depth 1 --filter=blob:none --sparse $RepoUrl $TempDir
  if ($LASTEXITCODE -ne 0) { throw "دریافت مخزن ناموفق بود." }
  git -C $TempDir sparse-checkout set web
  if ($LASTEXITCODE -ne 0) { throw "دریافت پوشه web ناموفق بود." }
  $WebDir = Join-Path $TempDir "web"
  if (!(Test-Path (Join-Path $WebDir "index.html"))) { throw "web/index.html پیدا نشد." }
  Get-ChildItem $WebDir -Force | Where-Object { $_.Name -notin @('index.html', 'sw.js', 'manifest.webmanifest', 'icon.svg') } | ForEach-Object { Copy-Item $_.FullName $ProjectDir -Recurse -Force }
  Write-Host "کد وب دریافت شد؛ هیچ مدل، VAD یا WASM دانلود نشده است." -ForegroundColor Green
}
finally { if (Test-Path $TempDir) { Remove-Item $TempDir -Recurse -Force -ErrorAction SilentlyContinue } }
