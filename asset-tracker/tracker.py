#!/usr/bin/env python3
"""
Cardano Asset Tracker — theo dõi số dư ADA & native tokens không cần ví app/explorer.

Track ADA and native token balances for one or many wallets, directly from
public chain-indexer APIs (Koios) — no wallet app, no explorer account.

Tính năng / Features:
  - Nhiều ví cùng lúc (stake key hoặc payment address) / multi-wallet
  - Quy đổi giá fiat (USD, VND) qua CoinGecko / fiat valuation
  - Phát hiện biến động số dư và thông báo Telegram / Discord
  - Lưu lịch sử CSV + báo cáo HTML có biểu đồ / CSV history + HTML report
  - Chạy 1 lần hoặc watch theo chu kỳ / one-shot or watch mode

Chỉ cần stake address (public key) — KHÔNG BAO GIỜ nhập mnemonic/private key.
Only public stake/payment addresses are needed — NEVER enter mnemonic/private keys.

Usage:
  python tracker.py --init                  # tạo config.json mẫu
  python tracker.py                         # check 1 lần theo config.json
  python tracker.py --watch 30              # check mỗi 30 phút
  python tracker.py --report report.html    # xuất báo cáo HTML
"""

from __future__ import annotations

import argparse
import csv
import html
import json
import logging
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

try:
    import requests
except ImportError:  # pragma: no cover
    sys.exit("Thiếu thư viện 'requests'. Cài bằng: pip install requests")

__version__ = "2.0.0"

log = logging.getLogger("tracker")

KOIOS_BASE = "https://api.koios.rest/api/v1"
COINGECKO_PRICE = "https://api.coingecko.com/api/v3/simple/price"
LOVELACE_PER_ADA = 1_000_000

EXAMPLE_CONFIG = {
    "network": "mainnet",
    "koios_base_url": KOIOS_BASE,
    "koios_token": "",
    "price_enabled": True,
    "message_lang": "vi",
    "state_file": "state.json",
    "history_dir": "history",
    "notify": {
        "on_start": False,
        "telegram": {"enabled": False, "bot_token": "", "chat_id": ""},
        "discord": {"enabled": False, "webhook_url": ""},
    },
    "wallets": [
        {"label": "vi-chinh", "type": "stake", "address": "stake1uxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"},
        {"label": "vi-lanh", "type": "address", "address": "addr1qxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"},
    ],
}


# ─── Data types ──────────────────────────────────────────────────────


@dataclass
class Token:
    """Một native token trong ví / a native token holding."""

    policy_id: str
    name_hex: str
    quantity: float
    decimals: int = 0
    fingerprint: str = ""

    @property
    def display_name(self) -> str:
        return hex_to_ascii(self.name_hex) or self.fingerprint or self.policy_id[:16] + "…"


@dataclass
class WalletSnapshot:
    """Kết quả 1 lần check của 1 ví / one balance reading for one wallet."""

    label: str
    address: str
    type: str
    ada: float
    rewards_available: float = 0.0
    tokens: list[Token] = field(default_factory=list)
    checked_at: str = ""
    error: str = ""

    @property
    def total_ada(self) -> float:
        return self.ada


# ─── Pure helpers (unit-testable) ────────────────────────────────────


def hex_to_ascii(hex_str: str) -> str:
    """Chuyển asset name dạng hex sang chuỗi đọc được. Trả '' nếu không decode được.

    >>> hex_to_ascii('636f75747473636f696e')
    'couttscoin'
    """
    if not hex_str:
        return ""
    try:
        raw = bytes.fromhex(hex_str)
    except ValueError:
        return ""
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return ""
    # Chỉ nhận chuỗi in được — asset name có thể là byte rác
    if all(ch.isprintable() for ch in text) and text.strip():
        return text
    return ""


def lovelace_to_ada(lovelace: str | int | float) -> float:
    """Đổi lovelace (string từ API) sang ADA, làm tròn 6 số lẻ."""
    return round(float(lovelace) / LOVELACE_PER_ADA, 6)


def human_quantity(quantity: str | int | float, decimals: int = 0) -> float:
    """Số lượng token sau khi chia decimals của token đó."""
    q = float(quantity)
    if decimals > 0:
        q = q / (10**decimals)
    return round(q, 6)


