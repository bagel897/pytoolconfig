from __future__ import annotations

from argparse import ArgumentParser
from dataclasses import dataclass
from enum import Enum

from pytoolconfig import PyToolConfig, field
from pytoolconfig.documentation import _generate_table


class Mode(Enum):
    FAST = "fast"
    SLOW = "slow"


@dataclass
class SubTool:
    x: int = 1


@dataclass
class PostponedModel:
    mode: Mode = Mode.SLOW
    subtool: SubTool = field(default_factory=SubTool)
    n: int = field(1, command_line=("--n",))


def _write_config(tmp_path) -> None:
    (tmp_path / "pyproject.toml").write_text(
        '[tool.postponed]\nmode = "fast"\n[tool.postponed.subtool]\nx = 5\n',
    )


def test_subtable_and_enum(tmp_path):
    _write_config(tmp_path)
    result = PyToolConfig("postponed", tmp_path, PostponedModel).parse()
    assert result.mode is Mode.FAST
    assert result.subtool == SubTool(x=5)


def test_fall_through(tmp_path):
    _write_config(tmp_path)
    config = PyToolConfig("postponed", tmp_path, PostponedModel, fall_through=True)
    result = config.parse()
    assert result.mode is Mode.FAST
    assert result.subtool == SubTool(x=5)


def test_cli(tmp_path):
    config = PyToolConfig(
        "postponed",
        tmp_path,
        PostponedModel,
        arg_parser=ArgumentParser(),
    )
    n = 7
    assert config.parse(["--n", str(n)]).n == n


def test_documentation():
    lines = "\n".join(_generate_table(PostponedModel))
    assert "subtool" not in lines
    assert "Mode" in lines
