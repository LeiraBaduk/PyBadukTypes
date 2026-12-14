from enum import Enum, auto, global_enum, unique
from typing import Self


type ScoreType = int | float | None


class _AliasedEnum(Enum):
    """
    Base class of the enums of the package. It is not part of the public API.

    The value of a member is its name in ``casefold`` form, which is what
    ``auto()`` produces. A member may also declare aliases after the value::

        BLACK = auto(), "b"
        RESIGN = auto(), "r", "resignation"

    The first alias is the *symbol* of the member. A member without aliases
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
        folded = tuple(alias.casefold() for alias in aliases)
        self._symbol = folded[0] if folded else value.casefold()
        for alias in folded:
            self._add_value_alias_(alias)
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
@unique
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
@unique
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


@unique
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
    DRAW = auto(), "0", "jigo"
    VOID = auto(), auto(), "no result", "no_result", "no-result", "noresult"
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


# Name aliases. They are added after the class is created, so ``unique``
# only sees the declared members. ``global_enum`` goes last to export them.
ResultType.DRAW._add_alias_("JIGO")
ResultType.VOID._add_alias_("NO_RESULT")
global_enum(ResultType)
