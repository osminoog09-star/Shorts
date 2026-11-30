# Windows: git clones symlinks as text files (core.symlinks=false).
# This turns every skill symlink in .claude/skills and .agents/skills into a directory junction
# and marks it skip-worktree so git status stays clean. Safe to re-run after git pull.
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $root
$links = git ls-files -s | Where-Object { $_ -match '^120000' } | ForEach-Object { ($_ -split "`t", 2)[1] }
$ok = 0; $bad = @()
foreach ($rel in $links) {
    $full = Join-Path $root $rel
    $item = Get-Item -LiteralPath $full -Force -ErrorAction SilentlyContinue
    if ($item -and ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) { $ok++; continue }
    $target = (git show "HEAD:$rel").Trim()
    $abs = [IO.Path]::GetFullPath((Join-Path (Split-Path $full -Parent) $target))
    if (-not (Test-Path -LiteralPath $abs -PathType Container)) { $bad += "$rel -> $target"; continue }
    if ($item) { Remove-Item -LiteralPath $full -Force }
    cmd /c mklink /J "$full" "$abs" | Out-Null
    git update-index --skip-worktree -- "$rel"
    $ok++
}
Write-Output "junctions ok: $ok"
if ($bad.Count) { Write-Output "missing targets:"; $bad }
