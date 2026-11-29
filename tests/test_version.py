import importlib
import importlib.metadata
from typing import NoReturn

import pytoolconfig._version


def test_installed_version(monkeypatch):
    monkeypatch.setattr(importlib.metadata, "version", lambda _: "1.2.3")
    assert importlib.reload(pytoolconfig._version).version == "1.2.3"


def test_source_checkout(monkeypatch):
    def not_installed(name: str) -> NoReturn:
        raise importlib.metadata.PackageNotFoundError(name)

    monkeypatch.setattr(importlib.metadata, "version", not_installed)
    assert isinstance(importlib.reload(pytoolconfig._version).version, str)
