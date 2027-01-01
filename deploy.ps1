$ErrorActionPreference = "Stop"
if (!(Get-Command vercel -ErrorAction SilentlyContinue)) {
  Write-Host "Installing Vercel CLI..." -ForegroundColor Cyan
  npm install -g vercel
  if ($LASTEXITCODE -ne 0) { throw "Vercel CLI installation failed." }
}
vercel --prod
if ($LASTEXITCODE -ne 0) { throw "Vercel deployment failed." }
