"""Unit tests cho tracker.py — chạy bằng: python -m pytest tests/ -v

Không cần mạng: mọi API call đều được mock.
"""

import csv
import json
import sys
from pathlib import Path
from unittest import mock

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import tracker  # noqa: E402


# ─── Pure helpers ────────────────────────────────────────────────────


class TestHexToAscii:
    def test_known_asset_name(self):
        assert tracker.hex_to_ascii("636f75747473636f696e") == "couttscoin"

    def test_empty(self):
        assert tracker.hex_to_ascii("") == ""
        assert tracker.hex_to_ascii(None) == ""

    def test_invalid_hex(self):
        assert tracker.hex_to_ascii("zzzz") == ""
        assert tracker.hex_to_ascii("abc") == ""  # độ dài lẻ → ValueError

    def test_non_printable_bytes_rejected(self):
        assert tracker.hex_to_ascii("00010203") == ""

    def test_utf8_multibyte(self):
        # "₳" = e2 82 b3
        assert tracker.hex_to_ascii("e282b3") == "₳"


class TestLovelaceToAda:
    def test_basic(self):
        assert tracker.lovelace_to_ada("1500000") == 1.5
        assert tracker.lovelace_to_ada(1000000) == 1.0

    def test_zero(self):
        assert tracker.lovelace_to_ada("0") == 0.0


class TestHumanQuantity:
    def test_no_decimals(self):
        assert tracker.human_quantity("1000", 0) == 1000.0

    def test_with_decimals(self):
        assert tracker.human_quantity("1000000", 6) == 1.0
        assert tracker.human_quantity("123456", 2) == 1234.56


class TestFmtAmount:
    def test_thousands_separator(self):
        assert tracker.fmt_amount(1234.56) == "1,234.56"

    def test_trailing_zeros_stripped(self):
        assert tracker.fmt_amount(100.0) == "100"
        assert tracker.fmt_amount(1.50) == "1.5"


class TestDetectChange:
    def test_first_check_returns_none(self):
        assert tracker.detect_change(None, 100.0) is None

    def test_increase(self):
        assert tracker.detect_change(100.0, 105.5) == 5.5

    def test_decrease(self):
        assert tracker.detect_change(100.0, 90.0) == -10.0

    def test_no_change_returns_none(self):
        assert tracker.detect_change(100.0, 100.0) is None

    def test_epsilon_noise_ignored(self):
        assert tracker.detect_change(100.0, 100.0 + 1e-10) is None


class TestSparklineSvg:
    def test_valid_svg(self):
        svg = tracker.sparkline_svg([1.0, 2.0, 1.5, 3.0])
        assert svg.startswith("<svg")
        assert "<polyline" in svg
        assert svg.endswith("</svg>")

    def test_too_few_points_returns_empty(self):
        assert tracker.sparkline_svg([]) == ""
        assert tracker.sparkline_svg([1.0]) == ""

    def test_flat_line_no_crash(self):
        svg = tracker.sparkline_svg([5.0, 5.0, 5.0])
        assert "<polyline" in svg  # span=0 phải fallback an toàn


# ─── Config validation ───────────────────────────────────────────────


def _valid_config() -> dict:
    return {
        "message_lang": "vi",
        "wallets": [{"label": "vi1", "type": "stake", "address": "stake1abc"}],
    }


class TestValidateConfig:
    def test_valid(self):
        assert tracker.validate_config(_valid_config())["wallets"][0]["label"] == "vi1"

    def test_empty_wallets_rejected(self):
        with pytest.raises(tracker.ConfigError):
            tracker.validate_config({"wallets": []})

    def test_missing_wallets_rejected(self):
        with pytest.raises(tracker.ConfigError):
            tracker.validate_config({})

    def test_bad_type_rejected(self):
        cfg = _valid_config()
        cfg["wallets"][0]["type"] = "mnemonic"  # không bao giờ chấp nhận
        with pytest.raises(tracker.ConfigError):
            tracker.validate_config(cfg)

    def test_missing_address_rejected(self):
        cfg = _valid_config()
        del cfg["wallets"][0]["address"]
        with pytest.raises(tracker.ConfigError):
            tracker.validate_config(cfg)

    def test_bad_lang_rejected(self):
        cfg = _valid_config()
        cfg["message_lang"] = "fr"
        with pytest.raises(tracker.ConfigError):
            tracker.validate_config(cfg)


class TestLoadConfig:
    def test_missing_file(self, tmp_path):
        with pytest.raises(tracker.ConfigError):
            tracker.load_config(tmp_path / "nope.json")

    def test_invalid_json(self, tmp_path):
        p = tmp_path / "config.json"
        p.write_text("{not json", encoding="utf-8")
        with pytest.raises(tracker.ConfigError):
            tracker.load_config(p)

    def test_defaults_merged(self, tmp_path):
        p = tmp_path / "config.json"
        p.write_text(json.dumps(_valid_config()), encoding="utf-8")
        cfg = tracker.load_config(p)
        assert cfg["koios_base_url"] == tracker.KOIOS_BASE
        assert cfg["notify"]["telegram"]["enabled"] is False
        assert cfg["state_file"] == "state.json"


