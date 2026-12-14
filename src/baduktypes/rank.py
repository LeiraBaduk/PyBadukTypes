from dataclasses import dataclass, replace
from functools import cache
from math import inf, isinf, isnan, nan
from numbers import Real
from typing import Self, overload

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


@dataclass(frozen=True, slots=True, init=False, eq=False, repr=False)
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

    Special ranks:

    - ``Rank.unknown()`` and ``Rank.unknown_pro()`` have a ``nan`` scale
      number, so their level is ``nan``. ``Rank`` overrides the equality of
      ``RankABC``: two unknown ranks of the same scale are equal and have
      the same hash, however they were built (``"?"``, ``"?k"``, ``"?d"``
      are the unknown amateur rank, ``"?p"`` the unknown pro rank). Ordering
      with an unknown rank is not meaningful: sort with ``Rank.sorting_key``
      (see issue #14).
    - ``Rank.beginner()`` has a scale number of ``-inf`` (level ``inf`` kyu).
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
        try:
            grade = Grade(grade)
        except ValueError:
            raise RankTypeError(
                "grade must be an instance of Grade or a Grade symbol"
            ) from None

        match grade:
            case Grade.PRO:
                return True, level - 1

            case Grade.DAN:
                return False, level - 1

            case Grade.KYU:
                return False, -level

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

    @classmethod
    @cache
    def unknown(cls) -> Self:
        """Return the unknown amateur rank (``nan`` scale number)."""
        return cls.from_scale(RankScale())

    @classmethod
    @cache
    def unknown_pro(cls) -> Self:
        """Return the unknown professional rank (``nan`` scale number)."""
        return cls.from_scale(RankScale(pro_rank=True))

    @classmethod
    @cache
    def beginner(cls) -> Self:
        """Return the beginner rank (scale number ``-inf``)."""
        return cls.from_scale(RankScale(pro_rank=False, number=-inf))

    @property
    def is_unknown(self) -> bool:
        return isnan(self.scale.number)

    @staticmethod
    def sorting_key(rank: "Rank") -> tuple[bool, bool, Real]:
        """Key function for ``sorted``, ``min``, ``max`` and ``list.sort``.

        Ordering with an unknown rank is implementation defined. In ``Rank``
        the scale number of an unknown rank is ``nan``, so every comparison
        with it is ``False`` and ``sorted`` gives erratic results (#14). Do
        not mix unknown ranks in an ordering, or sort with this function::

            sorted(ranks, key=Rank.sorting_key)

        Unknown ranks go first, the amateur one before the pro one, followed
        by the known ranks in scale order. The returned value is opaque: use
        it only as a sort key.
        """
        unknown = rank.is_unknown
        return (
            not unknown,
            rank.scale.pro_rank,
            -inf if unknown else rank.scale.number,
        )

    def __eq__(self, other: object) -> bool:
        # The level of an unknown rank is ``nan``, which is not equal to
        # itself, so unknown ranks are compared by scale instead (#2).
        if isinstance(other, type(self)) and self.is_unknown:
            return other.is_unknown and (
                self.scale.pro_rank == other.scale.pro_rank
            )
        return super().__eq__(other)

    def __hash__(self) -> int:
        if self.is_unknown:
            return hash((True, self.scale.pro_rank))
        return super().__hash__()

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, Rank):
            return NotImplemented
        return self.scale < other.scale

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
