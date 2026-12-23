<#
.SYNOPSIS
    Cardano Asset Tracker (PowerShell) — check số dư ADA + native tokens nhiều ví.

.DESCRIPTION
    Bản Windows-native của tracker.py, đọc CÙNG file config.json.
    Chỉ cần stake address (public) — KHÔNG BAO GIỜ nhập mnemonic/private key.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File tracker.ps1
    powershell -ExecutionPolicy Bypass -File tracker.ps1 -Config .\config.json -NoNotify

.NOTES
    Tương thích Windows PowerShell 5.1 trở lên (cả PowerShell 7+).
#>
param(
    [string]$Config = ".\config.json",
    [switch]$NoNotify
)

# TLS 1.2 cho Windows PowerShell 5.1
try {
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
} catch { }

$OutputEncoding = [System.Text.Encoding]::UTF8
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }

$ErrorActionPreference = "Stop"
$script:KoiosBase = "https://api.koios.rest/api/v1"

# ─── Helpers ─────────────────────────────────────────────────────────

function ConvertFrom-HexName {
    param([string]$Hex)
    if ([string]::IsNullOrEmpty($Hex)) { return "" }
    try {
        $bytes = for ($i = 0; $i -lt $Hex.Length; $i += 2) {
            [System.Convert]::ToByte($Hex.Substring($i, 2), 16)
        }
        $text = [System.Text.Encoding]::UTF8.GetString([byte[]]$bytes)
        if ($text -match '^[\x20-\x7E]+$') { return $text }
        if ($text.Trim().Length -gt 0 -and $text -notmatch '[\x00-\x1F]') { return $text }
        return ""
    } catch { return "" }
}

function ConvertTo-Ada {
    param([double]$Lovelace)
    return [math]::Round($Lovelace / 1000000, 6)
}

