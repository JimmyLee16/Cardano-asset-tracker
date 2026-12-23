<#
.SYNOPSIS
    Validate syntax của tất cả file .ps1 trong repo (dùng cho CI và local).

.DESCRIPTION
    Parse từng file bằng PowerShell AST parser. Exit code 1 nếu có file lỗi.
    File legacy template đang lỗi được liệt kê trong danh sách skip (nếu có).

.EXAMPLE
    pwsh -File scripts/check-ps1-syntax.ps1
    pwsh -File scripts/check-ps1-syntax.ps1 -Root C:\path\to\repo
#>
param(
    [string]$Root = (Split-Path -Parent $PSScriptRoot)
)

# File legacy đã biết là chưa hoàn thiện (truncated trong repo gốc) — skip có chủ đích.
# Chi tiết ghi trong header của chính file đó. Bỏ khỏi list này khi file được hoàn thiện.
$knownIncomplete = @(
    'scavengerminefullmanual.ps1'
)

$files = Get-ChildItem -Path $Root -Recurse -Filter *.ps1 -File |
    Where-Object { $_.FullName -notmatch '[\\/]\.git[\\/]' } |
    Where-Object { $knownIncomplete -notcontains $_.Name }

$failCount = 0
$passCount = 0

foreach ($file in $files) {
    $tokens = $null
    $errors = $null
    [System.Management.Automation.Language.Parser]::ParseFile(
        $file.FullName, [ref]$tokens, [ref]$errors
    ) | Out-Null

    $rel = $file.FullName.Substring($Root.Length).TrimStart('\', '/')
    if ($errors.Count -eq 0) {
        $passCount++
        Write-Host "  PASS  $rel" -ForegroundColor DarkGreen
    } else {
        $failCount++
        Write-Host "  FAIL  $rel" -ForegroundColor Red
        foreach ($err in ($errors | Select-Object -First 3)) {
            Write-Host "        line $($err.Extent.StartLineNumber): $($err.Message)" -ForegroundColor Yellow
        }
    }
}

Write-Host ""
Write-Host "$passCount passed, $failCount failed" -ForegroundColor $(if ($failCount) { "Red" } else { "Green" })
exit $(if ($failCount) { 1 } else { 0 })
