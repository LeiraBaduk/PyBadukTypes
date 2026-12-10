from enum import Enum, StrEnum
from typing import TypeVar

E = TypeVar("E", bound=Enum)


def enum_get(
    enum_type: type[E],
    key: str,
    default: E | None = None,
) -> E | None:
    """
    Retrieve an enum member by name.

    Parameters
    ----------
    enum_type : type[E]
        The enum class to search.
    key : str
        The name of the enum member.
    default : E | None, optional
        The value to return if no member with the given name exists.

    Returns
    -------
    E | None
        The matching enum member, or ``default`` if the member is not found.
    """
    return enum_type.__members__.get(key, default)


def enum_get_values(
    enum_type: type[E],
    value: object,
    default: E | None = None,
) -> E | None:
    """
    Retrieve an enum member by value.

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



S = TypeVar("S", bound=StrEnum)

def case_insensitive_strenum_lookup(
    enum_type: type[S],
    value: str,
    default: S | None = None,
) -> S | None:
    """
    Retrieve a ``StrEnum`` member using a case-insensitive lookup.

    The lookup is performed in two stages:

    1. The input is converted to uppercase and matched against member names.
    2. If no match is found, the input is converted to lowercase and matched
       against member values.

    This function is intended for ``StrEnum`` classes that follow the
    convention of using uppercase member names and lowercase string values.

    Parameters
    ----------
    enum_type : type[S]
        The ``StrEnum`` class to search.
    value : str
        The text to resolve to an enum member.
    default : S | None, optional
        The value to return if no matching member is found.

    Returns
    -------
    S | None
        The matching enum member, or ``default`` if no match is found.

    Examples
    --------
    >>> case_insensitive_strenum_lookup(PlayerColor, "BLACK")
    <PlayerColor.BLACK: 'black'>

    >>> case_insensitive_strenum_lookup(PlayerColor, "black")
    <PlayerColor.BLACK: 'black'>

    >>> case_insensitive_strenum_lookup(PlayerColor, "BlAcK")
    <PlayerColor.BLACK: 'black'>
    """
    result = enum_get(enum_type, value.upper())
    if result is not None:
        return result

    result = enum_get_values(enum_type, value.lower())
    if result is not None:
        return result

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
