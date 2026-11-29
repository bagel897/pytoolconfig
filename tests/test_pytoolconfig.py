import os
import sys
from argparse import ArgumentParser
from dataclasses import dataclass, fields
from typing import Optional, Tuple

import pytest

from pytoolconfig import PyToolConfig, UniversalKey, field
from pytoolconfig.sources import IniConfig, SetupConfig
from pytoolconfig.universal_config import UniversalConfig


@dataclass
class SimpleModel:
    formatter: str = "NOT THIS"


@dataclass
class EmptyModel:
    pass


@dataclass
class SubTool:
    foo: str = field(description="foobar", default="lo")


@dataclass
class NestedModel:
    subtool: SubTool = field(default_factory=lambda: SubTool())
    foo_other: str = field(description="w", default="no", command_line=("--foo", "-f"))

    target: Tuple[int, int] = field(
        description="Minimum python version",
        default=(3, 1),
        universal_config=UniversalKey.min_py_version,
    )


def test_simple(cwd):
    config = PyToolConfig("pytoolconfig", cwd, SimpleModel)
    result = config.parse()
    assert result.formatter == "black"


def test_invalid_key(cwd):
    config = PyToolConfig("pytoolconfig", cwd, EmptyModel)
    result = config.parse()
    with pytest.raises(AttributeError):
        assert result.formatter


def test_nested(cwd):
    config = PyToolConfig(
        "bogus",
        cwd,
        NestedModel,
        custom_sources=[IniConfig(cwd, "test_config.ini", "bogus")],
    )
    result = config.parse()
    assert result.subtool.foo == "barr"
    config = PyToolConfig(
        "bogus",
        cwd,
        NestedModel,
    )
    result = config.parse()
    # Default argument
    assert result.subtool.foo == "lo"
    assert result.target == (3, 7)


def test_cli(cwd):
    config = PyToolConfig("bogus", cwd, NestedModel, arg_parser=ArgumentParser())
    result = config.parse()
    assert result.subtool.foo == "lo"
    result = config.parse(["--foo", "bar"])
    assert result.foo_other == "bar"


@dataclass
class BoolModel:
    verbose: bool = field(default=False, command_line=("--verbose",))


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("true", True),
        ("on", True),
        ("1", True),
        ("False", False),
        ("no", False),
        ("0", False),
    ],
)
def test_cli_bool(cwd, value, expected):
    config = PyToolConfig("bogus", cwd, BoolModel, arg_parser=ArgumentParser())
    assert config.parse(["--verbose", value]).verbose is expected


def test_cli_bool_invalid(cwd):
    config = PyToolConfig("bogus", cwd, BoolModel, arg_parser=ArgumentParser())
    with pytest.raises(SystemExit):
        config.parse(["--verbose", "maybe"])


@dataclass
class TypedModel:
    flag: bool = True
    count: int = 0
    ratio: float = 0.0
    limit: Optional[int] = None


@pytest.mark.parametrize("fall_through", [False, True])
def test_ini_types(tmp_path, fall_through):
    (tmp_path / "setup.cfg").write_text(
        "[typed]\nflag = false\ncount = 3\nratio = 0.5\nlimit = 10\n",
    )
    config = PyToolConfig(
        "typed",
        tmp_path,
        TypedModel,
        custom_sources=[SetupConfig(tmp_path, "typed")],
        fall_through=fall_through,
    )
    assert config.parse() == TypedModel(flag=False, count=3, ratio=0.5, limit=10)


def test_ini_invalid(tmp_path):
    (tmp_path / "setup.cfg").write_text("[typed]\ncount = many\n")
    config = PyToolConfig(
        "typed",
        tmp_path,
        TypedModel,
        custom_sources=[SetupConfig(tmp_path, "typed")],
    )
    with pytest.warns(UserWarning, match="not a valid int for count"):
        result = config.parse()
    assert result.count == 0


@dataclass
class UniversalCliModel:
    line_length: int = field(
        default=80,
        command_line=("--line-length",),
        universal_config=UniversalKey.max_line_length,
    )


def test_universal_cli_precedence(tmp_path):
    (tmp_path / "pyproject.toml").write_text(
        "[tool.pytoolconfig]\nmax_line_length = 100\n",
    )
    config = PyToolConfig(
        "universal",
        tmp_path,
        UniversalCliModel,
        arg_parser=ArgumentParser(),
    )
    default, override = 100, 120
    assert config.parse().line_length == default
    assert config.parse(["--line-length", str(override)]).line_length == override


def test_empty_table(cwd, tmp_path):
    (tmp_path / "pyproject.toml").write_text("[tool.bogus]\n")
    config = PyToolConfig(
        "bogus",
        tmp_path,
        NestedModel,
        custom_sources=[IniConfig(cwd, "test_config.ini", "bogus")],
    )
    assert config.parse() == NestedModel()


def test_global(cwd):
    if sys.platform != "linux":
        pytest.skip()
    os.environ["XDG_CONFIG_HOME"] = cwd.as_posix()
    config = PyToolConfig("bogus", cwd, NestedModel, global_config=True)
    result = config.parse()
    assert result.subtool.foo == "ajf"


def test_fall_through(cwd):
    config = PyToolConfig(
        "fall_through",
        cwd,
        NestedModel,
        custom_sources=[IniConfig(cwd, "test_config.ini", "bogus")],
        fall_through=True,
    )
    result = config.parse()
    assert result.subtool.foo == "barr"
    assert result.foo_other == "ba"


def test_universal_key():
    assert [field.name for field in fields(UniversalConfig)] == list(
        UniversalKey.__members__,
    )
