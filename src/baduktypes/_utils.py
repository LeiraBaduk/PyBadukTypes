from enum import Enum
from typing import TypeVar

E = TypeVar("E", bound=Enum)


def enum_get_values(
    enum_type: type[E],
    value: object,
    default: E | None = None,
) -> E | None:
    """
    Retrieve an enum member by value or alias.

    Parameters
    ----------
    enum_type : type[E]
        The enum class to search.
    value : object
        The value of the enum member.
    default : E | None, optional
        The value to return if no member with the given value exists.

    Returns
    -------
    E | None
        The matching enum member, or ``default`` if the member is not found.
    """
    try:
        return enum_type(value)
    except ValueError:
        return default


def parse_number(value: str) -> int | float:
    """
    Parse a string into an int or float.

    Parameters
    ----------
    value : str
        The string representation of the number.

    Returns
    -------
    int | float
        An integer if the string represents an integer, otherwise a float.

    Raises
    ------
    TypeError
        If value is not a string.
    ValueError
        If the string is not a valid number.
    """
    if not isinstance(value, str):
        raise TypeError("value must be a string")
    try:
        return int(value)
    except ValueError:
        return float(value)
