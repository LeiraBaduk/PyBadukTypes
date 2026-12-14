from enum import Enum, auto, global_enum
from typing import Self


type ScoreType = int | float | None


class _AliasName(str):
    """
    Marks an alias of a member that is also a member name.

    ``DRAW = auto(), "0", _AliasName("JIGO")`` makes ``ResultType.JIGO`` the
    same member as ``ResultType.DRAW``. The lower-case form of the name
    (``"jigo"``) is also a value alias.
    """

    __slots__ = ()


def _unique[E: Enum](enum_class: type[E]) -> type[E]:
    """
    Like ``enum.unique``, but the name aliases declared with ``_AliasName``
    are allowed. Any other repeated value is an error.
    """
    duplicates = [
        f"{name} -> {member.name}"
        for name, member in enum_class.__members__.items()
        if name != member.name and name not in member._name_aliases
    ]
    if duplicates:
        raise ValueError(
            f"duplicate values found in {enum_class!r}: "
            + ", ".join(duplicates)
        )
    return enum_class

class _AliasedEnum(Enum):
    """
    Base class of the enums of the package. It is not part of the public API.

    The value of a member is its name in ``casefold`` form, which is what
    ``auto()`` produces. A member may also declare aliases after the value::

        BLACK = auto(), "b"
        RESIGN = auto(), "r", "resignation"

    The first alias that is plain text is the *symbol* of the member. A member without aliases
    uses its value as symbol.

    The enum constructor finds a member by its value or by any alias, and it
    ignores case: ``PlayerColor("B")`` is ``PlayerColor.BLACK``.
    """

    @staticmethod
    def _generate_next_value_(name, start, count, last_values):
        return name.casefold()

    def __new__(cls, value: str, *aliases: str):
        obj = object.__new__(cls)
        obj._value_ = value.casefold()
        return obj

    def __init__(self, value: str, *aliases: str) -> None:
        names = tuple(a for a in aliases if isinstance(a, _AliasName))
        texts = tuple(a for a in aliases if not isinstance(a, _AliasName))

        self._name_aliases = tuple(str(name) for name in names)
        self._symbol = (
            texts[0].casefold() if texts else value.casefold()
        )

        for name in names:
            self._add_alias_(str(name))
        for alias in (*texts, *names):
            self._add_value_alias_(alias.casefold())
    @property
    def symbol(self) -> str:
        """Short form of the member: its first alias, or its value."""
        return self._symbol

    @classmethod
    def _missing_(cls, value: object):
        # The lookup of ``Enum`` already knows the values and the aliases.
        # Only the case needs to be handled, so look again with ``casefold``.
        if isinstance(value, str):
            folded = value.casefold()
            if folded != value:
                try:
                    return cls(folded)
                except ValueError:
                    pass
        return None

    @classmethod
    def from_symbol(cls, text: str) -> Self:
        """
        Return the member whose symbol is ``text``, ignoring case.

        Raises
        ------
        ValueError
            If no member has that symbol.
        """
        if isinstance(text, str):
            key = text.casefold()
            for member in cls:
                if member.symbol == key:
                    return member
        raise ValueError(f"{text!r} is not a valid {cls.__name__} symbol")


@global_enum
@_unique
class Grade(_AliasedEnum):
    """
    Grade of a rank.

    - ``Grade.KYU`` has the symbol ``"k"``.
    - ``Grade.DAN`` has the symbol ``"d"``.
    - ``Grade.PRO`` has the symbol ``"p"``.

    ``Grade("K")``, ``Grade("kyu")`` and ``Grade("Kyu")`` return
    ``Grade.KYU``.
    """

    KYU = auto(), "k"
    DAN = auto(), "d"
    PRO = auto(), "p"


@global_enum
@_unique
class PlayerColor(_AliasedEnum):
    """
    Player colors used in Go.

    The symbol corresponds to the SGF FF[4] color token, in lower case:

    - ``PlayerColor.BLACK.symbol == "b"``
    - ``PlayerColor.WHITE.symbol == "w"``

    ``PlayerColor("B")`` and ``PlayerColor("black")`` return
    ``PlayerColor.BLACK``.
    """

    BLACK = auto(), "b"
    WHITE = auto(), "w"


@global_enum
@_unique
class ResultType(_AliasedEnum):
    """
    Enumeration of game result categories.

    The symbol of a member is its SGF FF[4] token, in lower case. A member
    without aliases (``SCORE``) uses its value. ``VOID`` repeats its value
    as symbol so that it can have more aliases.

    `ResultType.JIGO` is `DRAW` and `ResultType.NO_RESULT` is `VOID`.
    `VOID` is also called `no result`, `no-result` or `noresult`.

    Notes
    -----
    ``SCORE`` is an internal result category used to represent wins by
    points. It does not correspond to a standalone SGF result token.

    ``UNKNOWN`` may represent either a completely unknown result
    (``?``) or an unspecified win (e.g. ``B+`` or ``W+``), depending on
    the presence of a winner.
    """

    SCORE = auto()
    RESIGN = auto(), "r"
    TIME = auto(), "t"
    FORFEIT = auto(), "f"
    DRAW = auto(), "0", _AliasName("JIGO")
    VOID = (
        auto(), auto(), "no result", "no-result", "noresult",
        _AliasName("NO_RESULT"),
    )
    UNKNOWN = auto(), "?"

    def sgf_format(self, score: ScoreType = None) -> str:
        """
        Format the result category for SGF serialization.

        Parameters
        ----------
        score : int | float | None
            Score margin. ``SCORE`` requires it. The other members
            ignore it.

        Returns
        -------
        str
            The score margin for ``SCORE``. For the other members, the
            symbol in title case (``R``, ``T``, ``F``, ``0``, ``Void``,
            ``?``).

        Raises
        ------
        ValueError
            If ``self`` is ``SCORE`` and ``score`` is ``None``.
        """
        if self is ResultType.SCORE:
            if score is None:
                raise ValueError("SCORE requires a score value")
            return f"{score:g}"
        return self.symbol.title()