import socket
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))


class NetworkBlocked(RuntimeError):
    pass


@pytest.fixture(autouse=True, scope="session")
def _block_network():
    """Unit tests must never touch the network; fail loudly if anything tries."""

    def guard(*args, **kwargs):
        raise NetworkBlocked("network access is disabled during tests")

    original_connect, original_getaddrinfo = socket.socket.connect, socket.getaddrinfo
    socket.socket.connect = guard
    socket.getaddrinfo = guard
    try:
        yield
    finally:
        socket.socket.connect, socket.getaddrinfo = original_connect, original_getaddrinfo
