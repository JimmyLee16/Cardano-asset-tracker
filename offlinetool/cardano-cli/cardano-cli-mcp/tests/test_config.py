"""Tests cho config.py — network args, path resolution."""

import os
from pathlib import Path

import config


class TestNetworkArgs:
    def test_mainnet(self):
        assert config.get_network_args("mainnet") == ["--mainnet"]

    def test_testnet_includes_magic(self):
        args = config.get_network_args("testnet")
        assert args[0] == "--testnet-magic"
        assert args[1] == str(config.DEFAULT_TESTNET_MAGIC)

    def test_default_is_mainnet_in_tests(self):
        # conftest set CARDANO_NETWORK=mainnet
        assert config.get_network_args() == ["--mainnet"]


class TestResolvePath:
    def test_relative_goes_to_workspace(self):
        p = config.resolve_path("tx.signed")
        assert p.parent == config.WORKSPACE_DIR
        assert p.name == "tx.signed"

    def test_absolute_kept_as_is(self):
        abs_path = os.path.abspath(os.sep + "somewhere" + os.sep + "x.vkey")
        assert config.resolve_path(abs_path) == Path(abs_path)

    def test_workspace_auto_created(self):
        ws = config.ensure_workspace()
        assert ws.exists()
        assert ws.is_dir()
