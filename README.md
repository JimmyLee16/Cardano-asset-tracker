# 🛰️ Cardano Asset Tracker & Offline Tools

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![CI](https://github.com/JimmyLee16/Cardano-asset-tracker/actions/workflows/ci.yml/badge.svg)](https://github.com/JimmyLee16/Cardano-asset-tracker/actions/workflows/ci.yml)
[![Cardano](https://img.shields.io/badge/blockchain-Cardano-0033ad.svg)](https://cardano.org)
[![Koios API](https://img.shields.io/badge/data-Koios%20API-7c6cf0.svg)](https://koios.rest)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

> 🇻🇳 Bộ công cụ cộng đồng cho người dùng Cardano: **theo dõi số dư ví không cần ví app/explorer**,
> **tạo địa chỉ & multi-sig offline**, **MCP server cho cardano-cli** — miễn phí, mở mã nguồn, tôn trọng riêng tư.
>
> 🇬🇧 Community toolkit for Cardano users: **wallet balance tracking without wallet apps/explorers**,
> **offline address & multi-sig generation**, **cardano-cli MCP server** — free, open source, privacy-first.

**Người duy trì / Maintainer:** Jimmy Lee · [VCC Pool](https://vietcardano.io.vn) · [Telegram ADA Việt Nam](https://t.me/ADA_VIET)

---

## 📋 Mục lục

- [Tính năng tổng quan](#-tính-năng-tổng-quan)
- [Bắt đầu nhanh](#-bắt-đầu-nhanh)
- [Cấu trúc repo](#-cấu-trúc-repo)
- [Bảo mật](#-bảo-mật)
- [Đóng góp](#-đóng-góp)

## ✨ Tính năng tổng quan

| 🧰 Tool | Mô tả | Nền tảng | Docs |
|---|---|---|---|
| [**🧾 Asset Tracker v2**](asset-tracker/) | Theo dõi ADA + native tokens nhiều ví, giá fiat USD/VND, thông báo Telegram/Discord, báo cáo HTML có biểu đồ, Docker | Python, PowerShell, Docker | [đọc](asset-tracker/README.md) |
| [**📡 Tracker zero-cost (Google Apps Script)**](tracking_số_dư_stakekey.js) | Bot thông báo số dư chạy miễn phí trên Google Sheets + Telegram — không cần máy tính riêng | Google Apps Script | [hướng dẫn](docs/telegram-bot-setup.md) |
| [**🔑 Offline Address Tool**](offlinetool/normal-address/) | Tạo mnemonic, payment/stake/delegated address hoàn toàn offline bằng `cardano-address` | Windows PowerShell | [đọc](offlinetool/normal-address/README.md) |
| [**👥 Multi-Sig Tool**](offlinetool/multi-sig-address/) | Địa chỉ multi-sig M-of-N (tiết kiệm cho con, quản lý nhóm) | Windows PowerShell | [đọc](offlinetool/multi-sig-address/README.md) |
| [**🤖 cardano-cli MCP server**](offlinetool/cardano-cli/cardano-cli-mcp/) | 55 MCP tools wrap cardano-cli — dùng AI assistant build/sign TX, vote governance, mint token | Python + MCP | [đọc](offlinetool/cardano-cli/cardano-cli-mcp/README.md) · [55 tools](offlinetool/cardano-cli/cardano-cli-mcp/TOOLS.md) |
| [**🌙 Midnight Scavenger Checker**](Midnight_Scavenger/) | Check hàng loạt địa chỉ qua Midnight API (GUI, CSV import) | Windows PowerShell | [đọc](Midnight_Scavenger/README.md) |
| [**📖 cardano-cli docs**](offlinetool/cardano-cli/) | Tài liệu cardano-cli v11 chia theo era + Jupyter notebooks + workflow guides | Markdown | [đọc](offlinetool/cardano-cli/README.md) |

## 🚀 Bắt đầu nhanh

### Theo dõi số dư ví trong 2 phút

```bash
git clone https://github.com/JimmyLee16/Cardano-asset-tracker.git
cd Cardano-asset-tracker/asset-tracker
pip install -r requirements.txt
python tracker.py --init          # tạo config.json
# → điền stake address (public) của bạn vào config.json
python tracker.py --report report.html
```

**Windows không cần cài Python?** Dùng bản PowerShell:

```powershell
cd asset-tracker
copy config.example.json config.json   # rồi điền stake address
powershell -ExecutionPolicy Bypass -File tracker.ps1
```

### Chỉ cần stake address — không bao giờ cần private key

```
stake1u8...  ← thông tin PUBLIC, an toàn để dùng ✅
mnemonic / .skey / seed phrase  ← tool KHÔNG BAO GIỜ hỏi ❌
```

## 🗂 Cấu trúc repo

```
├── asset-tracker/            ⭐ tracker v2 — Python + PowerShell + Docker + tests
│   ├── tracker.py            — multi-wallet, fiat price, HTML report, Telegram/Discord
│   ├── tracker.ps1           — bản Windows-native (đọc cùng config.json)
│   ├── tests/                — 53 pytest unit tests
│   └── Dockerfile            — chạy nền 24/7
│
├── tracking_so_du_address.gs       — tracker zero-cost qua Google Apps Script (theo address)
├── tracking_số_dư_stakekey.js      — bản theo stake key (kèm rewards)
│
├── cardano asset tracker/    — docs & scripts tracker bản legacy
├── Midnight_Scavenger/       — công cụ check địa chỉ Midnight (vie/en)
│
├── offlinetool/
│   ├── normal-address/       — tạo ví offline 1-click / manual
│   ├── multi-sig-address/    — multi-sig M-of-N + usecase thực tế
│   └── cardano-cli/          — docs cardano-cli v11 + MCP server (55 tools) + notebooks
│
├── docs/                     — hướng dẫn chi tiết (Telegram bot, Koios API…)
├── scripts/                  — công cụ dev (syntax checker…)
└── .github/                  — CI workflow + issue/PR templates
```

## 🔒 Bảo mật

- Tool **không bao giờ** yêu cầu mnemonic/private key — xem [SECURITY.md](SECURITY.md)
- Stake/payment address là thông tin **public**: xem được số dư nhưng không rút được tiền
- File `config.json` chứa bot token cá nhân đã nằm trong `.gitignore` — đừng commit
- Scripts chạy trực tiếp trên máy bạn — **đọc code trước khi chạy** (repo này mở 100%)

## 🤝 Đóng góp

PR welcome! Xem [CONTRIBUTING.md](CONTRIBUTING.md) — đặc biệt cần:

- 🌐 Bản bash/macOS của tracker
- 🔔 Thêm kênh thông báo (email, Matrix, Nostr…)
- 🧩 Hoàn thiện `scavengerminefullmanual.ps1` (đang truncated)
- 📝 Dịch tài liệu

## ⚖️ Disclaimer

Công cụ cộng đồng miễn phí cho mục đích học tập. Tác giả không chịu trách nhiệm
về thiệt hại phát sinh từ việc sử dụng. Luôn tự kiểm chứng code trước khi chạy
với dữ liệu thật. **DYOR.**

## 📜 License

[MIT](LICENSE) © 2024–2026 Jimmy Lee / VCC Pool
