from types import SimpleNamespace

import pytest

from pytoolconfig import utils
from pytoolconfig.utils import (
    find_config_file,
    max_py_version,
    min_py_version,
    parse_dependencies,
)


def test_find_pyproject(cwd):
    result = find_config_file(cwd.parent, "pyproject.toml", [".git"])
    assert result
    assert result == cwd.parent.parent / "pyproject.toml"


def test_parse_deps():
    deps = [
        'tomli>=2.0; python_version < "3.11"',
        "packaging>=21.3",
        'typing-extensions; python_version < "3.9"',
    ]
    assert [dep.name for dep in parse_dependencies(deps)] == [
        "tomli",
        "packaging",
        "typing-extensions",
    ]


@pytest.mark.parametrize(
    ("specifier", "minimum", "maximum"),
    [
        (">=3.7", (3, 7), (3, 14)),
        ("<3.10", (3, 4), (3, 9)),
        (">=3.8,<3.12", (3, 8), (3, 11)),
        ("==3.14.*", (3, 14), (3, 14)),
        (">=3.15", (3, 15), (3, 15)),
        (">=3.15,<3.18", (3, 15), (3, 17)),
        ("==2.7", None, None),
    ],
)
def test_py_version(monkeypatch, specifier, minimum, maximum):
    monkeypatch.setattr(
        utils,
        "sys",
        SimpleNamespace(version_info=SimpleNamespace(major=3, minor=14)),
    )
    assert min_py_version(specifier) == minimum
    assert max_py_version(specifier) == maximum
