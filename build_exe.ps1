$ErrorActionPreference = "Stop"

Write-Host "Instalando dependencias..."
py -m pip install -r requirements.txt

Write-Host "Gerando executavel portatil (onedir)..."
py -m PyInstaller `
  --noconfirm `
  --clean `
  --onedir `
  --windowed `
  --add-data "assets;assets" `
  --name TACACA_SYSTEM `
  app.py

Write-Host "Build concluida. Saida em dist\\TACACA_SYSTEM"