# ─── API layer (mocked) ─────────────────────────────────────────────


class TestFetchWalletSnapshot:
    def _cfg(self):
        return {"koios_base_url": "https://koios.test/api/v1", "koios_token": ""}

    def test_stake_wallet(self):
        wallet = {"label": "vi1", "type": "stake", "address": "stake1abc"}

        def fake_koios(cfg, endpoint, payload):
            if endpoint == "account_info":
                return [{"total_balance": "1500000", "rewards_available": "500000"}]
            if endpoint == "account_assets":
                return [{
                    "asset_policy": "aa" * 28,
                    "asset_name": "636f75747473636f696e",
                    "quantity": "2000000",
                    "decimals": 6,
                    "fingerprint": "asset1xyz",
                }]
            return []

        with mock.patch.object(tracker, "koios_post", side_effect=fake_koios):
            snap = tracker.fetch_wallet_snapshot(self._cfg(), wallet)

        assert snap.error == ""
        assert snap.ada == 1.5
        assert snap.rewards_available == 0.5
        assert len(snap.tokens) == 1
        assert snap.tokens[0].display_name == "couttscoin"
        assert snap.tokens[0].quantity == 2.0

    def test_payment_address_wallet(self):
        wallet = {"label": "vi2", "type": "address", "address": "addr1qabc"}
        calls = []

        def fake_koios(cfg, endpoint, payload):
            calls.append(endpoint)
            if endpoint == "address_info":
                return [{"balance": "2000000"}]
            return []

        with mock.patch.object(tracker, "koios_post", side_effect=fake_koios):
            snap = tracker.fetch_wallet_snapshot(self._cfg(), wallet)

        assert "address_info" in calls
        assert snap.ada == 2.0

    def test_api_error_captured_not_raised(self):
        wallet = {"label": "vi3", "type": "stake", "address": "stake1abc"}
        with mock.patch.object(tracker, "koios_post", side_effect=tracker.ApiError("boom")):
            snap = tracker.fetch_wallet_snapshot(self._cfg(), wallet)
        assert snap.error == "boom"
        assert snap.ada == 0.0


class TestRetryLogic:
    def test_retry_on_429_then_success(self):
        r429 = mock.Mock(status_code=429, text="rate limited")
        r200 = mock.Mock(status_code=200)
        r200.json.return_value = [{"ok": True}]
        with mock.patch.object(tracker.requests, "post", side_effect=[r429, r200]) as m, \
                mock.patch.object(tracker.time, "sleep"):
            out = tracker._post_json("https://x.test", {})
        assert out == [{"ok": True}]
        assert m.call_count == 2

    def test_fatal_error_no_retry(self):
        r400 = mock.Mock(status_code=400, text="bad request")
        with mock.patch.object(tracker.requests, "post", return_value=r400) as m:
            with pytest.raises(tracker.ApiError):
                tracker._post_json("https://x.test", {})
        assert m.call_count == 1

    def test_network_error_exhausts_retries(self):
        with mock.patch.object(
            tracker.requests, "post",
            side_effect=tracker.requests.ConnectionError("down"),
        ), mock.patch.object(tracker.time, "sleep"):
            with pytest.raises(tracker.ApiError):
                tracker._post_json("https://x.test", {}, retries=2)


# ─── Messages ────────────────────────────────────────────────────────


def _snap(ada=100.0, tokens=0, error=""):
    return tracker.WalletSnapshot(
        label="vi1", address="stake1abc", type="stake", ada=ada,
        tokens=[tracker.Token("p", "636f75747473636f696e", 1.0)] * tokens,
        checked_at="2026-01-01T00:00:00+00:00", error=error,
    )


class TestBuildMessage:
    def test_first_check_vi(self):
        msg = tracker.build_message(_snap(), None, {}, "vi")
        assert "Lần check đầu tiên" in msg
        assert "100" in msg

    def test_increase_en(self):
        msg = tracker.build_message(_snap(105.0), 5.0, {}, "en")
        assert "INCREASED" in msg
        assert "5" in msg

    def test_decrease(self):
        msg = tracker.build_message(_snap(90.0), -10.0, {}, "vi")
        assert "GIẢM" in msg

    def test_price_line_included(self):
        msg = tracker.build_message(_snap(100.0), 1.0, {"usd": 0.5, "vnd": 12500}, "vi")
        assert "USD" in msg and "VND" in msg

    def test_error_message(self):
        msg = tracker.build_message(_snap(error="boom"), None, {}, "vi")
        assert "boom" in msg

    def test_label_html_escaped(self):
        snap = _snap()
        snap.label = "<script>alert(1)</script>"
        msg = tracker.build_message(snap, None, {}, "vi")
        assert "<script>" not in msg

    def test_strip_html(self):
        assert "**bold**" == tracker.strip_html("<b>bold</b>")


# ─── State & history ─────────────────────────────────────────────────


