from enum import StrEnum, auto
from typing import Self


type ScoreType = int | float | None


class Grade(StrEnum):
    KYU = auto()
    DAN = auto()
    PRO = auto()

    @property
    def symbol(self) -> str:
        return self.value[0]


class PlayerColor(StrEnum):
    """
    Player colors used in Go.

    The enum value corresponds to the SGF FF[4] color token:

    - ``PlayerColor.BLACK.value == "b"``
    - ``PlayerColor.WHITE.value == "w"``

    Attributes
    ----------
    full_name : str
        Human-readable name of the color.
    order : int
        Canonical ordering index. Black is always 0 and White is
        always 1.
    """
    
    # instance variable annotations
    _full_name: str
    _order: int

    BLACK = "b", auto(), 0
    WHITE = "w", auto(), 1

    def __new__(cls, value: str, full_name: str, order: int) -> Self:
        
        obj = str.__new__(cls, value)
        obj._value_ = value
        
        # custom attributes
        obj._full_name = full_name
        obj._order = order
        
        return obj
    
    @property
    def full_name(self) -> str:
        return self._full_name
    
    @property
    def order(self) -> int:
        return self._order


class ResultType(StrEnum):
    """
    Enumeration of game result categories.

    Each member stores both its SGF FF[4] representation and
    a human-readable name.

    Notes
    -----
    ``SCORE`` is an internal result category used to represent wins by
    points. It does not correspond to a standalone SGF result token.

    ``UNKNOWN`` may represent either a completely unknown result
    (``?``) or an unspecified win (e.g. ``B+`` or ``W+``), depending on
    the presence of a winner.
    """
    
    _full_name: str  # instance variable annotation

    SCORE = "{score:g}", auto()
    RESIGN = "r", auto()
    TIME = "t", auto()
    FORFEIT = "f", auto()
    DRAW = "0", auto()
    VOID = "void", auto()
    UNKNOWN = "?", auto()

    def __new__(cls, value: str, full_name: str) -> Self:
        obj = str.__new__(cls, value)
        obj._value_ = value          # standard enum value
        obj._full_name = full_name   # custom attribute
        return obj
    
    @property
    def full_name(self) -> str:
        return self._full_name
    
    def sgf_format(self, score: ScoreType = None) -> str:
        """
        Format a score margin for SGF serialization.

        Parameters
        ----------
        score : int | float
            Score margin to format.

        Returns
        -------
        str
            Compact string representation of the score suitable for SGF
            output.
        """
        return self.value.format(score=score)