def fmt_amount(value: float, max_decimals: int = 2) -> str:
    """Format số cho đẹp: 1,234.56 — bỏ số 0 thừa ở đuôi."""
    rounded = round(value, max_decimals)
    text = f"{rounded:,.{max_decimals}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


def detect_change(previous: float | None, current: float, epsilon: float = 1e-9) -> float | None:
    """Trả về độ chênh số dư; None nếu lần đầu check hoặc không đổi.

    >>> detect_change(None, 100.0) is None
    True
    >>> detect_change(100.0, 105.5)
    5.5
    >>> detect_change(100.0, 100.0) is None
    True
    """
    if previous is None:
        return None
    diff = round(current - previous, 6)
    if abs(diff) < epsilon:
        return None
    return diff


def sparkline_svg(points: list[float], width: int = 600, height: int = 120,
                  stroke: str = "#7c6cf0") -> str:
    """Vẽ đường biến động số dư dạng inline SVG (không cần thư viện đồ thị)."""
    if len(points) < 2:
        return ""
    lo, hi = min(points), max(points)
    span = (hi - lo) or 1.0
    pad = 8
    step = (width - 2 * pad) / (len(points) - 1)
    coords = []
    for i, v in enumerate(points):
        x = pad + i * step
        y = height - pad - ((v - lo) / span) * (height - 2 * pad)
        coords.append(f"{x:.1f},{y:.1f}")
    polyline = " ".join(coords)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img" aria-label="balance history">'
        f'<rect width="{width}" height="{height}" fill="#14121c" rx="8"/>'
        f'<polyline points="{polyline}" fill="none" stroke="{stroke}" '
        f'stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>'
        f"</svg>"
    )


# ─── Config ──────────────────────────────────────────────────────────


class ConfigError(ValueError):
    pass


def validate_config(cfg: dict) -> dict:
    """Kiểm tra config hợp lệ, raise ConfigError nếu thiếu/sai."""
    wallets = cfg.get("wallets")
    if not isinstance(wallets, list) or not wallets:
        raise ConfigError("config cần mảng 'wallets' có ít nhất 1 ví")
    valid_types = {"stake", "address"}
    for i, w in enumerate(wallets):
        if not isinstance(w, dict):
            raise ConfigError(f"wallets[{i}] phải là object")
        for key in ("label", "type", "address"):
            if not w.get(key):
                raise ConfigError(f"wallets[{i}] thiếu trường '{key}'")
        if w["type"] not in valid_types:
            raise ConfigError(f"wallets[{i}].type phải là một trong {sorted(valid_types)}")
        if not isinstance(w["label"], str) or not w["label"].strip():
            raise ConfigError(f"wallets[{i}].label không hợp lệ")
    lang = cfg.get("message_lang", "vi")
    if lang not in ("vi", "en"):
        raise ConfigError("message_lang chỉ hỗ trợ 'vi' hoặc 'en'")
    return cfg


def load_config(path: Path) -> dict:
    if not path.exists():
        raise ConfigError(
            f"Không thấy {path}. Tạo mẫu bằng: python tracker.py --init"
        )
    try:
        cfg = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ConfigError(f"{path} không phải JSON hợp lệ: {e}") from e
    merged = {**EXAMPLE_CONFIG, **cfg}
    merged["notify"] = {**EXAMPLE_CONFIG["notify"], **cfg.get("notify", {})}
    for chan in ("telegram", "discord"):
        merged["notify"][chan] = {
            **EXAMPLE_CONFIG["notify"][chan],
            **cfg.get("notify", {}).get(chan, {}),
        }
    return validate_config(merged)


# ─── API clients ─────────────────────────────────────────────────────


class ApiError(RuntimeError):
    pass


