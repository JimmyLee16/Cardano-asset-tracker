# 🔒 Security Policy

## Nguyên tắc vàng của repo này

> **Không một tool nào trong repo này yêu cầu mnemonic / seed phrase /
> private key / signing key (.skey) của bạn để *theo dõi số dư*.**

Nếu bạn thấy bản copy nào đó của các tool này hỏi seed phrase khi check số dư
→ đó là bản giả mạo / độc hại. Báo ngay cho chúng tôi.

Phân biệt rõ 2 nhóm tool:

| Nhóm | Cần gì | Tuyệt đối không |
|---|---|---|
| **Theo dõi số dư** (asset-tracker, .gs scripts) | Chỉ stake/payment address (**public**) | Không bao giờ cần key |
| **Offline key tools** (offlinetool/) | Tạo key **mới** trên máy offline của bạn | Không bao giờ gửi key ra internet |

## Thực hành an toàn khi dùng

1. **Đọc code trước khi chạy** — repo mở 100%, mọi script đều ngắn và đọc được.
2. **`config.json` chứa Telegram bot token** — file này đã nằm trong `.gitignore`.
   Không commit, không share screenshot có token.
3. **Stake address là public** — an toàn để dùng với tracker, nhưng hiểu rằng
   ai có nó cũng xem được số dư ví đó.
4. Với **offlinetool**: chạy trên máy không kết nối mạng nếu tạo key thật,
   xóa file mnemonic sau khi backup an toàn (giấy, kim loại).
5. Kiểm tra file `.ps1` lưu đúng **UTF-8 with BOM** trước khi chạy trên
   Windows PowerShell 5.1 (tránh lỗi encoding tiếng Việt).

## Reporting a Vulnerability / Báo cáo lỗ hổng

Nếu phát hiện vấn đề bảo mật trong repo:

- **Không** mở public issue nếu lỗ hổng nhạy cảm
- Liên hệ qua [Telegram ADA Việt Nam](https://t.me/ADA_VIET) hoặc
  mở [GitHub Security Advisory](https://github.com/JimmyLee16/Cardano-asset-tracker/security/advisories/new)
- Chúng tôi sẽ phản hồi sớm nhất có thể (dự án cộng đồng, volunteer duy trì)

## Phạm vi

Đây là dự án cộng đồng không tài trợ — không có bug bounty tiền mặt,
nhưng mọi báo cáo đều được ghi nhận trong release notes.
