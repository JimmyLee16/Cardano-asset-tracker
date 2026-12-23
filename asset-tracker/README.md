# 🧾 Cardano Asset Tracker (v2)

> Theo dõi số dư **ADA + toàn bộ native tokens** của nhiều ví cùng lúc —
> không cần ví app, không cần explorer, không cần server tốn phí.
>
> Track **ADA + all native tokens** across multiple wallets — no wallet app,
> no explorer account, no cost.

[English below](#english) · [Tiếng Việt](#tiếng-việt)

---

## Tiếng Việt

### ✨ Tính năng

| Tính năng | Mô tả |
|---|---|
| 👛 Nhiều ví | Check nhiều stake key / payment address trong 1 lần chạy |
| 🪙 Native tokens | Liệt kê toàn bộ token kèm số lượng đã quy đổi decimals |
| 💵 Giá fiat | Quy đổi USD/VND theo giá CoinGecko realtime |
| 🔔 Thông báo | Telegram bot + Discord webhook khi số dư biến động |
| 📊 Báo cáo HTML | Biểu đồ biến động số dư (SVG inline, không cần thư viện đồ thị) |
| 🧾 Lịch sử CSV | Mỗi ví 1 file `history/<tên-ví>.csv` — import Excel/Google Sheets |
| 🐳 Docker | Chạy nền 24/7 bằng docker compose |
| 🔒 Riêng tư | Chỉ cần **stake address (public)** — không bao giờ chạm private key |

### 🚀 Bắt đầu nhanh

```bash
cd asset-tracker
pip install -r requirements.txt

# 1. Tạo config mẫu
python tracker.py --init

# 2. Mở config.json, điền stake address của bạn vào mục "wallets"

# 3. Check thử 1 lần (không gửi thông báo)
python tracker.py --no-notify

# 4. Xuất báo cáo HTML
python tracker.py --report report.html
```

### ⚙️ Cấu hình (`config.json`)

```jsonc
{
  "message_lang": "vi",            // "vi" | "en"
  "price_enabled": true,           // bật quy đổi giá CoinGecko
  "notify": {
    "telegram": {
      "enabled": true,
      "bot_token": "123456:ABC...",  // lấy từ @BotFather — xem docs/telegram-bot-setup.md
      "chat_id": "-100123..."        // chat id của bạn/group
    }
  },
  "wallets": [
    { "label": "vi-chinh", "type": "stake",   "address": "stake1u..." },
    { "label": "vi-lanh",  "type": "address", "address": "addr1q..." }
  ]
}
```

- `type: "stake"` — theo dõi cả reward, delegation (toàn bộ tài khoản)
- `type: "address"` — theo dõi 1 payment address cụ thể
- `koios_token` — để trống cũng chạy được (tier miễn phí của Koios)

### 🔁 Chạy nền tự động

**Watch mode** — check định kỳ, chỉ thông báo khi số dư thay đổi:

```bash
python tracker.py --watch 30      # mỗi 30 phút
```

**Docker** (khuyên dùng cho chạy 24/7):

```bash
mkdir data && cp config.json data/
docker compose up -d --build
docker compose logs -f
```

**Windows Task Scheduler / cron** — chạy `python tracker.py` theo lịch,
state được lưu trong `state.json` nên mỗi lần chạy đều so sánh với lần trước.

### 🧪 Tests

```bash
pip install pytest
python -m pytest tests/ -v
```

### ⚠️ Bảo mật

- Tool này **KHÔNG BAO GIỜ** cần mnemonic / private key / signing key.
  Nếu bản nào đó hỏi seed phrase → **fake, bỏ ngay**.
- `config.json` chứa bot token → file này đã nằm trong `.gitignore`,
  **đừng commit lên GitHub**.
- Stake address là thông tin public — ai có cũng xem được số dư,
  nhưng **không thể** rút tiền từ nó.

---

## English

### ✨ Features

Multi-wallet balance tracking (stake accounts or payment addresses), native
token listing with decimal adjustment, fiat valuation (USD/VND via CoinGecko),
change detection with Telegram/Discord alerts, CSV history per wallet,
self-contained HTML reports with SVG charts, Docker support.

### 🚀 Quick start

```bash
pip install -r requirements.txt
python tracker.py --init          # creates config.json template
# edit config.json — paste your PUBLIC stake address(es)
python tracker.py --no-notify     # one-shot check
python tracker.py --watch 30      # re-check every 30 minutes
python tracker.py --report report.html
```

### ⚠️ Security

This tool only needs **public** addresses. It will never ask for your
mnemonic or private keys — never type them anywhere. `config.json` may
contain a bot token; it is git-ignored, do not commit it.

---

## 📡 Dữ liệu từ đâu? / Data sources

| API | Dùng cho | Key? |
|---|---|---|
| [Koios](https://api.koios.rest) | balance, tokens, rewards | không bắt buộc |
| [CoinGecko](https://www.coingecko.com) | giá ADA/USD, ADA/VND | không |
| Telegram Bot API | thông báo | bot token của bạn |
| Discord webhook | thông báo | webhook của bạn |

## 🗂 So sánh với bản legacy / vs legacy scripts

| | Legacy (`.gs` / `.ps1` ở root) | `asset-tracker/` v2 |
|---|---|---|
| Config | hardcode trong code | file `config.json` |
| Số ví | 1 | nhiều |
| Giá fiat | ✗ | ✓ USD + VND |
| Telegram/Discord | Telegram + email | Telegram + Discord |
| Lịch sử | Google Sheet | CSV local + HTML report |
| Chạy nền | Google Apps Script trigger | watch mode / Docker / cron |
| Tests | ✗ | ✓ pytest |