def _post_json(url: str, payload: dict, headers: dict | None = None,
               retries: int = 3, timeout: int = 30) -> list | dict:
    """POST JSON với retry + backoff đơn giản."""
    hdrs = {"Accept": "application/json", "Content-Type": "application/json"}
    if headers:
        hdrs.update(headers)
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            resp = requests.post(url, json=payload, headers=hdrs, timeout=timeout)
            if resp.status_code == 200:
                return resp.json()
            if resp.status_code in (429, 500, 502, 503, 504):
                last_err = ApiError(f"HTTP {resp.status_code}: {resp.text[:150]}")
                wait = 2**attempt
                log.warning("HTTP %s từ %s — thử lại sau %ss", resp.status_code, url, wait)
                time.sleep(wait)
                continue
            raise ApiError(f"HTTP {resp.status_code} từ {url}: {resp.text[:200]}")
        except requests.RequestException as e:
            last_err = e
            wait = 2**attempt
            log.warning("Lỗi mạng (%s) — thử lại sau %ss", e, wait)
            time.sleep(wait)
    raise ApiError(f"Không gọi được {url} sau {retries} lần thử: {last_err}")


def _get_json(url: str, params: dict | None = None, retries: int = 3,
              timeout: int = 30) -> dict:
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            resp = requests.get(url, params=params, timeout=timeout)
            if resp.status_code == 200:
                return resp.json()
            if resp.status_code in (429, 500, 502, 503, 504):
                last_err = ApiError(f"HTTP {resp.status_code}: {resp.text[:150]}")
                time.sleep(2**attempt)
                continue
            raise ApiError(f"HTTP {resp.status_code} từ {url}: {resp.text[:200]}")
        except requests.RequestException as e:
            last_err = e
            time.sleep(2**attempt)
    raise ApiError(f"Không gọi được {url}: {last_err}")


def koios_post(cfg: dict, endpoint: str, payload: dict) -> list:
    base = cfg.get("koios_base_url") or KOIOS_BASE
    headers = {}
    if cfg.get("koios_token"):
        headers["authorization"] = f"Bearer {cfg['koios_token']}"
    data = _post_json(f"{base}/{endpoint}", payload, headers=headers)
    return data if isinstance(data, list) else []


def fetch_wallet_snapshot(cfg: dict, wallet: dict) -> WalletSnapshot:
    """Lấy snapshot số dư của 1 ví từ Koios."""
    snap = WalletSnapshot(
        label=wallet["label"],
        address=wallet["address"],
        type=wallet["type"],
        ada=0.0,
        checked_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
    )
    try:
        if wallet["type"] == "stake":
            info = koios_post(cfg, "account_info", {"_stake_addresses": [wallet["address"]]})
            assets = koios_post(cfg, "account_assets", {"_stake_addresses": [wallet["address"]]})
        else:
            info = koios_post(cfg, "address_info", {"_addresses": [wallet["address"]]})
            assets = koios_post(cfg, "address_assets", {"_addresses": [wallet["address"]]})

        if info:
            row = info[0]
            if wallet["type"] == "stake":
                snap.ada = lovelace_to_ada(row.get("total_balance", 0))
                snap.rewards_available = lovelace_to_ada(row.get("rewards_available", 0))
            else:
                snap.ada = lovelace_to_ada(row.get("balance", 0))

        for item in assets or []:
            snap.tokens.append(
                Token(
                    policy_id=item.get("asset_policy", ""),
                    name_hex=item.get("asset_name", "") or "",
                    quantity=human_quantity(item.get("quantity", 0), int(item.get("decimals") or 0)),
                    decimals=int(item.get("decimals") or 0),
                    fingerprint=item.get("fingerprint", "") or item.get("asset_fingerprint", "") or "",
                )
            )
    except (ApiError, KeyError, IndexError, TypeError, ValueError) as e:
        snap.error = str(e)
        log.error("Ví %s: %s", snap.label, e)
    return snap


def fetch_ada_prices(cfg: dict) -> dict[str, float]:
    """Giá ADA theo USD/VND từ CoinGecko. Trả {} nếu lỗi (không chặn flow)."""
    if not cfg.get("price_enabled", True):
        return {}
    try:
        data = _get_json(COINGECKO_PRICE, params={"ids": "cardano", "vs_currencies": "usd,vnd"})
        return {k: float(v) for k, v in data.get("cardano", {}).items()}
    except (ApiError, ValueError, TypeError) as e:
        log.warning("Không lấy được giá ADA: %s", e)
        return {}


# ─── State & history ─────────────────────────────────────────────────


def load_state(path: Path) -> dict:
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            log.warning("state file hỏng, bắt đầu lại từ đầu")
    return {"wallets": {}}


def save_state(path: Path, state: dict) -> None:
    path.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")


