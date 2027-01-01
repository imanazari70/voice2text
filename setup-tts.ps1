$ErrorActionPreference = 'Stop'
$root = Join-Path $PSScriptRoot 'tiny-ava'
$upstream = 'https://raw.githubusercontent.com/mallahyari/tiny-ava/188fd27c7df8a3672f06ccc172885916256b87e6'
$models = 'https://huggingface.co/spaces/mehdi-hf/tiny-ava-demo/resolve/32c6b37876370eb3bab73c77fbfb81e54b2c4b48/assets'
$ort = 'https://cdn.jsdelivr.net/npm/onnxruntime-web@1.20.1/dist'

function Get-Asset($url, $relative) {
  $target = Join-Path $root $relative
  if (Test-Path -LiteralPath $target) { return }
  New-Item -ItemType Directory -Force (Split-Path $target) | Out-Null
  curl.exe --fail --location --silent --show-error --retry 2 --max-time 120 $url -o "$target.part"
  if ($LASTEXITCODE -ne 0) { throw "Download failed: $url" }
  Move-Item -LiteralPath "$target.part" -Destination $target
}

Get-Asset "$upstream/LICENSE" 'LICENSE'
Get-Asset "$upstream/demo/worker.js" 'worker.js'
$worker = Join-Path $root 'worker.js'
$source = [IO.File]::ReadAllText($worker)
$localRuntime = $source.Replace('"https://cdn.jsdelivr.net/npm/onnxruntime-web@1.20.1/dist/"', 'new URL("./", self.location.href).href')
if ($localRuntime -ne $source) { [IO.File]::WriteAllText($worker, $localRuntime) }
Get-Asset "$ort/ort.wasm.min.js" 'ort.wasm.min.js'
Get-Asset "$ort/ort-wasm-simd-threaded.mjs" 'ort-wasm-simd-threaded.mjs'
Get-Asset "$ort/ort-wasm-simd-threaded.wasm" 'ort-wasm-simd-threaded.wasm'
Get-Asset 'https://raw.githubusercontent.com/microsoft/onnxruntime/v1.20.1/LICENSE' 'ONNX-LICENSE'
foreach ($asset in @('g2p/g2p_encoder.onnx', 'g2p/g2p_decoder.onnx', 'lexicon_en.tsv', 'tiny-ava-v2.onnx')) {
  Get-Asset "$models/$asset" "assets/$asset"
}
