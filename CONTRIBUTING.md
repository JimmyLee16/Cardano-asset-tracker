# 🤝 Contributing — Đóng góp

Cảm ơn bạn quan tâm! Repo này là công cụ cộng đồng — mọi đóng góp đều quý,
kể cả typo trong docs. / Thanks for your interest! This is a community
toolkit — every contribution matters, even docs typos.

## Cách đóng góp nhanh

```bash
# 1. Fork repo, clone về
git clone https://github.com/<bạn>/Cardano-asset-tracker.git

# 2. Tạo branch
git checkout -b feature/ten-tinh-nang

# 3. Code + verify (xem checklist bên dưới)

# 4. Push & mở Pull Request
```

## ✅ Checklist trước khi PR

CI sẽ chạy tự động các bước này — chạy local trước cho nhanh:

```bash
# Python syntax + tests
python -m compileall asset-tracker offlinetool
python -m pytest asset-tracker/tests/ -q
python -m pytest offlinetool/cardano-cli/cardano-cli-mcp/tests/ -q

# PowerShell syntax (cần PowerShell 7+)
pwsh -File scripts/check-ps1-syntax.ps1

# JavaScript/Apps Script syntax (cần Node)
node --check tracking_số_dư_stakekey.js
```

## 📏 Quy ước

- **Không hardcode secrets** — token/key đi qua config file, và config mẫu
  chỉ chứa placeholder. Tuyệt đối không commit mnemonic/private key thật
  (kể cả trong test — dùng data giả).
- **UI/docs ưu tiên tiếng Việt** vì cộng đồng chính là người Việt;
  có thêm bản English càng tốt.
- **Script phải chạy được trên Windows PowerShell 5.1** nếu nhắm user Windows
  — lưu file `.ps1` ở định dạng **UTF-8 with BOM**.
- Python code tương thích **3.10+**, không thêm dependency nặng nếu không cần
  (tracker hiện chỉ cần `requests`).
- Test mới cho tính năng mới — xem `asset-tracker/tests/` làm mẫu.

## 🎯 Đang cần người nhận

- [ ] Hoàn thiện `scavengerminefullmanual.ps1` — file gốc bị truncated,
      cần viết tiếp phần cuối (xem warning header trong file)
- [ ] Bản bash/macOS của tracker
- [ ] Thêm kênh thông báo: email SMTP, Matrix, Nostr
- [ ] Chart ảnh PNG trong thông báo Telegram
- [ ] Dịch `docs/` sang English hoàn chỉnh

## 💬 Hỏi đáp

[Telegram ADA Việt Nam](https://t.me/ADA_VIET) — kênh cộng đồng chính.
