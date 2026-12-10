import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from inspect import isabstract
from math import nan
from numbers import Real
from typing import ClassVar, Literal, Self, overload

from ._utils import case_insensitive_strenum_lookup, parse_number
from .enums import Grade, PlayerColor, ResultType, ScoreType
from .exceptions import (
    InvalidGameResultError,
    InvalidGameResultValueError,
    RankValueError,
)

__all__ = ["RankABC", "GameResultABC"]


@dataclass(frozen=True, slots=True)
class RankABC(ABC):
    """
    Abstract Base Class for immutable rank objects.

    It initializes canonical singleton instances such
    as ``SHODAN`` and ``UNKNOWN`` for each concrete subclass.
    """
    
    BEGINNER_TRADITIONAL: ClassVar[Self]
    SHODAN: ClassVar[Self]
    SHODAN_PRO: ClassVar[Self]
    UNKNOWN: ClassVar[Self]
    UNKNOWN_PRO: ClassVar[Self]
    BEGINNER: ClassVar[Self]


    def __init_subclass__(cls):
        """
        Initialize canonical rank singleton instances for
        concrete subclasses.

        Creates constants such as ``SHODAN``,
        ``UNKNOWN``, and ``BEGINNER``.
        """
        super().__init_subclass__()

        if isabstract(cls):
            return
        
        # Invariant
        cls.BEGINNER_TRADITIONAL = cls.traditional(30, Grade.KYU)
        cls.SHODAN = cls.traditional(1, Grade.DAN)
        cls.SHODAN_PRO = cls.traditional(1, Grade.PRO)
        # Implementation specific
        cls.UNKNOWN = cls._define_special_("UNKNOWN")
        cls.UNKNOWN_PRO = cls._define_special_("UNKNOWN_PRO")
        cls.BEGINNER = cls._define_special_("BEGINNER")

    @classmethod
    @abstractmethod
    def _define_special_(
        cls,
        key: Literal["UNKNOWN", "UNKNOWN_PRO", "BEGINNER"],
    ) -> Self:
        ...
    
    @classmethod
    @abstractmethod
    def traditional(
        cls,
        level: Real,
        grade: Grade,
    ) -> Self:
        ...
    
    @classmethod
    def from_str(cls, rank_str: str) -> Self:
        """
        Parse a rank string.
        
        Default implementation provided by the
        Abstract Base Class. Can be overridden by
        the subclass."""
        text = rank_str.strip().lower()

        # Special Cases
        match text:
            case "?" | "-" | "unknown" | "none" | "":
                return cls.UNKNOWN
            case "bc" | "beginner" | "k" | "kyu":
                return cls.BEGINNER
            case "shodan" | "d" | "dan":
                return cls.SHODAN
            case "shodan p" | "shodan pro" | "p" | "pro":
                return cls.SHODAN_PRO

        match = re.fullmatch(
            r"\s*(\?|[+-]?\d+(?:\.\d+)?)\s*(k|kyu|d|dan|p|pro)\s*",
            text,
        )

        if match is None:
            raise RankValueError(f"Invalid rank string: {rank_str!r}")

        level_str = match.group(1)
        suffix = match.group(2).lower()

        level = (
            nan
            if level_str == "?"
            else int(level_str)
            if "." not in level_str
            else float(level_str)
        )

        grade = {
            "k": Grade.KYU,
            "kyu": Grade.KYU,
            "d": Grade.DAN,
            "dan": Grade.DAN,
            "p": Grade.PRO,
            "pro": Grade.PRO,
        }[suffix]

        return cls.traditional(level, grade)
    

    @abstractmethod
    def __lt__(self, other: object) -> bool: ...
    
    @abstractmethod
    def __le__(self, other: object) -> bool: ...
    
    @abstractmethod
    def __gt__(self, other: object) -> bool: ...

    @abstractmethod
    def __ge__(self, other: object) -> bool: ...
    
    @abstractmethod
    def __add__(self, value: Real) -> Self: ...
    
    @overload
    def __sub__(self, value: Real) -> Self: ...
    @overload
    def __sub__(self, value: Self) -> Real: ...
    @abstractmethod
    def __sub__(self, value: Real | Self) -> Self | Real: ...


