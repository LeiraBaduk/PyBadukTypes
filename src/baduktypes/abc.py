import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from functools import cache
from inspect import isabstract
from math import isnan, nan
from numbers import Real
from typing import ClassVar, NoReturn, Self, overload

from ._utils import enum_get_values, parse_number
from .enums import Grade, PlayerColor, ResultType, ScoreType
from .exceptions import (
    InvalidGameResultError,
    InvalidGameResultValueError,
    RankError,
    RankTypeError,
    RankValueError,
)

__all__ = ["RankABC", "GameResultABC", "check_rank_contract"]


class RankABC(ABC):
    """
    Abstract base class for rank objects.

    Every rank implementation inherits from this class. The contract is
    minimal: it fixes what equality, hashing and text need, and leaves the
    rest to the implementation.

    The implementation provides
    ---------------------------
    traditional(level, grade)
        Build a rank from a number and a grade.
    unknown(), unknown_pro(), beginner()
        Build the special ranks.
    level, grade, is_unknown
        Read-only properties. ``level`` and ``grade`` may be ``None``, but
        an implementation is never required to return ``None``.
    __lt__
        The only comparison operator the implementation writes.
    __add__, __sub__
        ``rank + n`` and ``rank - n`` return a rank. ``rank - rank`` returns
        the numeric difference, for example for handicap calculations.

    ``__new__`` and ``__init__`` are left to the implementation.

    RankABC provides
    ----------------
    shodan(), shodan_pro(), beginner_traditional()
        1 dan, 1 pro and 30 kyu, built with ``traditional`` and cached.
    from_str(text)
        Default parser for external text. An implementation may override it.
    __eq__, __hash__
        From ``is_unknown``, ``level`` and ``grade``.
    same_as(other)
        Whether two ranks are the same rank, also when ``==`` cannot say
        so (see Equality). An implementation may override it.
    __le__, __gt__, __ge__
        Built from ``__lt__`` and ``__eq__``.
    __str__, __repr__

    Conventions
    -----------
    These are documented, not enforced. ``check_rank_contract`` checks some
    of them.

    - ``unknown_pro().grade`` is ``Grade.PRO``, and ``unknown().grade`` is not.
    - ``unknown()`` and ``unknown_pro()`` have the same ``level``.
    - ``unknown()`` and ``unknown_pro()`` are unknown. ``beginner()`` is not
      unknown and differs from both. Otherwise ``beginner()`` is
      implementation specific: it is not guaranteed to be the lowest rank.
    - The special ranks are stable: repeated calls return equal ranks.
      Caching them with ``functools.cache`` is encouraged.
    - A rank built with ``traditional`` that is not unknown and not the
      beginner has non-``None`` ``level`` and ``grade``.
    - Instances are immutable and hashable. Support for ``pickle``, ``copy``
      and ``dataclasses.replace`` is the implementer's responsibility.
    - The meaning of arithmetic and ordering, also for unknown ranks, is
      defined by each implementation. Addition and subtraction should stay
      inverse: if ``x + n == z``, then ``z - x == n``.

    Errors
    ------
    The contract fixes which exception is raised when an implementation
    rejects a value, not whether it must reject it.

    - A grade that is not a member of ``Grade`` or one of its aliases
      (``"k"``, ``"kyu"``...) raises ``RankTypeError``.
    - A level that is not a number raises ``RankTypeError``.
    - A value of the right type that is not acceptable, for example a level
      of 0, raises ``RankValueError``.

    Equality
    --------
    Two ranks are equal when they have equal ``is_unknown``, ``level`` and
    ``grade``, compared one by one with ``==``. A level of ``nan`` is not
    equal to itself, so an unknown rank with a ``nan`` level is not equal
    to itself either. Use ``None`` or a number as the level of unknown ranks
    if they must be equal.

    A rank is only equal to an instance of its own class or of a subclass.
    Two sibling subclasses are not equal to each other. Override ``__eq__``
    to change that, and keep ``__hash__`` consistent with it.

    ``a.same_as(b)`` says whether two ranks represent the same rank within
    the implementation. It is a promise of the contract, and it does not
    depend on how ``==`` treats unknown ranks:

    - If ``a == b``, then ``a.same_as(b)`` is true. The converse does not
      hold: two unknown ranks with a ``nan`` level are the same rank and
      are not equal.
    - It is reflexive and symmetric. Like ``==``, it holds only between
      instances of the same class, or of a class and its subclasses, and
      it is false for ranks of unrelated classes and for objects that are
      not ranks.
    - By default it compares ``is_unknown``, ``level`` and ``grade`` like
      ``__eq__``, but two ``nan`` levels count as the same. An
      implementation with another idea of the same rank overrides it.

    Dataclass implementations
    -------------------------
    - ``@dataclass`` replaces the inherited ``__eq__``, ``__hash__`` and
      ``__repr__``. Use ``@dataclass(eq=False, repr=False)`` to keep the ones
      of RankABC.
    - A field named after an abstract property (``level``, ``grade``,
      ``is_unknown``) implements it only with ``slots=True``.
    - Such a field takes the inherited property as its default value. Declare
      it with ``= field()`` or as the last field, otherwise the dataclass
      fails with ``non-default argument follows default argument``.
    """

    __slots__ = ()

    # Constructors provided by the implementation

    @classmethod
    @abstractmethod
    def traditional(cls, level: Real, grade: Grade | str) -> Self:
        """Build a rank from a level and a grade."""

    @classmethod
    @abstractmethod
    def unknown(cls) -> Self:
        """Return the unknown amateur rank."""

    @classmethod
    @abstractmethod
    def unknown_pro(cls) -> Self:
        """Return the unknown professional rank."""

    @classmethod
    @abstractmethod
    def beginner(cls) -> Self:
        """Return the beginner rank."""

    # Constants provided by RankABC

    @classmethod
    @cache
    def shodan(cls) -> Self:
        """Return 1 dan, built with ``traditional``."""
        return cls.traditional(1, Grade.DAN)

    @classmethod
    @cache
    def shodan_pro(cls) -> Self:
        """Return 1 pro, built with ``traditional``."""
        return cls.traditional(1, Grade.PRO)

    @classmethod
    @cache
    def beginner_traditional(cls) -> Self:
        """Return 30 kyu, built with ``traditional``."""
        return cls.traditional(30, Grade.KYU)

    # Properties provided by the implementation

    @property
    @abstractmethod
    def level(self) -> Real | None:
        """Numeric level of the rank, for example 5 in 5 kyu."""

    @property
    @abstractmethod
    def grade(self) -> Grade | None:
        """Grade of the rank: kyu, dan or pro."""

    @property
    @abstractmethod
    def is_unknown(self) -> bool:
        """Whether the rank is unknown."""

    # Parsing

    @classmethod
    def from_str(cls, text: str) -> Self:
        """
        Parse a rank from text.

        This is the default parser. It only uses ``traditional``,
        ``unknown()``, ``beginner()``, ``shodan()`` and ``shodan_pro()``.
        An implementation may override it.

        Raises
        ------
        RankTypeError
            If ``text`` is not a ``str``.
        RankValueError
            If ``text`` is not a valid rank.
        """
        if not isinstance(text, str):
            raise RankTypeError(
                f"text must be a str, not {type(text).__name__}"
            )

        normalized = text.strip().lower()

        match normalized:
            case "?" | "-" | "unknown" | "none" | "":
                return cls.unknown()
            case "bc" | "beginner" | "k" | "kyu":
                return cls.beginner()
            case "shodan" | "d" | "dan":
                return cls.shodan()
            case "shodan p" | "shodan pro" | "p" | "pro":
                return cls.shodan_pro()

        found = re.fullmatch(
            r"\s*(\?|[+-]?\d+(?:\.\d+)?)\s*(k|kyu|d|dan|p|pro)\s*",
            normalized,
        )

        if found is None:
            raise RankValueError(f"Invalid rank string: {text!r}")

        level_str = found.group(1)
        suffix = found.group(2)

        level = (
            nan
            if level_str == "?"
            else int(level_str)
            if "." not in level_str
            else float(level_str)
        )

        grade = Grade(suffix)

        try:
            return cls.traditional(level, grade)
        except RankTypeError as exc:
            raise RankValueError(f"Invalid rank string: {text!r}") from exc

    # Equality

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, type(self)):
            return NotImplemented
        return (
            self.is_unknown == other.is_unknown
            and self.level == other.level
            and self.grade == other.grade
        )

    def __hash__(self) -> int:
        return hash((self.is_unknown, self.level, self.grade))

    def same_as(self, other: object) -> bool:
        """
        Whether ``other`` is the same rank as ``self``.

        Two unknown ranks with a ``nan`` level are the same rank, although
        ``==`` says they are not. It is false for ranks of unrelated classes
        and for objects that are not ranks. See "Equality" in the class
        docstring.
        """
        if not isinstance(other, RankABC) or not (
            isinstance(other, type(self)) or isinstance(self, type(other))
        ):
            return False
        return (
            self.is_unknown == other.is_unknown
            and _same_level(self.level, other.level)
            and self.grade == other.grade
        )

    # Ordering: only __lt__ is abstract. The others are built with ``or``,
    # never with a negation, because ``not (a < b)`` is not ``a >= b`` when
    # the ranks cannot be compared.

    @abstractmethod
    def __lt__(self, other: object) -> bool: ...

    def __le__(self, other: object) -> bool:
        less = self.__lt__(other)
        if less is NotImplemented:
            return NotImplemented
        return less or self == other

    def __gt__(self, other: object) -> bool:
        if not isinstance(other, RankABC):
            return NotImplemented
        # ``other.__lt__(self)``, not ``other < self``: the operator would
        # call the reflected ``__gt__`` again and recurse.
        return other.__lt__(self)

    def __ge__(self, other: object) -> bool:
        if not isinstance(other, RankABC):
            return NotImplemented
        greater = other.__lt__(self)
        if greater is NotImplemented:
            return NotImplemented
        return greater or self == other

    # Arithmetic provided by the implementation

    @abstractmethod
    def __add__(self, value: Real) -> Self: ...

    @overload
    def __sub__(self, value: Real) -> Self: ...
    @overload
    def __sub__(self, value: Self) -> Real: ...
    @abstractmethod
    def __sub__(self, value: Real | Self) -> Self | Real: ...

    # Text

    def __str__(self) -> str:
        if self.is_unknown:
            return "?p" if self.grade is Grade.PRO else "?"

        if self == type(self).beginner():
            return "BC"

        level = f"{self.level:.2f}".rstrip("0").rstrip(".")
        return f"{level}{self.grade.symbol}"

    def __repr__(self) -> str:
        grade = "None" if self.grade is None else f"Grade.{self.grade.name}"
        return f"{type(self).__name__}.traditional({self.level!r}, {grade})"


