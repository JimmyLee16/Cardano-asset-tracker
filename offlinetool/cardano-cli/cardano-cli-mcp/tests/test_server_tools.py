"""Tests cho server.py tools — mock run_cli, không cần cardano-cli thật."""

import json
import os
from pathlib import Path
from unittest import mock

import pytest

import server
import config


def _decode(result_str: str) -> dict:
    return json.loads(result_str)


class TestImportAndRegistration:
    def test_server_imports(self):
        assert server.mcp is not None
        assert server.mcp.name == "cardano-cli"

    def test_tools_are_callable(self):
        # FastMCP decorator phải giữ function gọi trực tiếp được
        assert callable(server.cli_version)
        assert callable(server.create_multisig_script)


class TestCliArgsConstruction:
    def test_cli_version(self):
        with mock.patch.object(server, "run_cli",
                               return_value={"success": True, "stdout": "11", "stderr": "", "returncode": 0}) as m:
            server.cli_version()
        assert m.call_args[0][0] == ["version"]

    def test_address_key_gen_normal(self):
        with mock.patch.object(server, "run_cli_with_files",
                               return_value={"success": True}) as m:
            server.address_key_gen()
        args = m.call_args[0][0]
        assert args[:2] == ["address", "key-gen"]
        assert "--normal-key" in args
        assert "--verification-key-file" in args

    def test_address_key_gen_extended(self):
        with mock.patch.object(server, "run_cli_with_files",
                               return_value={"success": True}) as m:
            server.address_key_gen(key_type="extended")
        assert "--extended-key" in m.call_args[0][0]

    def test_transaction_sign_includes_network(self):
        with mock.patch.object(server, "run_cli_with_files",
                               return_value={"success": True}) as m:
            server.transaction_sign()
        args = m.call_args[0][0]
        assert "transaction" in args and "sign" in args
        assert "--mainnet" in args  # CARDANO_NETWORK=mainnet trong conftest

    def test_get_key_hashes_multiple(self):
        def fake_run(args, **kw):
            return {"success": True, "stdout": "hash123", "stderr": "", "returncode": 0}
        with mock.patch.object(server, "run_cli", side_effect=fake_run) as m:
            out = _decode(server.get_key_hashes(["a.vkey", "b.vkey"]))
        assert out["key_hashes"]["a.vkey"] == "hash123"
        assert m.call_count == 2


class TestMultisigScripts:
    KEYS = ["aa" * 28, "bb" * 28, "cc" * 28]

    def test_all_script_when_required_equals_n(self):
        out = _decode(server.create_multisig_script(self.KEYS, required=3, out_file="ms-all.json"))
        assert out["script_type"] == "all"
        assert len(out["script"]["scripts"]) == 3
        assert all(s["type"] == "sig" for s in out["script"]["scripts"])

    def test_any_script_when_required_1(self):
        out = _decode(server.create_multisig_script(self.KEYS, required=1, out_file="ms-any.json"))
        assert out["script_type"] == "any"

    def test_atleast_script_for_m_of_n(self):
        out = _decode(server.create_multisig_script(self.KEYS, required=2, out_file="ms-2of3.json"))
        assert out["script_type"] == "atLeast"
        assert out["script"]["required"] == 2
        assert len(out["script"]["scripts"]) == 3

    def test_default_required_is_all(self):
        out = _decode(server.create_multisig_script(self.KEYS, out_file="ms-def.json"))
        assert out["required"] == 3
        assert out["script_type"] == "all"

    def test_script_file_written(self, workspace):
        server.create_multisig_script(self.KEYS, required=2, out_file="written.json")
        written = json.loads((workspace / "written.json").read_text())
        assert written["type"] == "atLeast"
        assert written["required"] == 2

    def test_timelock_before(self):
        out = _decode(server.create_time_locked_multisig_script(
            self.KEYS, required=2, before_slot=99999, out_file="ms-tl.json"))
        types = [s["type"] for s in out["script"]["scripts"]]
        assert "atLeast" in types and "before" in types

    def test_timelock_after(self):
        out = _decode(server.create_time_locked_multisig_script(
            self.KEYS, after_slot=1000, out_file="ms-tl2.json"))
        types = [s["type"] for s in out["script"]["scripts"]]
        assert "after" in types

    def test_timelock_none_returns_plain_multisig(self):
        out = _decode(server.create_time_locked_multisig_script(
            self.KEYS, required=3, out_file="ms-tl3.json"))
        # không có slot nào → script chính là multisig thuần
        assert out["script"]["type"] == "all"


class TestWorkspaceFiles:
    def test_list_workspace(self, workspace):
        (workspace / "hello.txt").write_text("xin chào", encoding="utf-8")
        out = json.loads(server.list_workspace_files())
        names = [f["name"] for f in out["files"]]
        assert "hello.txt" in names

    def test_read_existing_file(self, workspace):
        (workspace / "doc.txt").write_text("nội dung", encoding="utf-8")
        out = json.loads(server.read_workspace_file("doc.txt"))
        assert out["content"] == "nội dung"

    def test_read_missing_file_returns_error(self):
        out = json.loads(server.read_workspace_file("khong-co.txt"))
        assert "error" in out

    def test_path_traversal_blocked(self, workspace):
        """read_workspace_file KHÔNG được đọc file ngoài workspace (bảo mật MCP)."""
        secret = workspace.parent / "secret-outside.txt"
        secret.write_text("PRIVATE DATA", encoding="utf-8")
        try:
            out = json.loads(server.read_workspace_file("../secret-outside.txt"))
            assert "error" in out, f"traversal không bị chặn: {out}"
            assert "PRIVATE DATA" not in json.dumps(out)
        finally:
            secret.unlink(missing_ok=True)

    def test_absolute_path_outside_workspace_blocked(self):
        out = json.loads(server.read_workspace_file(os.path.abspath(os.sep) + "windows" + os.sep + "win.ini"))
        assert "error" in out or "content" not in out
