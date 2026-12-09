# Instala os programas do projeto Radar de Editais no disco com mais espaco livre.
# Como rodar: abra o PowerShell e cole a linha abaixo
#   powershell -ExecutionPolicy Bypass -File "D:\Documentos\radar-editais\instalar.ps1"

$ErrorActionPreference = "Continue"

Write-Host ""
Write-Host "Discos encontrados:" -ForegroundColor Cyan
$discos = Get-PSDrive -PSProvider FileSystem | Where-Object { $_.Free -gt 0 }
$discos | ForEach-Object { Write-Host ("  {0}:  {1:N0} GB livres" -f $_.Name, ($_.Free / 1GB)) }

$disco = $discos | Sort-Object Free -Descending | Select-Object -First 1
$base = Join-Path $disco.Root "Programas"
Write-Host ""
Write-Host ("Vou instalar em {0} (o disco com mais espaco livre)." -f $base) -ForegroundColor Yellow
$resposta = Read-Host "Aperte Enter para continuar ou digite N para cancelar"
if ($resposta -match '^[Nn]') { Write-Host "Cancelado."; exit }

New-Item -ItemType Directory -Force -Path $base | Out-Null

$pacotes = [ordered]@{
  "Git.Git"            = "Git"
  "Python.Python.3.13" = "Python313"
  "OpenJS.NodeJS.LTS"  = "nodejs"
  "GitHub.cli"         = "GitHubCLI"
}

foreach ($id in $pacotes.Keys) {
  $destino = Join-Path $base $pacotes[$id]
  Write-Host ""
  Write-Host "Instalando $id em $destino ..." -ForegroundColor Cyan
  winget install --id $id --exact --source winget --location $destino --accept-package-agreements --accept-source-agreements
}

# Atualiza o PATH desta janela para enxergar os programas recem-instalados
$env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")

Write-Host ""
Write-Host "Onde cada programa ficou (se algum instalador ignorou o disco escolhido, ele aparece no C:):" -ForegroundColor Cyan
foreach ($cmd in "git", "py", "python", "node", "gh") {
  $c = Get-Command $cmd -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($c) {
    Write-Host ("  {0,-7} {1}" -f $cmd, $c.Source)
  } else {
    Write-Host ("  {0,-7} nao encontrado (feche e abra o PowerShell e confira de novo)" -f $cmd) -ForegroundColor Red
  }
}

Write-Host ""
Write-Host "Agora o login no GitHub: o navegador vai abrir. Copie o codigo que aparecer aqui e cole na pagina." -ForegroundColor Yellow
gh auth login --hostname github.com --git-protocol https --web

Write-Host ""
Write-Host "Pronto. Abra a pasta D:\Documentos\radar-editais no Claude Code e escreva: prepare o projeto" -ForegroundColor Green
