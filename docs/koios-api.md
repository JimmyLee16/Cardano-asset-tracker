# 📡 Koios API — quick reference cho tracker

[Koios](https://koios.rest) là public API đọc dữ liệu blockchain Cardano —
miễn phí tier cơ bản, không bắt buộc API key cho usage nhẹ. Tracker trong
repo này dùng các endpoint sau.

Base URL: `https://api.koios.rest/api/v1`

## Endpoints đang dùng

### `POST /account_info` — thông tin tài khoản theo stake address

```json
// Request
{ "_stake_addresses": ["stake1u..."] }

// Response (rút gọn)
[{
  "stake_address": "stake1u...",
  "status": "registered",
  "delegated_pool": "pool1...",
  "total_balance": "15234567890",      ← lovelace (string), chia 1e6 = ADA
  "rewards": "123456000",
  "withdrawals": "0",
  "rewards_available": "123456000",
  "utxo": "..."
}]
```

`total_balance` đã bao gồm UTXO + rewards — đây là con số tracker hiển thị.

### `POST /account_assets` — native tokens của stake address

```json
// Request
{ "_stake_addresses": ["stake1u..."] }

// Response — mảng các asset
[{
  "asset_policy": "aa1234...",        ← policy id (hex, 56 ký tự)
  "asset_name": "636f75747473",       ← tên token dạng HEX → decode ASCII
  "fingerprint": "asset1...",         ← CIP-14 fingerprint (dễ tra cứu)
  "decimals": 6,                      ← chia quantity cho 10^decimals
  "quantity": "2000000"               ← số lượng thô (string)
}]
```

Ví dụ trên: `hex(636f75747473) → "coutts"`, quantity `2000000` với 6 decimals
→ người dùng sở hữu **2.0 COUTTS**.

### `POST /address_info` / `POST /address_assets`

Giống hai endpoint trên nhưng theo **payment address** (`addr1...`),
payload key là `"_addresses": ["addr1q..."]`. Trả về `balance` thay vì
`total_balance`, không có rewards.

## Rate limits & API key

- Không key: tier cộng đồng, đủ cho vài ví check mỗi 15–30 phút
- Nếu chạy nhiều ví / chu kỳ ngắn: đăng ký key miễn phí tại
  [koios.rest](https://koios.rest) rồi điền vào `koios_token` trong config —
  tracker sẽ gửi header `authorization: Bearer <token>`

## Decode asset name hex → ASCII

```
"636f75747473636f696e" → tách từng cặp hex → 63 6f 75 74 74 73 63 6f 69 6e
                       → chr từng byte      → c  o  u  t  t  s  c  o  i  n
```

Trong tracker v2 xem hàm `hex_to_ascii()` ở `asset-tracker/tracker.py` —
có xử lý edge case (tên không phải UTF-8, byte rác → fallback fingerprint).

## API thay thế

Tracker viết theo kiểu module — có thể đổi backend sang:

- [Blockfrost](https://blockfrost.io) — phổ biến, free tier 50k req/ngày (cần key)
- [Maestro](https://www.gomaestro.org) — free tier có giới hạn
- Node + `cardano-cli query` / `cardano-db-sync` — tự host, riêng tư tuyệt đối

PR nào implement thêm backend đều welcome — xem [CONTRIBUTING.md](../CONTRIBUTING.md).

## Tham khảo

- Koios docs đầy đủ: https://api.koios.rest/ (Swagger UI)
- CIP-14 asset fingerprint: https://cips.cardano.org/cip/CIP-14
