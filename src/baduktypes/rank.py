from collections.abc import Callable
from dataclasses import dataclass, field, replace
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
        if not isinstance(self.pro_rank, bool):
            raise RankTypeError(
                f"pro_rank must be a bool, not {type(self.pro_rank).__name__}"
            )
        if isinstance(self.number, bool) or not isinstance(self.number, Real):
            raise RankTypeError(
                "number must be a real number (numbers.Real) that is not a bool, "
                f"not {type(self.number).__name__}"
            )
        if self.pro_rank and isinf(self.number):
            raise InvalidRankError("Ranks in the pro scale do not admit infinite values")
        if not self.pro_rank and self.number == inf:
            raise InvalidRankError("Ranks in the dan scale do not admit a value of +inf")

    @property
    def isnan(self) -> bool:
        """Whether ``number`` is ``nan``."""
        return isnan(self.number)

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
    
    ``Rank.from_scale`` is the canonical constructor. ``Rank(scale)`` is a
    convenience that accepts a ``RankScale`` or converts a ``str``. To build
    a rank from a level and a grade, use ``Rank.traditional(level, grade)``.

    ``scale`` is the only field of the constructor: ``level`` and ``grade``
    are derived from it. So ``dataclasses.replace(rank, scale=...)`` and
    ``copy.replace(rank, scale=...)`` work, and replacing ``level`` or
    ``grade`` raises ``TypeError``. ``pickle`` and ``copy`` are supported.
    ``copy.copy`` and ``copy.deepcopy`` return the same object, because a
    rank is immutable.

    Parameters
    ----------
    scale : RankScale | str
        * ``RankScale``: delegates to ``Rank.from_scale``.
        * ``str``: delegates to ``Rank.from_str`` (e.g. ``"3d"``). The
          parameter keeps the name ``scale`` so ``dataclasses.replace``
          can call the constructor.

    Returns
    -------
    Self
        A rank instance representing the supplied rank.

    Raises
    ------
    RankTypeError
        If ``scale`` is neither a ``RankScale`` nor a ``str``.
    RankValueError
        If ``scale`` is a ``str`` that is not a valid rank.

    Notes
    -----
    Special ranks:

    - ``Rank.unknown()`` and ``Rank.unknown_pro()`` have a ``nan`` scale
      number, so their level is ``nan``. An unknown ``Rank`` follows the
      behavior of ``nan`` strictly: it is not equal to any rank, itself
      included, and ``!=`` is true. Two unknown instances have different
      hashes, so a ``set`` does not deduplicate them. Containers check
      identity first, so the same object is still found. ``Rank.unknown()``
      and ``Rank.unknown_pro()`` are cached, and ``Rank.traditional``
      returns them for a ``nan`` level. That is an implementation detail,
      not a promise: ``pickle``, ``dataclasses.replace`` and
      ``Rank.from_scale(RankScale())`` may give another object. Use
      ``same_as`` to ask whether two ranks are the same rank, unknown ones
      included. A strict alternative is tracked in #22. Ordering
      with an unknown rank is not meaningful: sort with ``Rank.sorting_key``
      (see issue #14).
    - ``Rank.beginner()`` has a scale number of ``-inf`` (level ``inf`` kyu).

    Levels:

    ``Rank`` does not check that a level is valid for its grade. A level of
    0 or less is read on the scale and becomes the opposite grade
    (``Rank("0d")`` is 1 kyu and ``Rank("-3k")`` is 4 dan), a dan level
    between 0 and 1 becomes kyu (``Rank("0.5d")`` is 0.5 kyu), and a pro
    level below 1 is not meaningful (``Rank("0p")``). It is a known
    limitation, not supported behavior. A strict alternative that rejects
    these levels is tracked in #22 (see #3).
    """

    level: Real = field(init=False)
    grade: Grade = field(init=False)
    scale: RankScale

    def __new__(cls, scale: RankScale | str) -> Self:
        """Create a rank from a ``RankScale`` or a ``str``."""
        if isinstance(scale, RankScale):
            return cls.from_scale(scale)
        if isinstance(scale, str):
            return cls.from_str(scale)
        raise RankTypeError(
            "Rank expects a RankScale or a str, "
            f"not {type(scale).__name__}; "
            "use Rank.traditional(level, grade) for a level and a grade"
        )

    def __init__(self, scale: RankScale | str) -> None:
        pass

    def __copy__(self) -> Self:
        return self

    def __deepcopy__(self, memo: dict[int, object]) -> Self:
        return self

    def __reduce__(self) -> tuple[Callable[..., Self], tuple[object, ...]]:
        """Rebuild with ``from_scale``, or with the unknown constructors."""
        cls = type(self)
        if self.is_unknown:
            unknown = cls.unknown_pro if self.scale.pro_rank else cls.unknown
            return unknown, ()
        return cls.from_scale, (self.scale,)

    @staticmethod
    def _scalar_to_graded(scale: RankScale) -> tuple[Real, Grade]:
        """Convert a scale coordinate to rank notation."""
        number = scale.number
        if scale.pro_rank:
            return number + 1, Grade.PRO

        if number >= 0:
            return number + 1, Grade.DAN

        return -number, Grade.KYU

    @staticmethod
    def _as_grade(grade: Grade | str) -> Grade:
        """Convert a ``Grade`` or a grade symbol to a ``Grade``."""
        try:
            return Grade(grade)
        except ValueError:
            raise RankTypeError(
                "grade must be an instance of Grade or a Grade symbol"
            ) from None

    @staticmethod
    def _graded_to_scalar(
        level: Real,
        grade: Grade | str,
    ) -> RankScale:
        """Convert rank notation to a scale coordinate."""
        grade = Rank._as_grade(grade)

        try:
            match grade:
                case Grade.PRO:
                    pro_rank, number = True, level - 1

                case Grade.DAN:
                    pro_rank, number = False, level - 1

                case Grade.KYU:
                    pro_rank, number = False, -level

                case _:
                    raise RankTypeError(f"unsupported grade: {grade!r}")
        except RankTypeError:
            raise
        except TypeError as exc:
            raise RankTypeError(
                f"level must be a real number (numbers.Real), not {type(level).__name__}"
            ) from exc

        return RankScale(pro_rank, number)

    @classmethod
    def traditional(
        cls,
        level: Real,
        grade: Grade | str,
    ) -> Self:
        """
        Build from traditional rank notation.

        A ``nan`` level is an unknown rank: the result is always the cached
        ``Rank.unknown_pro()`` for ``Grade.PRO`` and ``Rank.unknown()`` for
        any other grade, so ``Rank.traditional(nan, "k") is Rank.unknown()``.

        The level is not checked against the domain of its grade (see the
        notes of ``Rank``).

        Known limitation (an easter egg, not supported behavior): ``bool``
        is an ``int``, so ``True`` and ``False`` are accepted as the levels 1
        and 0 without any check. ``Rank.traditional(True, "d")`` is 1 dan and
        ``Rank.traditional(False, "d")`` is 1 kyu, while
        ``Rank.traditional(False, "k")`` is 1 dan and
        ``Rank.traditional(True, "k")`` is 1 kyu, as in the old sayings of
        the Go community.
        """
        grade = cls._as_grade(grade)

        try:
            unknown = isnan(level)
        except OverflowError:
            unknown = False  # too large to convert to float, so not a nan
        except TypeError as exc:
            raise RankTypeError(
                f"level must be a real number (numbers.Real), not {type(level).__name__}"
            ) from exc

        if unknown:
            return cls.unknown_pro() if grade is Grade.PRO else cls.unknown()

        return cls.from_scale(cls._graded_to_scalar(level, grade))

    @classmethod
    def from_scale(cls, scale: RankScale) -> Self:
        """Build from a scale coordinate."""
        level, grade = cls._scalar_to_graded(scale)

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
        return self.scale.isnan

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
