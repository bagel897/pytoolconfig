"""Version of pytoolconfig."""

from __future__ import annotations

from dataclasses import dataclass
from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as _metadata_version
from pathlib import Path

from pytoolconfig import PyToolConfig, UniversalKey, field


@dataclass
class Version:
    version: str = field("UNKNOWN", universal_config=UniversalKey.version)


try:
    version = _metadata_version("pytoolconfig")
except PackageNotFoundError:
    config = PyToolConfig("pytoolconfig", Path(__file__).parent, model=Version).parse()
    version = config.version