function Invoke-KoiosPost {
    param(
        [string]$Endpoint,
        [hashtable]$Payload,
        [string]$Token = ""
    )
    $headers = @{ "Accept" = "application/json" }
    if ($Token) { $headers["authorization"] = "Bearer $Token" }
    $uri = "$script:KoiosBase/$Endpoint"
    $body = ($Payload | ConvertTo-Json -Depth 5 -Compress)

    $attempt = 0
    while ($attempt -lt 3) {
        $attempt++
        try {
            return Invoke-RestMethod -Uri $uri -Method Post -Headers $headers `
                -Body $body -ContentType "application/json" -TimeoutSec 30
        } catch {
            Write-Warning "Koios $Endpoint lỗi (lần $attempt): $($_.Exception.Message)"
            if ($attempt -lt 3) { Start-Sleep -Seconds ([math]::Pow(2, $attempt)) }
        }
    }
    throw "Không gọi được Koios $Endpoint sau 3 lần thử"
}

function Get-AdaPrices {
    param([bool]$Enabled)
    if (-not $Enabled) { return $null }
    try {
        $resp = Invoke-RestMethod -Uri "https://api.coingecko.com/api/v3/simple/price?ids=cardano&vs_currencies=usd,vnd" `
            -Method Get -TimeoutSec 20
        return $resp.cardano
    } catch {
        Write-Warning "Không lấy được giá ADA: $($_.Exception.Message)"
        return $null
    }
}

function Send-Telegram {
    param([string]$BotToken, [string]$ChatId, [string]$MessageHtml)
    if (-not $BotToken -or -not $ChatId) { return $false }
    $uri = "https://api.telegram.org/bot$BotToken/sendMessage"
    $payload = @{
        chat_id = $ChatId
        text = $MessageHtml
        parse_mode = "HTML"
        disable_web_page_preview = $true
    } | ConvertTo-Json -Compress
    try {
        Invoke-RestMethod -Uri $uri -Method Post -Body $payload `
            -ContentType "application/json; charset=utf-8" -TimeoutSec 20 | Out-Null
        return $true
    } catch {
        Write-Warning "Gửi Telegram thất bại: $($_.Exception.Message)"
        return $false
    }
}

# ─── Main ────────────────────────────────────────────────────────────

function Main {
    if (-not (Test-Path $Config)) {
        Write-Host "❌ Không thấy $Config" -ForegroundColor Red
        Write-Host "   Copy config.example.json thành config.json rồi điền stake address của bạn."
        exit 2
    }

    $cfg = Get-Content -Raw -Encoding UTF8 $Config | ConvertFrom-Json
    if (-not $cfg.wallets -or $cfg.wallets.Count -eq 0) {
        Write-Host "❌ config.json cần ít nhất 1 ví trong mục 'wallets'" -ForegroundColor Red
        exit 2
    }
    if ($cfg.koios_base_url) { $script:KoiosBase = $cfg.koios_base_url }

    $baseDir = Split-Path -Parent (Resolve-Path $Config)
    $stateFile = Join-Path $baseDir ($(if ($cfg.state_file) { $cfg.state_file } else { "state.json" }))
    $historyDir = Join-Path $baseDir ($(if ($cfg.history_dir) { $cfg.history_dir } else { "history" }))

    # Load state cũ
    $state = @{}
    if (Test-Path $stateFile) {
        try {
            $raw = Get-Content -Raw -Encoding UTF8 $stateFile | ConvertFrom-Json
            foreach ($prop in $raw.wallets.PSObject.Properties) {
                $state[$prop.Name] = $prop.Value.last_ada
            }
        } catch { Write-Warning "state file hỏng — bắt đầu lại" }
    }

    $priceEnabled = $true
    if ($null -ne $cfg.price_enabled) { $priceEnabled = [bool]$cfg.price_enabled }
    $prices = Get-AdaPrices -Enabled $priceEnabled

    $messages = @()
    $newState = @{}

    foreach ($wallet in $cfg.wallets) {
        $label = $wallet.label
        Write-Host "`n=== [$label] $($wallet.address.Substring(0, [math]::Min(20, $wallet.address.Length)))... ===" -ForegroundColor Cyan

        try {
            if ($wallet.type -eq "stake") {
                $info = Invoke-KoiosPost -Endpoint "account_info" `
                    -Payload @{ _stake_addresses = @($wallet.address) } -Token $cfg.koios_token
                $assets = Invoke-KoiosPost -Endpoint "account_assets" `
                    -Payload @{ _stake_addresses = @($wallet.address) } -Token $cfg.koios_token
                $lovelace = if ($info -and $info.Count -gt 0) { [double]$info[0].total_balance } else { 0 }
                $rewards = if ($info -and $info.Count -gt 0) { [double]$info[0].rewards_available } else { 0 }
            } else {
                $info = Invoke-KoiosPost -Endpoint "address_info" `
                    -Payload @{ _addresses = @($wallet.address) } -Token $cfg.koios_token
                $assets = Invoke-KoiosPost -Endpoint "address_assets" `
                    -Payload @{ _addresses = @($wallet.address) } -Token $cfg.koios_token
                $lovelace = if ($info -and $info.Count -gt 0) { [double]$info[0].balance } else { 0 }
                $rewards = 0
            }

            $ada = ConvertTo-Ada -Lovelace $lovelace
            $adaRewards = ConvertTo-Ada -Lovelace $rewards
            $checkedAt = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")

            Write-Host ("Số dư: {0} ₳" -f $ada.ToString("N2")) -ForegroundColor Green
            if ($prices) {
                $usd = [math]::Round($ada * [double]$prices.usd, 2)
                $vnd = [math]::Round($ada * [double]$prices.vnd, 0)
                Write-Host ("       ≈ {0} USD · {1} VND" -f $usd.ToString("N2"), $vnd.ToString("N0")) -ForegroundColor DarkGray
            }
            if ($adaRewards -gt 0) {
                Write-Host ("Reward khả dụng: {0} ₳" -f $adaRewards.ToString("N2")) -ForegroundColor DarkGreen
            }

            # Tokens
            $tokenCount = 0
            if ($assets -and $assets.Count -gt 0) {
                $tokenCount = $assets.Count
                Write-Host "Tokens:" -ForegroundColor Yellow
                foreach ($t in ($assets | Select-Object -First 50)) {
                    $name = ConvertFrom-HexName -Hex $t.asset_name
                    if (-not $name) { $name = $t.fingerprint }
                    if (-not $name) { $name = $t.asset_policy.Substring(0, 16) + "…" }
                    $qty = [double]$t.quantity
                    $dec = 0
                    if ($t.decimals) { $dec = [int]$t.decimals }
                    if ($dec -gt 0) { $qty = $qty / [math]::Pow(10, $dec) }
                    Write-Host ("  · {0} — {1}" -f $name, $qty.ToString("N6").TrimEnd('0').TrimEnd('.'))
                }
                if ($assets.Count -gt 50) { Write-Host "  … và $($assets.Count - 50) token khác" }
            }

            # So sánh với lần trước
            $diffText = ""
            if ($state.ContainsKey($label)) {
                $prev = [double]$state[$label]
                $diff = [math]::Round($ada - $prev, 6)
                if ([math]::Abs($diff) -gt 0.000001) {
                    $sign = if ($diff -gt 0) { "▲ TĂNG" } else { "▼ GIẢM" }
                    $color = if ($diff -gt 0) { "Green" } else { "Red" }
                    Write-Host ("{0} {1} ₳ so với lần trước" -f $sign, [math]::Abs($diff).ToString("N6").TrimEnd('0').TrimEnd('.')) -ForegroundColor $color
                    $diffText = $diff
                } else {
                    Write-Host "Không đổi so với lần trước" -ForegroundColor DarkGray
                }
            } else {
                Write-Host "Lần check đầu tiên của ví này" -ForegroundColor DarkGray
                $diffText = "first"
            }

            if ($diffText) {
                $msg = "<b>[$label]</b> "
                if ($diffText -eq "first") {
                    $msg += "Check lần đầu: <b>$($ada.ToString('N2')) ₳</b>"
                } elseif ([double]$diffText -gt 0) {
                    $msg += "TĂNG <b>$([math]::Abs([double]$diffText).ToString('N6').TrimEnd('0').TrimEnd('.')) ₳</b> — hiện có <b>$($ada.ToString('N2')) ₳</b>"
                } else {
                    $msg += "GIẢM <b>$([math]::Abs([double]$diffText).ToString('N6').TrimEnd('0').TrimEnd('.')) ₳</b> — còn <b>$($ada.ToString('N2')) ₳</b>"
                }
                if ($prices) {
                    $usd = [math]::Round($ada * [double]$prices.usd, 2)
                    $msg += "`n≈ $($usd.ToString('N2')) USD"
                }
                if ($tokenCount -gt 0) { $msg += "`nSố loại token: $tokenCount" }
                $msg += "`n<i>$checkedAt UTC</i>"
                $messages += $msg
            }

            # Lưu state + history
            $newState[$label] = $ada
            if (-not (Test-Path $historyDir)) { New-Item -ItemType Directory -Path $historyDir | Out-Null }
            $safeLabel = ($label -replace '[^a-zA-Z0-9\-_]', '_')
            $csvPath = Join-Path $historyDir "$safeLabel.csv"
            if (-not (Test-Path $csvPath)) {
                "timestamp_utc,ada_balance,rewards_available,token_count" | Out-File -Encoding utf8 $csvPath
            }
            "$checkedAt,$ada,$adaRewards,$tokenCount" | Out-File -Append -Encoding utf8 $csvPath

        } catch {
            Write-Host "❌ Lỗi check ví [$label]: $($_.Exception.Message)" -ForegroundColor Red
        }
    }

    # Ghi state mới
    $walletsObj = @{}
    foreach ($k in $newState.Keys) {
        $walletsObj[$k] = @{ last_ada = $newState[$k]; checked_at = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ") }
    }
    @{ wallets = $walletsObj } | ConvertTo-Json -Depth 5 | Out-File -Encoding utf8 $stateFile

    # Thông báo
    if (-not $NoNotify -and $messages.Count -gt 0) {
        $tg = $cfg.notify.telegram
        if ($tg -and $tg.enabled -and $tg.bot_token -and $tg.chat_id) {
            $body = $messages -join "`n`n"
            # Telegram không hiểu `n literal trong string — đổi sang newline thật
            $body = $body -replace '`n', "`n"
            if (Send-Telegram -BotToken $tg.bot_token -ChatId $tg.chat_id -MessageHtml $body) {
                Write-Host "`n✓ Đã gửi thông báo Telegram" -ForegroundColor Green
            }
        }
    }

    Write-Host "`n✓ Xong — state lưu ở $stateFile" -ForegroundColor Cyan
}

Main
