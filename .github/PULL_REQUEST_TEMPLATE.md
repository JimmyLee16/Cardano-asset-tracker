## Tóm tắt / Summary

<!-- PR này làm gì? -->

## Loại thay đổi

- [ ] 🐛 Bug fix
- [ ] ✨ Tính năng mới
- [ ] 📝 Docs
- [ ] ♻️ Refactor / cleanup
- [ ] 🧪 Tests

## Checklist

- [ ] `python -m pytest asset-tracker/tests/ -q` pass
- [ ] `python -m pytest offlinetool/cardano-cli/cardano-cli-mcp/tests/ -q` pass (nếu đụng MCP server)
- [ ] `pwsh -File scripts/check-ps1-syntax.ps1` pass (nếu sửa/thêm .ps1)
- [ ] Không hardcode secret/token/mnemonic trong code
- [ ] File `.ps1` mới đã lưu **UTF-8 with BOM** (cho Windows PowerShell 5.1)
- [ ] Đã test thực tế trên máy mình (mô tả ngắn bên dưới)

## Đã test như thế nào?

<!-- chạy lệnh gì, kết quả sao -->
