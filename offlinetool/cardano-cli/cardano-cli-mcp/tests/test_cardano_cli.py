"""Tests cho cardano_cli.py — subprocess wrapper (mocked, không cần cardano-cli thật)."""

import subprocess
from unittest import mock

import cardano_cli
import config


class TestRunCli:
    def test_missing_binary_returns_error(self):
        # conftest trỏ CARDANO_CLI_PATH vào file không tồn tại
        with mock.patch("shutil.which", return_value=None):
            result = cardano_cli.run_cli(["version"])
        assert result["success"] is False
        assert result["returncode"] == -1
        assert "not found" in result["stderr"]

    def test_successful_run(self, workspace):
        fake_exe = workspace / "cardano-cli.exe"
        fake_exe.write_text("fake")  # chỉ cần tồn tại để qua check
        completed = subprocess.CompletedProcess(
            args=[], returncode=0, stdout="cardano-cli 11.0.0.0\n", stderr=""
        )
        with mock.patch.object(config, "CARDANO_CLI", str(fake_exe)), \
                mock.patch("cardano_cli.CARDANO_CLI", str(fake_exe)), \
                mock.patch("subprocess.run", return_value=completed) as m:
            result = cardano_cli.run_cli(["version"])
        assert result["success"] is True
        assert "11.0.0.0" in result["stdout"]
        assert m.call_args[0][0][-1] == "version"

    def test_nonzero_exit(self, workspace):
        fake_exe = workspace / "cardano-cli.exe"
        fake_exe.write_text("fake")
        completed = subprocess.CompletedProcess(
            args=[], returncode=1, stdout="", stderr="bad args"
        )
        with mock.patch("cardano_cli.CARDANO_CLI", str(fake_exe)), \
                mock.patch("subprocess.run", return_value=completed):
            result = cardano_cli.run_cli(["nonsense"])
        assert result["success"] is False
        assert result["stderr"] == "bad args"

    def test_timeout(self, workspace):
        fake_exe = workspace / "cardano-cli.exe"
        fake_exe.write_text("fake")
        with mock.patch("cardano_cli.CARDANO_CLI", str(fake_exe)), \
                mock.patch("subprocess.run", side_effect=subprocess.TimeoutExpired("x", 5)):
            result = cardano_cli.run_cli(["slow"], timeout=5)
        assert result["success"] is False
        assert "timed out" in result["stderr"]

    def test_exception_captured(self, workspace):
        fake_exe = workspace / "cardano-cli.exe"
        fake_exe.write_text("fake")
        with mock.patch("cardano_cli.CARDANO_CLI", str(fake_exe)), \
                mock.patch("subprocess.run", side_effect=OSError("winerr 193")):
            result = cardano_cli.run_cli(["version"])
        assert result["success"] is False
        assert "winerr" in result["stderr"]


class TestRunCliWithFiles:
    def test_reads_back_output_files(self, workspace):
        fake_exe = workspace / "cardano-cli.exe"
        fake_exe.write_text("fake")
        out = workspace / "tx.signed"
        out.write_text('{"type":"Tx"}')

        completed = subprocess.CompletedProcess(args=[], returncode=0, stdout="ok", stderr="")
        with mock.patch("cardano_cli.CARDANO_CLI", str(fake_exe)), \
                mock.patch("subprocess.run", return_value=completed):
            result = cardano_cli.run_cli_with_files(["sign"], output_files=["tx.signed"])

        assert result["success"] is True
        assert result["files"]["tx.signed"] == '{"type":"Tx"}'

    def test_missing_output_file_not_included(self, workspace):
        fake_exe = workspace / "cardano-cli.exe"
        fake_exe.write_text("fake")
        completed = subprocess.CompletedProcess(args=[], returncode=0, stdout="ok", stderr="")
        with mock.patch("cardano_cli.CARDANO_CLI", str(fake_exe)), \
                mock.patch("subprocess.run", return_value=completed):
            result = cardano_cli.run_cli_with_files(["sign"], output_files=["khong-ton-tai.x"])
        assert result["files"] == {}

    def test_files_empty_on_failure(self, workspace):
        fake_exe = workspace / "cardano-cli.exe"
        fake_exe.write_text("fake")
        completed = subprocess.CompletedProcess(args=[], returncode=1, stdout="", stderr="err")
        with mock.patch("cardano_cli.CARDANO_CLI", str(fake_exe)), \
                mock.patch("subprocess.run", return_value=completed):
            result = cardano_cli.run_cli_with_files(["sign"], output_files=["tx.signed"])
        assert result["files"] == {}