def _same_level(a: object, b: object) -> bool:
    """Equal levels, where two ``nan`` levels count as the same."""
    if a is None or b is None:
        return a is b
    try:
        return a == b or (isnan(a) and isnan(b))
    except TypeError:
        return False



def check_rank_contract[R: RankABC](cls: type[R]) -> type[R]:
    """
    Check that a ``RankABC`` implementation follows the conventions of the
    contract, and return the same class.

    It is an optional sanity check for implementers. Apply it after any other
    decorator, for example after ``@dataclass``::

        @check_rank_contract
        @dataclass(frozen=True, slots=True, eq=False, repr=False)
        class MyRank(RankABC):
            ...

    Raises
    ------
    RankError
        If a check fails.
    """

    def fail(message: str, cause: BaseException | None = None) -> NoReturn:
        name = getattr(cls, "__name__", repr(cls))
        raise RankError(
            f"{name} does not follow the RankABC contract: {message}"
        ) from cause

    if not (isinstance(cls, type) and issubclass(cls, RankABC)):
        fail("it is not a subclass of RankABC")

    if isabstract(cls):
        missing = ", ".join(sorted(cls.__abstractmethods__))
        fail(f"it is abstract (missing: {missing})")

    try:
        unknown = cls.unknown()
        unknown_pro = cls.unknown_pro()
        beginner = cls.beginner()
        derived = {
            "shodan()": cls.shodan(),
            "shodan_pro()": cls.shodan_pro(),
            "beginner_traditional()": cls.beginner_traditional(),
        }
    except Exception as exc:
        fail("the special ranks cannot be built", exc)

    if unknown_pro.grade is not Grade.PRO:
        fail(f"unknown_pro().grade must be Grade.PRO, not {unknown_pro.grade!r}")

    if unknown.grade is Grade.PRO:
        fail("unknown().grade must not be Grade.PRO")

    if not _same_level(unknown.level, unknown_pro.level):
        fail(
            "unknown() and unknown_pro() must have the same level, "
            f"not {unknown.level!r} and {unknown_pro.level!r}"
        )

    if not unknown.is_unknown:
        fail("unknown().is_unknown must be true")

    if not unknown_pro.is_unknown:
        fail("unknown_pro().is_unknown must be true")

    # beginner() differs from both unknown ranks because its is_unknown is
    # false and theirs is true.
    if beginner.is_unknown:
        fail("beginner().is_unknown must be false")

    for name, rank in derived.items():
        if rank.is_unknown or rank.same_as(beginner):
            continue
        if rank.level is None or rank.grade is None:
            fail(f"{name} must have a level and a grade")

    for name, factory in (
        ("unknown()", cls.unknown),
        ("unknown_pro()", cls.unknown_pro),
        ("beginner()", cls.beginner),
    ):
        if not factory().same_as(factory()):
            fail(f"{name} must return the same rank on every call")

    return cls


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
        Other strings are also allowed:
        
        - ``""`` is parsed to an ``UNKNOWN`` result.
        - Every name and alias of ``PlayerColor`` and ``ResultType`` is
          accepted, ignoring case: ``"BLACK"``, ``"white"``, ``"B+?"``,
          ``"jigo"`` or ``"no result"``.

        This is the default implementation provided by the
        Abstract Base Class. It can be overridden by the subclasses.

        Parameters
        ----------
        sgf_string : str
            SGF result string, such as ``"B+R"``, ``"W+3.5"``,
            ``"0"``, ``"Void"``, or ``"?"``.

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
            enum_get_values(PlayerColor, spec_str)
            or enum_get_values(ResultType, spec_str)
        )

        if spec is None:
            raise InvalidGameResultValueError (
                "Invalid game result string. "
                f"Cannot convert {spec_str!r} to PlayerColor | ResultType"
            )
        
        plus_spec = enum_get_values(ResultType, plus_str)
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
