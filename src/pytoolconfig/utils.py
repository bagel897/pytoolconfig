"""Utility functions and classes."""

from __future__ import annotations

import contextlib
import re
import sys
import types
import warnings
from configparser import ConfigParser
from dataclasses import fields, is_dataclass, replace
from enum import EnumMeta
from pathlib import Path
from typing import (
    TYPE_CHECKING,
    Any,
    Dict,
    Generator,
    Mapping,
    TypeVar,
    Union,
    get_args,
    get_origin,
    get_type_hints,
)

from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet

if sys.version_info >= (3, 10):
    from typing import TypeGuard
else:
    from typing_extensions import TypeGuard
from .types import JSON, JSON_DICT, ValidationError

if TYPE_CHECKING:
    from _typeshed import DataclassInstance


def find_config_file(
    working_directory: Path,
    filename: str,
    bases: list[str] | None = None,
) -> Path | None:
    """Find a configuration file given a working directory.

    Args:
        working_directory: Working directory to start from
        filename: Filename to look for
        bases: Bases to stop at

    Returns:
        Path of config file

    """
    if bases is None:
        bases = [".git", ".hg"]
    """Recursively find the configuration file."""
    target = working_directory / filename
    if target.exists():
        return target
    for base in bases:
        if (working_directory / base).exists():
            return None
    if working_directory == working_directory.parent:
        return None
    return find_config_file(working_directory.parent, filename, bases)


def _allowed_minor_versions(specifier: str) -> list[int]:
    """Return the python 3 minor versions allowed by the specifier.

    From 3.4 to the interpreter version or to the highest version mentioned
    in the specifier, whichever is newer.
    """
    parsed = SpecifierSet(specifier)
    mentioned = [
        int(match.group(1))
        for spec in parsed
        if (match := re.match(r"3\.(\d+)", spec.version))
    ]
    last = max([sys.version_info.minor, *mentioned])
    return [i for i in range(4, last + 1) if parsed.contains(f"3.{i}")]


def min_py_version(specifier: str) -> tuple[int, int] | None:
    """Return the minimum python 3 version.

    Starting from 3.4. None if the specifier allows no python 3 version.
    """
    allowed = _allowed_minor_versions(specifier)
    return (3, allowed[0]) if allowed else None


def max_py_version(specifier: str) -> tuple[int, int] | None:
    """Return the maximum python 3 version.

    Between 3.4 and interpreter version, unless the specifier only allows
    newer versions. None if the specifier allows no python 3 version.
    """
    allowed = _allowed_minor_versions(specifier)
    current = [i for i in allowed if i <= sys.version_info.minor]
    if current:
        return (3, current[-1])
    return (3, allowed[-1]) if allowed else None


def _str_to_bool(value: str) -> bool:
    """Convert a string to a boolean, accepting the same values as configparser."""
    try:
        return ConfigParser.BOOLEAN_STATES[value.lower()]
    except KeyError:
        message = f"invalid boolean value: {value!r}"
        raise ValueError(message) from None


def parse_dependencies(dependencies: list[str]) -> Generator[Requirement, None, None]:
    """Parse the dependencies from TOML using packaging."""
    for dependency in dependencies:
        yield Requirement(dependency)


T = TypeVar("T", bound="DataclassInstance")


def _subtables(field_types: dict[str, Any]) -> dict[str, type[Any]]:
    return {
        name: field_type
        for name, field_type in field_types.items()
        if is_dataclass(field_type)
    }


def _field_types(
    dataclass: DataclassInstance | type[DataclassInstance],
) -> dict[str, Any]:
    """Return the type of each init field, resolving postponed annotations."""
    cls = dataclass if isinstance(dataclass, type) else type(dataclass)
    try:
        hints = get_type_hints(cls)
    except (NameError, TypeError):
        hints = {}
    return {
        field.name: hints.get(field.name, field.type)
        if isinstance(field.type, str)
        else field.type
        for field in fields(dataclass)
        if field.init
    }


def _format_enum(option: Any) -> str:
    if isinstance(option, str):
        return f'"{option}"'
    return str(option)


def assert_mapping(obj: JSON) -> TypeGuard[JSON_DICT]:
    """Assert JSON is a Dictionary. Always returns True."""
    if not isinstance(obj, Dict):
        message = f"Expected a mapping, got {type(obj)}"
        raise ValidationError(message)
    return True


_UNION_TYPES = (Union, getattr(types, "UnionType", Union))


def _unwrap_optional(keytype: Any) -> Any:
    if get_origin(keytype) in _UNION_TYPES:
        args = [arg for arg in get_args(keytype) if arg is not type(None)]
        if len(args) == 1:
            return args[0]
    return keytype


def _convert_value(key_name: str, keytype: Any, value: Any) -> Any:
    """Convert a value read from a source to the type of its field.

    Raises:
        ValueError: if the value is not valid for the field.
    """
    if isinstance(keytype, EnumMeta):
        try:
            return keytype(value)
        except ValueError:
            valid = set(keytype._value2member_map_.keys())
            warnings.warn(
                f"{value} is not a valid option for {key_name}, skipping."
                f"Valid options are: {','.join(map(_format_enum, valid))}.",
                stacklevel=1,
            )
            raise
    keytype = _unwrap_optional(keytype)
    if isinstance(value, str) and keytype in (bool, int, float):
        try:
            return _str_to_bool(value) if keytype is bool else keytype(value)
        except ValueError:
            warnings.warn(
                f"{value} is not a valid {keytype.__name__} for {key_name}, skipping.",
                stacklevel=1,
            )
            raise
    return value


def _dict_to_dataclass(dataclass: type[T], dictionary: JSON_DICT) -> T:
    filtered_arg_dict: dict[str, Any] = {}
    dataclass_fields = _field_types(dataclass)
    sub_tables = _subtables(dataclass_fields)
    for key_name, value in dictionary.items():
        if key_name in sub_tables:
            sub_table = sub_tables[key_name]
            if assert_mapping(value):
                filtered_arg_dict[key_name] = _dict_to_dataclass(sub_table, value)
        elif key_name in dataclass_fields:
            with contextlib.suppress(ValueError):
                filtered_arg_dict[key_name] = _convert_value(
                    key_name,
                    dataclass_fields[key_name],
                    value,
                )
    return dataclass(**filtered_arg_dict)


def _recursive_merge(dataclass: T, dictionary: JSON_DICT) -> T:
    """Overwrite every value specified in dictionary on the dataclass."""
    filtered_arg_dict: dict[str, Any] = {}
    dataclass_fields = _field_types(dataclass)
    sub_tables = _subtables(dataclass_fields)
    for key_name, value in dictionary.items():
        if key_name in sub_tables:
            sub_table = getattr(dataclass, key_name)
            assert isinstance(value, Mapping)
            filtered_arg_dict[key_name] = _recursive_merge(sub_table, value)
        elif key_name in dataclass_fields:
            with contextlib.suppress(ValueError):
                filtered_arg_dict[key_name] = _convert_value(
                    key_name,
                    dataclass_fields[key_name],
                    value,
                )
    return replace(dataclass, **filtered_arg_dict)
