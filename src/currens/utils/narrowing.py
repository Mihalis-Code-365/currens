"""Type narrowing for values whose shape currens does not control (decoded JSON, caller rows).

`isinstance(value, dict)` narrows an `object` only to `dict[Unknown, Unknown]`; these give the
checker a usable element type instead. They check the container, not its elements: every
element is still an `object` that the caller has to check before use.
"""

from collections.abc import Mapping, Sequence
from typing import TypeIs


def is_mapping(value: object) -> TypeIs[Mapping[object, object]]:
    return isinstance(value, Mapping)


def is_list(value: object) -> TypeIs[list[object]]:
    return isinstance(value, list)


def is_sequence(value: object) -> TypeIs[Sequence[object]]:
    return isinstance(value, Sequence)


def item(value: object, key: str | int) -> object:
    """`value[key]` for a JSON object (str key) or array (int index).

    Raises `KeyError` for a missing object key, `IndexError` for an index out of range, and
    `TypeError` for any other wrong shape (an int key on an object included, where plain
    indexing would raise `KeyError`), so callers keep one `except` for every malformed
    response.
    """
    if isinstance(key, str):
        if not is_mapping(value):
            raise TypeError(
                f"expected a JSON object to read {key!r} from, got {value!r}"
            )
        return value[key]
    if not is_list(value):
        raise TypeError(f"expected a JSON array to read [{key}] from, got {value!r}")
    return value[key]