class TestStateHistory:
    def test_state_roundtrip(self, tmp_path):
        state = {"wallets": {"vi1": {"last_ada": 5.5}}}
        p = tmp_path / "state.json"
        tracker.save_state(p, state)
        assert tracker.load_state(p) == state

    def test_corrupt_state_recovers(self, tmp_path):
        p = tmp_path / "state.json"
        p.write_text("{broken", encoding="utf-8")
        assert tracker.load_state(p) == {"wallets": {}}

    def test_csv_append_and_read(self, tmp_path):
        snap = _snap(ada=42.0)
        csv_path = tracker.append_history_csv(tmp_path, snap)
        snap2 = _snap(ada=43.5)
        tracker.append_history_csv(tmp_path, snap2)

        with csv_path.open(newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == 2  # header chỉ ghi 1 lần

        points = tracker.read_history_csv(csv_path)
        assert points == [42.0, 43.5]

    def test_label_sanitized_in_filename(self, tmp_path):
        snap = _snap()
        snap.label = "../../etc/passwd"
        csv_path = tracker.append_history_csv(tmp_path, snap)
        assert csv_path.parent == tmp_path
        assert ".." not in csv_path.name


# ─── HTML report ─────────────────────────────────────────────────────


class TestReport:
    def test_render_contains_wallets(self):
        snaps = [_snap(ada=10.0, tokens=2)]
        html_out = tracker.render_report(snaps, {"usd": 0.5}, {"vi1": [1, 2, 3]}, "vi")
        assert "vi1" in html_out
        assert "<svg" in html_out
        assert "couttscoin" in html_out

    def test_render_no_price_no_crash(self):
        html_out = tracker.render_report([_snap()], {}, {}, "en")
        assert "<html" in html_out

    def test_report_escapes_html(self):
        snap = _snap()
        snap.label = "<img onerror=x>"
        out = tracker.render_report([snap], {}, {}, "vi")
        assert "<img onerror" not in out


# ─── Notifications (mocked) ──────────────────────────────────────────


class TestNotify:
    def test_telegram_success(self):
        resp = mock.Mock(status_code=200)
        with mock.patch.object(tracker.requests, "post", return_value=resp) as m:
            assert tracker.notify_telegram("tok", "chat", "<b>hi</b>") is True
        payload = m.call_args.kwargs["json"]
        assert payload["parse_mode"] == "HTML"
        assert payload["chat_id"] == "chat"

    def test_telegram_failure_returns_false(self):
        with mock.patch.object(
            tracker.requests, "post",
            side_effect=tracker.requests.ConnectionError("down"),
        ):
            assert tracker.notify_telegram("tok", "chat", "hi") is False

    def test_discord_success(self):
        resp = mock.Mock(status_code=204)
        with mock.patch.object(tracker.requests, "post", return_value=resp):
            assert tracker.notify_discord("https://hook.test", "hi") is True

    def test_dispatch_skips_disabled_channels(self):
        cfg = {
            "notify": {
                "telegram": {"enabled": False, "bot_token": "", "chat_id": ""},
                "discord": {"enabled": False, "webhook_url": ""},
            }
        }
        with mock.patch.object(tracker.requests, "post") as m:
            tracker.dispatch_notifications(cfg, ["hello"])
        assert m.call_count == 0


# ─── End-to-end check_once (mocked APIs) ─────────────────────────────


class TestCheckOnce:
    def test_full_cycle(self, tmp_path):
        cfg = tracker.validate_config({
            **tracker.EXAMPLE_CONFIG,
            "message_lang": "vi",
            "price_enabled": False,
            "wallets": [{"label": "vi1", "type": "stake", "address": "stake1abc"}],
        })
        cfg["notify"] = {
            "on_start": False,
            "telegram": {"enabled": False, "bot_token": "", "chat_id": ""},
            "discord": {"enabled": False, "webhook_url": ""},
        }

        def fake_koios(cfg_, endpoint, payload):
            if endpoint == "account_info":
                return [{"total_balance": "100000000", "rewards_available": "0"}]
            return []

        with mock.patch.object(tracker, "koios_post", side_effect=fake_koios):
            snaps = tracker.check_once(cfg, tmp_path, notify=False)
            assert snaps[0].ada == 100.0
            assert (tmp_path / "state.json").exists()
            assert (tmp_path / "history" / "vi1.csv").exists()

            # Lần 2 cùng số dư — không crash, vẫn ghi history
            tracker.check_once(cfg, tmp_path, notify=False)
            points = tracker.read_history_csv(tmp_path / "history" / "vi1.csv")
            assert points == [100.0, 100.0]

            # Lần 3 số dư đổi — state cập nhật
            def fake_koios2(cfg_, endpoint, payload):
                if endpoint == "account_info":
                    return [{"total_balance": "150000000", "rewards_available": "0"}]
                return []

            with mock.patch.object(tracker, "koios_post", side_effect=fake_koios2):
                tracker.check_once(cfg, tmp_path, notify=False)
            state = json.loads((tmp_path / "state.json").read_text(encoding="utf-8"))
            assert state["wallets"]["vi1"]["last_ada"] == 150.0
