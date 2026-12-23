# 🤖 Hướng dẫn tạo Telegram Bot nhận thông báo số dư

Hướng dẫn từng bước để tracker gửi thông báo về Telegram của bạn —
áp dụng cho cả `asset-tracker` (Python/PowerShell) lẫn bản Google Apps Script.

---

## Bước 1 — Tạo bot với @BotFather

1. Mở Telegram, tìm **[@BotFather](https://t.me/BotFather)** (tích xanh chính chủ)
2. Gửi lệnh `/newbot`
3. Đặt tên hiển thị cho bot — ví dụ: `Vi ADA cua toi`
4. Đặt username kết thúc bằng `bot` — ví dụ: `vi_ada_cua_toi_bot`
5. BotFather trả về **HTTP API token** dạng:
   ```
   1234567890:AAE5x-abc123xyz...
   ```
   → **Đây là `bot_token`**. Giữ kín như mật khẩu — ai có token điều khiển được bot.

## Bước 2 — Lấy chat ID

### Nếu muốn bot nhắn riêng cho bạn

1. Mở chat với bot bạn vừa tạo, nhấn **Start** hoặc gửi `/start`
2. Mở trình duyệt, vào:
   ```
   https://api.telegram.org/bot<TOKEN_CUA_BAN>/getUpdates
   ```
3. Tìm trong JSON: `"chat":{"id":123456789` → số đó là `chat_id` của bạn

### Nếu muốn bot nhắn vào group

1. Tạo group (hoặc dùng group sẵn có), **add bot vào group**
2. Gửi 1 tin nhắn bất kỳ trong group
3. Vào link `getUpdates` như trên → tìm `"chat":{"id":-100...`
   → chat id của group thường **bắt đầu bằng dấu trừ** — copy cả dấu `-`

> 💡 Mẹo: nếu `getUpdates` trả về `{"result":[]}` — gửi thêm tin nhắn mới
> vào chat/group rồi refresh lại trang.

## Bước 3 — Điền vào config

### Với `asset-tracker` v2 (khuyên dùng)

```jsonc
// config.json
"notify": {
  "telegram": {
    "enabled": true,
    "bot_token": "1234567890:AAE5x-abc123xyz...",
    "chat_id": "-1001234567890"
  }
}
```

Test ngay:

```bash
python tracker.py --report report.html
# lần check đầu tiên luôn gửi thông báo → kiểm tra Telegram
```

### Với bản Google Apps Script (zero-cost)

Điền vào đầu file script trong Apps Script editor:

```js
var telegramBotToken = "1234567890:AAE5x-abc123xyz...";
var telegramChatId = "-1001234567890";
```

Xem thêm phần chạy tự động bằng trigger ở mục dưới.

## Bước 4 — (Apps Script) Hẹn giờ chạy tự động

1. Trong Apps Script editor → menu trái chọn **⏰ Triggers** (Đồng hồ)
2. **Add Trigger** → chọn function `soduADA` (hoặc `compareAndPrintResults`)
3. Select event source: **Time-driven** → **Minutes timer** → **Every 30 minutes**
4. Save — xong, Google chạy miễn phí cho bạn 24/7

## ❓ Troubleshooting

| Lỗi | Nguyên nhân | Cách sửa |
|---|---|---|
| `401 Unauthorized` | Sai token | Copy lại token từ BotFather, check không thừa space |
| `400 chat not found` | Bot chưa được start / chưa add vào group | Nhấn Start trong chat với bot, hoặc add bot vào group rồi gửi tin nhắn |
| `403 bot was blocked` | Bạn đã block bot | Unblock rồi /start lại |
| Không thấy chat id trong getUpdates | Chưa có tin nhắn nào | Gửi tin nhắn vào chat/group trước |

## 🔒 Lưu ý bảo mật

- Token bot = quyền điều khiển bot → không commit lên GitHub, không post public
- Nếu lỡ lộ token: vào @BotFather → `/mybots` → chọn bot → **API Token** →
  **Revoke current token** để cấp token mới
- Bot chỉ đọc/gửi tin nhắn — nó **không thể** rút tiền từ ví của bạn
  (tracker chỉ dùng public address)
