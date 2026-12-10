from dataclasses import dataclass, replace
from math import inf, isinf, isnan, nan
from numbers import Real
from typing import Literal, Self, overload

from .abc import RankABC
from .enums import Grade
from .exceptions import InvalidRankError, RankTypeError

__all__ = ["RankScale", "Rank"]


@dataclass(frozen=True, slots=True, order=True)
class RankScale:
    """Rank represented on a totally ordered scale.
    Pro ranks are ordered above non-pro ranks."""

    pro_rank: bool = False
    number: Real = nan  # Represents unknown rank

    def __post_init__(self):
        if self.pro_rank and isinf(self.number):
            raise InvalidRankError("Ranks in the pro scale do not admit infinite values")
        if not self.pro_rank and self.number == inf:
            raise InvalidRankError("Ranks in the dan scale do not admit a value of +inf")

    def __add__(self, value: Real) -> Self:
        return replace(self, number=self.number + value)
    
    @overload
    def __sub__(self, value: Real) -> Self: ...
    @overload
    def __sub__(self, value: Self) -> Real: ...

    def __sub__(self, value: Real | Self) -> Self | Real:
        if isinstance(value, RankScale):
            if self.pro_rank != value.pro_rank:
                return nan
            return self.number - value.number

        return replace(self, number=self.number - value)


@dataclass(frozen=True, slots=True, init=False)
class Rank(RankABC):
    """
    A Go rank represented in both traditional and scalar forms.

    The amateur rank scale is defined by the bijection:

        f(n kyu) = - n
        f(n dan) = n - 1

    with inverse:

        x < 0   -> (- x) kyu
        x >= 0  -> (x + 1) dan

    This places amateur ranks on a contiguous ordered scale:

        3k <-> -3
        2k <-> -2
        1k <-> -1
        1d <->  0
        2d <->  1
        3d <->  2

    Professional ranks are represented separately as
    ``(pro_rank=True, n)`` and compare greater than every amateur rank.
    
    The constructor has the following specifications:
    
    Parameters
    ----------
    arg1 : str | RankScale | Real
        Primary rank representation.

        * ``str``: Parse a textual rank representation (e.g. ``"3d"``).
        * ``RankScale``: Construct directly from a scale coordinate.
        * ``Real``: Rank level when used together with ``arg2``.

    arg2 : Grade | None, default=None
        Rank grade associated with ``arg1`` when ``arg1`` is a numeric
        level. Must be omitted for all other constructor forms.

    Returns
    -------
    Self
        A rank instance representing the supplied rank.

    Raises
    ------
    RankTypeError
        If the arguments do not match one of the supported constructor
        signatures.

    Notes
    -----
    Supported signatures::

        Rank(rank_str)
        Rank(scale)
        Rank(level, grade)
    
    """

    level: Real
    grade: Grade
    scale: RankScale
    
    @overload
    def __new__(cls, rank_str: str, /) -> Self: ...

    @overload
    def __new__(cls, scale: RankScale, /) -> Self: ...

    @overload
    def __new__(cls, level: Real, grade: Grade | str, /) -> Self: ...

    def __new__(
        cls,
        arg1: str | RankScale | Real,
        arg2: Grade | str | None = None
        , /,
    ) -> Self:
        """
        Create a rank from a string, scale coordinate, or traditional
        (level, grade) representation.

        Supported signatures::

            Rank(rank_str)
            Rank(scale)
            Rank(level, grade)
        """
        if isinstance(arg1, str) and arg2 is None:
            return cls.from_str(arg1)

        if isinstance(arg1, RankScale) and arg2 is None:
            return cls.from_scale(arg1)
        
        if isinstance(arg1, Real) and isinstance(arg2, (Grade, str)):
            return cls.traditional(arg1, arg2)

        raise RankTypeError(
            "Rank expects one of the following arg patterns: "
            "(str,), (RankScale,) or (Real, Grade | str)"
        )

    def __init__(
        self,
        arg1: str | RankScale | Real,
        arg2: Grade | str | None = None
        , /,
    ) -> None:
        pass

    @staticmethod
    def _scalar_to_graded(
        pro_rank: bool,
        number: Real,
    ) -> tuple[Real, Grade]:
        """Convert scale coordinates to rank notation."""
        if pro_rank:
            return number + 1, Grade.PRO

        if number >= 0:
            return number + 1, Grade.DAN

        return -number, Grade.KYU

    @staticmethod
    def _graded_to_scalar(
        level: Real,
        grade: Grade | str,
    ) -> tuple[bool, Real]:
        """Convert rank notation to scale coordinates."""
        match grade:
            case Grade.PRO | Grade.PRO.symbol:
                return True, level - 1

            case Grade.DAN | Grade.DAN.symbol:
                return False, level - 1

            case Grade.KYU | Grade.KYU.symbol:
                return False, -level

            case _:
                raise RankTypeError(
                    "grade must be an instance of Grade or a Grade symbol"
                )

    @classmethod
    def traditional(
        cls,
        level: Real,
        grade: Grade | str,
    ) -> Self:
        """Build from traditional rank notation."""
        pro_rank, number = cls._graded_to_scalar(level, grade)

        return cls.from_scale(
            RankScale(pro_rank, number)
        )

    @classmethod
    def from_scale(cls, scale: RankScale) -> Self:
        """Build from a scale coordinate."""
        level, grade = cls._scalar_to_graded(
            scale.pro_rank,
            scale.number,
        )

        obj = object.__new__(cls)

        object.__setattr__(obj, "level", level)
        object.__setattr__(obj, "grade", grade)
        object.__setattr__(obj, "scale", scale)

        return obj

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, Rank):
            return NotImplemented
        return self.scale < other.scale

    def __le__(self, other: object) -> bool:
        if not isinstance(other, Rank):
            return NotImplemented
        return self.scale <= other.scale

    def __gt__(self, other: object) -> bool:
        if not isinstance(other, Rank):
            return NotImplemented
        return self.scale > other.scale

    def __ge__(self, other: object) -> bool:
        if not isinstance(other, Rank):
            return NotImplemented
        return self.scale >= other.scale

    def __add__(self, value: Real) -> Self:
        return type(self).from_scale(
            self.scale + value
        )

    def __sub__(self, value: Real | Self) -> Self | Real:
        if isinstance(value, Rank):
            return self.scale - value.scale

        return type(self).from_scale(
            self.scale - value
        )

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}.traditional("
            f"{self.level!r}, "
            f"Grade.{self.grade.name})"
        )

    def __str__(self) -> str:
        if isnan(self.scale.number):
            return "?p" if self.scale.pro_rank else "?"

        if self.scale.number == -inf and not self.scale.pro_rank:
            return "BC"
        
        level = f"{self.level:.2f}".rstrip("0").rstrip(".")
        return f"{level}{self.grade.value[0]}"
    

    @classmethod
    def _define_special_(
        cls,
        key: Literal["UNKNOWN", "UNKNOWN_PRO", "BEGINNER"]
    ) -> Self:
        match key:
            case "UNKNOWN":
                return cls.from_scale(
                    RankScale()
                )
            case "UNKNOWN_PRO":
                return cls.from_scale(
                    RankScale(pro_rank=True)
                )
            case "BEGINNER":
                return cls.from_scale(
                    RankScale(pro_rank=False, number=-inf)
                )
            case _:
                raise RankTypeError(
                    f'key must be one of ["UNKNOWN", "UNKNOWN_PRO", "BEGINNER"]. '
                    f"Given {key!r}."
                )