def append_history_csv(history_dir: Path, snap: WalletSnapshot) -> Path:
    """Append 1 dòng snapshot vào history/<label>.csv. Trả về path file."""
    history_dir.mkdir(parents=True, exist_ok=True)
    safe_label = "".join(c if c.isalnum() or c in "-_" else "_" for c in snap.label)
    csv_path = history_dir / f"{safe_label}.csv"
    is_new = not csv_path.exists()
    with csv_path.open("a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if is_new:
            writer.writerow(["timestamp_utc", "ada_balance", "rewards_available", "token_count"])
        writer.writerow([snap.checked_at, snap.ada, snap.rewards_available, len(snap.tokens)])
    return csv_path


def read_history_csv(csv_path: Path) -> list[float]:
    """Đọc chuỗi số dư ADA từ file history để vẽ biểu đồ."""
    if not csv_path.exists():
        return []
    points: list[float] = []
    with csv_path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            try:
                points.append(float(row["ada_balance"]))
            except (KeyError, ValueError):
                continue
    return points


# ─── Messages & notifications ────────────────────────────────────────


STR = {
    "vi": {
        "up": "Ví <b>{label}</b> vừa TĂNG <b>{diff} ₳</b>",
        "down": "Ví <b>{label}</b> vừa GIẢM <b>{diff} ₳</b>",
        "balance": "Tổng số dư hiện tại: <b>{total} ₳</b>",
        "value": "Quy đổi: ~{usd} USD | {vnd} VND",
        "checked": "Thời gian check (UTC): {ts}",
        "first": "Lần check đầu tiên cho ví <b>{label}</b>: <b>{total} ₳</b>",
        "tokens": "Số loại token: {n}",
        "error": "Lỗi check ví {label}: {err}",
    },
    "en": {
        "up": "Wallet <b>{label}</b> INCREASED by <b>{diff} ₳</b>",
        "down": "Wallet <b>{label}</b> DECREASED by <b>{diff} ₳</b>",
        "balance": "Current balance: <b>{total} ₳</b>",
        "value": "Value: ~{usd} USD | {vnd} VND",
        "checked": "Checked at (UTC): {ts}",
        "first": "First check for wallet <b>{label}</b>: <b>{total} ₳</b>",
        "tokens": "Token types: {n}",
        "error": "Failed to check wallet {label}: {err}",
    },
}


def build_message(snap: WalletSnapshot, diff: float | None, prices: dict[str, float],
                  lang: str = "vi") -> str:
    """Tạo nội dung thông báo HTML cho 1 ví."""
    s = STR.get(lang, STR["vi"])
    lines: list[str] = []
    if snap.error:
        return s["error"].format(label=html.escape(snap.label), err=html.escape(snap.error))
    if diff is None:
        lines.append(s["first"].format(label=html.escape(snap.label), total=fmt_amount(snap.ada)))
    else:
        key = "up" if diff > 0 else "down"
        lines.append(s[key].format(label=html.escape(snap.label), diff=fmt_amount(abs(diff))))
        lines.append(s["balance"].format(total=fmt_amount(snap.ada)))
    if prices:
        usd = fmt_amount(snap.ada * prices.get("usd", 0))
        vnd = fmt_amount(snap.ada * prices.get("vnd", 0), 0)
        lines.append(s["value"].format(usd=usd, vnd=vnd))
    if snap.tokens:
        lines.append(s["tokens"].format(n=len(snap.tokens)))
    lines.append(s["checked"].format(ts=snap.checked_at))
    return "\n".join(lines)


def strip_html(text: str) -> str:
    """Bản plaintext của message (cho Discord/log)."""
    return text.replace("<b>", "**").replace("</b>", "**")


def notify_telegram(bot_token: str, chat_id: str, message_html: str, timeout: int = 20) -> bool:
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    try:
        resp = requests.post(
            url,
            json={
                "chat_id": chat_id,
                "text": message_html,
                "parse_mode": "HTML",
                "disable_web_page_preview": True,
            },
            timeout=timeout,
        )
        if resp.status_code != 200:
            log.warning("Telegram trả về HTTP %s: %s", resp.status_code, resp.text[:200])
            return False
        return True
    except requests.RequestException as e:
        log.warning("Gửi Telegram thất bại: %s", e)
        return False


def notify_discord(webhook_url: str, message_plain: str, timeout: int = 20) -> bool:
    try:
        resp = requests.post(webhook_url, json={"content": message_plain}, timeout=timeout)
        if resp.status_code not in (200, 204):
            log.warning("Discord trả về HTTP %s: %s", resp.status_code, resp.text[:200])
            return False
        return True
    except requests.RequestException as e:
        log.warning("Gửi Discord thất bại: %s", e)
        return False


def dispatch_notifications(cfg: dict, messages: list[str]) -> None:
    """Gửi các message qua mọi kênh đã bật trong config."""
    if not messages:
        return
    body = "\n\n".join(messages)
    tg = cfg["notify"]["telegram"]
    if tg.get("enabled") and tg.get("bot_token") and tg.get("chat_id"):
        if notify_telegram(tg["bot_token"], tg["chat_id"], body):
            log.info("Đã gửi thông báo Telegram")
    dc = cfg["notify"]["discord"]
    if dc.get("enabled") and dc.get("webhook_url"):
        if notify_discord(dc["webhook_url"], strip_html(body)):
            log.info("Đã gửi thông báo Discord")


# ─── HTML report ─────────────────────────────────────────────────────


def render_report(snapshots: list[WalletSnapshot], prices: dict[str, float],
                  histories: dict[str, list[float]], lang: str = "vi") -> str:
    """Render báo cáo HTML self-contained (dark theme, biểu đồ SVG inline)."""
    title = "Cardano Asset Tracker — Báo cáo" if lang == "vi" else "Cardano Asset Tracker — Report"
    generated = datetime.now(timezone.utc).isoformat(timespec="seconds")
    rows = []
    for snap in snapshots:
        chart = sparkline_svg(histories.get(snap.label, []))
        token_items = "".join(
            f"<li><code>{html.escape(t.display_name)}</code> — {fmt_amount(t.quantity, 6)}</li>"
            for t in snap.tokens[:50]
        ) or "<li>—</li>"
        price_line = ""
        if prices:
            price_line = (
                f"<p class='muted'>≈ {fmt_amount(snap.ada * prices.get('usd', 0))} USD · "
                f"{fmt_amount(snap.ada * prices.get('vnd', 0), 0)} VND</p>"
            )
        err = f"<p class='error'>⚠ {html.escape(snap.error)}</p>" if snap.error else ""
        rows.append(
            f"<section class='card'><h2>{html.escape(snap.label)}</h2>"
            f"<p class='addr'><code>{html.escape(snap.address[:24])}…</code></p>"
            f"<p class='balance'>{fmt_amount(snap.ada)} ₳</p>{price_line}{err}"
            f"{chart}<h3>Tokens ({len(snap.tokens)})</h3><ul>{token_items}</ul></section>"
        )
    price_note = ""
    if prices:
        price_note = (
            f"<p class='muted'>ADA/USD: {prices.get('usd', '?')} · "
            f"ADA/VND: {fmt_amount(float(prices.get('vnd', 0)), 0)}</p>"
        )
    return f"""<!DOCTYPE html>
<html lang="{lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<style>
body{{background:#14121c;color:#e8e6f0;font-family:system-ui,Segoe UI,sans-serif;margin:0;padding:24px}}
h1{{font-size:1.5rem}} .grid{{display:grid;gap:16px;grid-template-columns:repeat(auto-fit,minmax(320px,1fr))}}
.card{{background:#1e1a2e;border:1px solid #332d4d;border-radius:12px;padding:20px}}
.balance{{font-size:2rem;font-weight:700;color:#9d8cff;margin:8px 0}}
.addr{{color:#7a7594;font-size:.8rem;margin:0}} .muted{{color:#7a7594}}
.error{{color:#ff7a90}} code{{background:#2a2540;padding:1px 6px;border-radius:4px}}
ul{{padding-left:18px;max-height:200px;overflow:auto}} footer{{margin-top:24px;color:#565170;font-size:.8rem}}
</style></head>
<body><h1>₳ {html.escape(title)}</h1>{price_note}
<div class="grid">{''.join(rows)}</div>
<footer>Generated {html.escape(generated)} · cardano-asset-tracker v{__version__}</footer>
</body></html>"""


# ─── Main flow ───────────────────────────────────────────────────────


def check_once(cfg: dict, base_dir: Path, notify: bool = True) -> list[WalletSnapshot]:
    """Check tất cả ví 1 lần: snapshot → detect change → notify → lưu state/history."""
    state_path = base_dir / cfg.get("state_file", "state.json")
    history_dir = base_dir / cfg.get("history_dir", "history")
    state = load_state(state_path)
    prices = fetch_ada_prices(cfg)
    lang = cfg.get("message_lang", "vi")

    snapshots: list[WalletSnapshot] = []
    messages: list[str] = []
    for wallet in cfg["wallets"]:
        snap = fetch_wallet_snapshot(cfg, wallet)
        snapshots.append(snap)
        if snap.error:
            log.error("[%s] lỗi: %s", snap.label, snap.error)
            continue

        prev = state["wallets"].get(snap.label, {}).get("last_ada")
        diff = detect_change(prev, snap.ada)
        msg = build_message(snap, diff, prices, lang)

        # Chỉ notify khi: lần đầu check, hoặc số dư đổi
        if diff is not None or prev is None:
            messages.append(msg)
            log.info("[%s] %s", snap.label, strip_html(msg).replace("\n", " | "))
        else:
            log.info("[%s] không đổi: %s ₳", snap.label, fmt_amount(snap.ada))

        state["wallets"][snap.label] = {"last_ada": snap.ada, "checked_at": snap.checked_at}
        append_history_csv(history_dir, snap)

    save_state(state_path, state)
    if notify:
        dispatch_notifications(cfg, messages)
    return snapshots


def cmd_init(config_path: Path) -> int:
    if config_path.exists():
        print(f"⚠ {config_path} đã tồn tại — không ghi đè.")
        return 1
    config_path.write_text(
        json.dumps(EXAMPLE_CONFIG, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"✓ Đã tạo {config_path} — điền stake address của bạn vào rồi chạy lại.")
    return 0


def _fix_console_encoding() -> None:
    """Windows console mặc định cp1252 không in được Unicode/₳ — ép về UTF-8."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
        except (AttributeError, ValueError):
            pass


def main(argv: list[str] | None = None) -> int:
    _fix_console_encoding()
    parser = argparse.ArgumentParser(
        description="Cardano Asset Tracker — theo dõi số dư ADA & native tokens"
    )
    parser.add_argument("--config", default="config.json", help="đường dẫn file config (mặc định config.json)")
    parser.add_argument("--init", action="store_true", help="tạo config.json mẫu rồi thoát")
    parser.add_argument("--watch", type=int, metavar="PHÚT", help="chạy lặp lại mỗi N phút")
    parser.add_argument("--report", metavar="FILE.html", help="xuất báo cáo HTML sau khi check")
    parser.add_argument("--no-notify", action="store_true", help="không gửi thông báo Telegram/Discord")
    parser.add_argument("-v", "--verbose", action="store_true", help="log chi tiết")
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        datefmt="%H:%M:%S",
    )

    config_path = Path(args.config)
    if args.init:
        return cmd_init(config_path)

    try:
        cfg = load_config(config_path)
    except ConfigError as e:
        print(f"❌ Config lỗi: {e}", file=sys.stderr)
        return 2

    base_dir = config_path.resolve().parent

    def run_and_report() -> None:
        snapshots = check_once(cfg, base_dir, notify=not args.no_notify)
        if args.report:
            history_dir = base_dir / cfg.get("history_dir", "history")
            histories = {}
            for snap in snapshots:
                safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in snap.label)
                histories[snap.label] = read_history_csv(history_dir / f"{safe}.csv")
            report_html = render_report(snapshots, fetch_ada_prices(cfg) if cfg.get("price_enabled") else {},
                                        histories, cfg.get("message_lang", "vi"))
            Path(args.report).write_text(report_html, encoding="utf-8")
            log.info("Đã xuất báo cáo: %s", args.report)

    if args.watch and args.watch > 0:
        log.info("Watch mode — check mỗi %s phút. Ctrl+C để dừng.", args.watch)
        while True:
            run_and_report()
            time.sleep(args.watch * 60)
    else:
        run_and_report()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
