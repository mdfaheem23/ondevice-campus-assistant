"""Proves the "nothing leaves this laptop" claim: any attempt to reach another computer fails the test."""
import socket

import pytest

from campus_rag.config import MODELS, load

LOCAL = {"localhost", "127.0.0.1", "::1", None}


@pytest.fixture
def no_internet(monkeypatch):
    """Every connection starts by looking up an address, so refuse and record all but this laptop's own."""
    tried, look_up = [], socket.getaddrinfo

    def guarded(host, *args, **kwargs):
        if host in LOCAL:
            return look_up(host, *args, **kwargs)
        tried.append(host)
        raise socket.gaierror(f"blocked: {host}")

    monkeypatch.setattr(socket, "getaddrinfo", guarded)
    return tried


def test_the_guard_works(no_internet):
    with pytest.raises(OSError):
        socket.create_connection(("example.com", 443), timeout=2)
    assert no_internet == ["example.com"]


@pytest.mark.skipif(not MODELS.exists(), reason="start the assistant once first, so the search models are downloaded")
def test_search_never_leaves_the_laptop(no_internet):
    from campus_rag.rag import RAG
    rag = RAG(load())
    try:
        assert rag.retrieve("How many credits is the degree?")
    finally:
        rag.close()
    assert no_internet == []


def test_the_language_model_is_local():
    assert load().base_url == "http://127.0.0.1:11434"
