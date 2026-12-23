"""pytest fixtures — đặt workspace tạm TRƯỚC khi import server."""

import os
import sys
import tempfile
from pathlib import Path

import pytest

# Phải set TRƯỚC khi import server/config vì module đọc env lúc import
_TEST_WORKSPACE = tempfile.mkdtemp(prefix="mcp-test-workspace-")
os.environ["CARDANO_WORKSPACE"] = _TEST_WORKSPACE
os.environ["CARDANO_CLI_PATH"] = str(Path(_TEST_WORKSPACE) / "cardano-cli.exe")
os.environ["CARDANO_NETWORK"] = "mainnet"

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


@pytest.fixture()
def workspace() -> Path:
    """Workspace dir đang được config dùng."""
    return Path(_TEST_WORKSPACE)