@dataclass(frozen=True, slots=True)
class GameResultABC(ABC):
    """
    Abstract Base Class for immutable game result objects.

    It initializes canonical singleton instances such
    as ``DRAW`` and ``VOID`` for each concrete subclass.
    """

    DRAW : ClassVar[Self]
    JIGO : ClassVar[Self]
    VOID : ClassVar[Self]
    NO_RESULT : ClassVar[Self]
    UNKNOWN: ClassVar[Self]

    def __init_subclass__(cls):
        """
        Initialize a concrete game result subclass.

        This method creates canonical singleton instances such as
        ``DRAW``, ``VOID``, and ``UNKNOWN`` for newly created
        concrete subclasses.
        """
        super().__init_subclass__()

        if isabstract(cls):
            return

        cls.DRAW = cls.from_sgf_spec(ResultType.DRAW)
        cls.JIGO = cls.DRAW
        cls.VOID = cls.from_sgf_spec(ResultType.VOID)
        cls.NO_RESULT = cls.VOID
        cls.UNKNOWN = cls.from_sgf_spec(ResultType.UNKNOWN)
    

    @overload
    @classmethod
    def from_sgf_spec(
        cls,
        spec: PlayerColor | str,
        *,
        plus: ScoreType | ResultType | None = None,
    ) -> Self: ...

    @overload
    @classmethod
    def from_sgf_spec(
        cls,
        spec: ResultType | str,
    ) -> Self: ...

    @classmethod
    @abstractmethod
    def from_sgf_spec(
        cls: type[Self],
        spec: str | PlayerColor | ResultType,
        /,
        *,
        plus: ScoreType | ResultType | str | None = None,
    ) -> Self:
        ...
    
    
    @classmethod
    def from_string(cls, sgf_string: str) -> Self:
        """
        Parse a result string. All SGF FF[4] formats are properly parsed.
        Other implementation specific strings are also allowed:
        
        - ``""`` is parsed to an ``UNKNOWN`` result
        - ``"BLACK"`` and ``"WHITE"`` are allowed aliases
          for ``"B"`` and ``"W"``
        - ``"B+?"`` and ``"W+?"`` are allowed aliases
          for ``"B+"`` and ``"W+"``

        This is the default implementation provided by the
        Abstract Base Class. It can be overridden by the subclasses.

        Parameters
        ----------
        sgf_string : str
            SGF result string, such as ``"B+R"``, ``"W+3.5"``,
            ``"0"``, ``"VOID"``, or ``"?"``.

        Returns
        -------
        Self
            Parsed game result.

        Raises
        ------
        InvalidGameResultValueError
            If the string cannot be parsed or does not represent a valid
            game result.

        Notes
        -----
        Parsing is case-insensitive and ignores leading and trailing
        whitespace.
        """
        spec_str, sep , plus_str = sgf_string.partition("+")
        
        spec_str = spec_str.strip()
        plus_str = plus_str.strip()

        # Special case:
        if spec_str == sep == plus_str == "":
            return cls.UNKNOWN


        spec : PlayerColor | ResultType | None
        plus_spec : ResultType | ScoreType | None

        spec = (
            case_insensitive_strenum_lookup(
                PlayerColor, spec_str)
            or case_insensitive_strenum_lookup(
                ResultType, spec_str)
        )

        if spec is None:
            raise InvalidGameResultValueError (
                "Invalid game result string. "
                f"Cannot convert {spec_str!r} to PlayerColor | ResultType"
            )
        
        plus_spec = case_insensitive_strenum_lookup(
            ResultType,
            plus_str,
        )
        if plus_spec is None:
            try:
                plus_spec = parse_number(plus_str) if plus_str else None
            except (ValueError, TypeError) as exc:
                raise InvalidGameResultValueError (
                    "Invalid game result string. "
                    f"Cannot convert {plus_str!r} to int | float | ResultType"
                ) from exc
        
        try:
            return cls.from_sgf_spec(spec, plus=plus_spec)
        except InvalidGameResultError as exc:
            raise InvalidGameResultValueError (
                str(exc)
            ) from exc
