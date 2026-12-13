# Собирает и обновляет папку "2D M1lash Studio" на рабочем столе: движок, скилы, голоса, аналитика, отчёты аудита.
# Запуск: powershell -ExecutionPolicy Bypass -File tools\studio_folder\update_desktop.ps1
# Источник правды остаётся в репозитории C:\Users\osmin\Desktop\youtube. Эта папка - копия для работы и просмотра.
$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$dst = Join-Path ([Environment]::GetFolderPath('Desktop')) '2D M1lash Studio'
function Copy-Dir($from, $to, [string[]]$exclude = @()) {
  if (-not (Test-Path $from)) { Write-Host "нет: $from"; return }
  New-Item -ItemType Directory -Force $to | Out-Null
  $xd = @('/XD') + $exclude
  if ($exclude.Count -eq 0) { $xd = @() }
  robocopy $from $to /E /NFL /NDL /NJH /NJS /NP @xd | Out-Null
}
function Copy-One($from, $toDir) {
  if (Test-Path $from) { New-Item -ItemType Directory -Force $toDir | Out-Null; Copy-Item $from $toDir -Force } else { Write-Host "нет: $from" }
}
New-Item -ItemType Directory -Force $dst | Out-Null

# 1. Движок
Copy-Dir "$repo\2d-video" "$dst\1_Движок\2d-video" @('projects', 'node_modules', '.git')
Copy-Dir "$repo\tools\mult" "$dst\1_Движок\tools_mult"
Copy-Dir "$repo\tools\qc" "$dst\1_Движок\tools_qc"
Copy-Dir "$repo\tools\research" "$dst\1_Движок\tools_research"

# 2. Скилы
foreach ($s in 'm1lash-auditor', 'm1lash-human-touch', 'm1lash-studio', 'prevent-script-from-ai-slop', 'm1lash-story-editor') {
  Copy-Dir "$repo\skills\$s" "$dst\2_Скилы\$s"
}
Copy-Dir "$repo\skills\ext\watch" "$dst\2_Скилы\watch"

# 3. Голоса (образцы Fish, которые прислал Денис; приватно, только на этом ПК)
Copy-Dir "$env:USERPROFILE\Downloads\голоса" "$dst\3_Голоса\образцы"
Copy-One "$repo\tools\studio_folder\voices.md" "$dst\3_Голоса"

# 4. Аналитика
Copy-Dir "$repo\reports\audit" "$dst\4_Аналитика\аудит_движка"
Copy-One "$repo\reports\learnings.md" "$dst\4_Аналитика"
Copy-One "$repo\reports\videos.csv" "$dst\4_Аналитика"
Get-ChildItem "$repo\reports\research" -Filter '2026-12-1*_*.md' | ForEach-Object { Copy-One $_.FullName "$dst\4_Аналитика\исследования" }
Copy-One "$repo\reports\youtube\latest.json" "$dst\4_Аналитика\youtube_api"

Copy-One "$repo\tools\studio_folder\README.md" $dst
Write-Host "Готово: $dst"
