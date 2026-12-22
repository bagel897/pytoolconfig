import io
from dataclasses import dataclass
from typing import List, Optional, Tuple

import docutils.core
import docutils.nodes

from pytoolconfig import UniversalKey, field
from pytoolconfig.documentation import _generate_table, _type_to_str


@dataclass
class SubTool:
    foo: str = field(description="foobar", default="lo")


@dataclass
class NestedModel:
    subtool: SubTool = field(default_factory=lambda: SubTool())
    foo_other: Optional[str] = field(
        description="Tool One",
        default="no",
        command_line=("--foo", "-f"),
    )
    min_py_ver: Tuple[int, int] = field(
        default=None,
        description="sauf",
        universal_config=UniversalKey.min_py_version,
    )

    test_truth: bool = False


def test_type_to_str():
    assert _type_to_str(bool) == "bool"
    assert _type_to_str(int) == "int"
    assert _type_to_str(Tuple[int, int]) == "Tuple[int, int]"


def test_documentation():
    lines = list(_generate_table(NestedModel))
    assert "description" in lines[1]
    assert "foo_other" in lines[3]
    assert "Tool One" in lines[3]
    assert "no" in lines[3]
    assert "str" in lines[3]
    assert "bool" in lines[6]


@dataclass
class AsteriskDefaultModel:
    python_files: List[str] = field(default_factory=lambda: ["*.py"])
    ignored_resources: List[str] = field(default_factory=lambda: ["*.pyc", "*~"])
    empty_text: str = ""
    double_backticks: str = "a `` b"
    only_backtick: str = "`"
    optional_value: Optional[str] = None
    enabled: bool = False


def test_rst_default_special_characters():
    rst = "\n".join(_generate_table(AsteriskDefaultModel))
    warnings = io.StringIO()
    doctree = docutils.core.publish_doctree(
        rst,
        settings_overrides={"warning_stream": warnings},
    )
    assert warnings.getvalue() == ""
    assert not list(doctree.findall(docutils.nodes.emphasis))
    assert not list(doctree.findall(docutils.nodes.reference))
    assert not list(doctree.findall(docutils.nodes.system_message))
    literals = [node.astext() for node in doctree.findall(docutils.nodes.literal)]
    assert "['*.py']" in literals
    assert "['*.pyc', '*~']" in literals
    assert "False" in literals
    rendered = doctree.astext()
    assert "a `` b" in rendered
    assert "`" in rendered
