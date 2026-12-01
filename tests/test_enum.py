from dataclasses import dataclass
from enum import Enum

import pytest

from pytoolconfig.pytoolconfig import PyToolConfig


class Demo(Enum):
    DISABLED = False
    ENABLED = True
    ALT = "alternate"


@dataclass
class EnumModel:
    option1: Demo = Demo.DISABLED
    option2: Demo = Demo.DISABLED
    option3: Demo = Demo.DISABLED


@pytest.mark.parametrize("fall_through", [False, True])
def test_simple(cwd, fall_through):
    config = PyToolConfig("pytoolconfig2", cwd, EnumModel, fall_through=fall_through)
    result = config.parse()
    assert result.option1 == Demo.DISABLED
    assert result.option2 == Demo.ENABLED
    assert result.option3 == Demo.ALT


@pytest.mark.parametrize("fall_through", [False, True])
def test_invalid(tmp_path, fall_through):
    (tmp_path / "pyproject.toml").write_text('[tool.enum]\noption1 = "bogus"\n')
    config = PyToolConfig("enum", tmp_path, EnumModel, fall_through=fall_through)
    with pytest.warns(UserWarning, match="not a valid option for option1"):
        result = config.parse()
    assert result.option1 == Demo.DISABLED
