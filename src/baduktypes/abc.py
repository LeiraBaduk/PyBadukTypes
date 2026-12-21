import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from functools import cache
from inspect import isabstract
from math import isclose, isfinite, isnan
from numbers import Integral, Real
from typing import ClassVar, Final, NoReturn, Self, overload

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


# Text accepted by ``RankABC.from_str`` for the special ranks. This block is
# the only place where those texts are defined. All of them are casefolded
# and have single spaces, because ``from_str`` normalizes the text first.
#
# No text of a grade is written here, and none is built from the members of
# ``Grade``. ``from_str`` splits the text into components and passes the
# component that should be a grade to ``Grade(...)``. ``Grade`` is the only
# place that knows what a grade is called.

# Texts that are the whole rank. Maps a constructor of the contract to its
# aliases. ``""`` is intentional: some servers do not mark unknown ranks.
_SPECIAL_ALIASES: Final = {
    "unknown": ("?", "-", "unknown", "none", "null", ""),
    "beginner": ("bc", "beginner"),
    "shodan": ("shodan",),
}

# Texts made of a prefix followed by a professional grade. Maps the prefix to
# a constructor. The rest of the text must be ``Grade.PRO`` once it goes
# through ``Grade(...)``: ``?p``, ``? pro``, ``unknown p``, ``shodan pro``,
# and ``p`` with the empty prefix.
_PRO_PREFIXES: Final = {
    "": "unknown_pro",
    "?": "unknown_pro",
    "? ": "unknown_pro",
    "unknown ": "unknown_pro",
    "shodan ": "shodan_pro",
}

# A level and a grade: ``5k``, ``5 kyu``, ``2.5d``, ``2,5d``. The level is
# not negative, and it has digits on both sides of an optional decimal
# separator ("." or ","). There is no thousands separator. What follows the
# level is passed to ``Grade(...)``.
_LEVEL_AND_GRADE: Final = re.compile(r"([0-9]+(?:[.,][0-9]+)?) ?(.+)")


def _build_special_texts() -> dict[str, str]:
    """Map every whole-text alias of a special rank to its constructor."""
    texts: dict[str, str] = {}
    for name, aliases in _SPECIAL_ALIASES.items():
        for alias in aliases:
            if alias in texts:
                raise ValueError(
                    f"{alias!r} is an alias of {texts[alias]!r} and {name!r}"
                )
            texts[alias] = name
    return texts


_SPECIAL_TEXTS: Final = _build_special_texts()

# Default ``abs_tol`` of ``RankABC.is_close``: ``str`` rounds the level to two
# decimals (at most 0.005 away), and the margin covers the error of ``float``
# when the rounded level is compared with the original. From 30 kyu to 9 dan
# that error is below 1e-15; ``1e-9`` leaves room and stays far below the step
# of 0.01 that ``str`` writes.
_STR_TOLERANCE: Final = 0.005 + 1e-9


def _parse_grade(text: str) -> Grade | None:
    """Return the grade that ``Grade`` finds in ``text``, or ``None``."""
    try:
        return Grade(text)
    except ValueError:
        return None


def _special_pro_constructor(text: str) -> str | None:
    """
    Return the constructor of a text made of a prefix and a professional
    grade (``_PRO_PREFIXES``), or ``None`` if the text is not of that form.
    """
    for prefix, name in _PRO_PREFIXES.items():
        if text.startswith(prefix):
            if _parse_grade(text[len(prefix):]) is Grade.PRO:
                return name
    return None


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
    is_close(other, *, abs_tol=0.005 + 1e-9)
        Whether the levels are close, with the meaning of ``math.isclose``
        and only an absolute tolerance.
    __le__, __gt__, __ge__
        Built from ``__lt__`` and ``__eq__``.
    __str__, __repr__
        ``str`` writes the text that ``from_str`` reads: ``?`` for
        ``unknown()``, ``?p`` for ``unknown_pro()``, ``BC`` for
        ``beginner()``, and otherwise the level with at most two decimals,
        without trailing zeros or an exponent, followed by the symbol of
        the grade (``5k``, ``2.5d``, ``0.33k``). ``repr`` is a faithful
        representation: Python code that builds the rank when the class
        and ``Grade`` are in scope, with the canonical ``repr`` of the
        level: ``Rank.unknown()``, ``Rank.beginner()``,
        ``Rank.traditional(0.3333333333333333, Grade.KYU)``.

    Text
    ----
    The round trips use ``same_as`` or ``is_close``, not ``==``, because an
    unknown rank with a ``nan`` level is not equal to itself.

    - ``eval(repr(rank)).same_as(rank)``: ``repr`` is exact.
    - ``parsed.is_close(rank) or parsed.same_as(rank)``, where ``parsed`` is
      ``from_str(str(rank))``: ``str`` rounds the level to two decimals, so
      the text keeps the rank up to that precision. ``is_close`` has the
      meaning of ``math.isclose`` and is false for levels such as ``nan``
      or ``None``, so ``same_as`` covers the special ranks. With the default
      tolerance of ``is_close`` this is guaranteed from 30 kyu to 9 dan,
      not for larger levels.

    They hold for the special ranks and for ranks whose level is finite and
    not negative. An implementation that accepts other levels overrides
    ``from_str``. ``beginner()`` is the only text of a special
    rank that depends on the implementation: ``str`` writes ``BC`` for the
    rank equal to ``beginner()``, even if it is also ``30k``.
    ``beginner_traditional()`` has no text of its own.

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
        ``unknown()``, ``unknown_pro()``, ``beginner()``, ``shodan()`` and
        ``shodan_pro()``. An implementation may override it.

        The text is normalized first: its whitespace is collapsed to single
        spaces, it is stripped, and it is casefolded. Then it is one of:

        - A level and a grade, with an optional space between them: ``5k``,
          ``5 kyu``, ``3d``, ``2p``. The level is a non-negative finite
          number of digits, with an optional decimal part separated by
          ``.`` or ``,`` (``2.5k``, ``2,5k``). There is no sign and no
          thousands separator (``1,000k`` is 1 kyu). The grade is any text
          that ``Grade`` accepts. The result is ``traditional(level,
          grade)``, so the implementation decides which levels it accepts.
        - ``unknown()``: ``?``, ``-``, ``unknown``, ``none``, ``null`` or an
          empty text. Servers write the unknown rank in different ways. Use
          ``str(value)`` to parse a ``None``.
        - ``unknown_pro()``: a professional grade (``p``, ``pro``), alone or
          after ``?``, ``? `` or ``unknown ``: ``?p``, ``? pro``,
          ``unknown p``.
        - ``beginner()``: ``bc`` or ``beginner``.
        - ``shodan()``: ``shodan``.
        - ``shodan_pro()``: ``shodan`` followed by a professional grade
          (``shodan p``, ``shodan pro``).

        The special ranks are never built with ``traditional``. Their texts
        are defined in one block at the top of this module. A grade is
        recognized only by ``Grade(...)``, so every alias of a member of
        ``Grade`` is accepted wherever that grade is.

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

        normalized = " ".join(text.split()).casefold()

        name = _SPECIAL_TEXTS.get(normalized) or _special_pro_constructor(
            normalized
        )
        if name is not None:
            return getattr(cls, name)()

        found = _LEVEL_AND_GRADE.fullmatch(normalized)
        if found is None:
            raise RankValueError(f"Invalid rank string: {text!r}")

        level_text, grade_text = found.groups()

        try:
            level = (
                float(level_text.replace(",", "."))
                if "." in level_text or "," in level_text
                else int(level_text)
            )
            if not isfinite(level):
                raise ValueError("the level is not finite")
            grade = Grade(grade_text)
        except (ValueError, OverflowError) as exc:
            raise RankValueError(f"Invalid rank string: {text!r}") from exc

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

    def is_close(
        self,
        other: object,
        *,
        abs_tol: float = _STR_TOLERANCE,
    ) -> bool:
        """
        Whether the level of ``other`` is close to the level of ``self``,
        with the meaning of ``math.isclose``.

        Both ranks need the same class relation as ``same_as``, the same
        ``is_unknown`` and ``grade``, and numeric levels for which
        ``math.isclose(self.level, other.level, rel_tol=0, abs_tol=abs_tol)``
        is true. Ranks of different grades are never close, even next to
        each other (``1k`` and ``1d``).

        As in ``math``, a ``nan`` level is not close to anything, itself
        included, and an infinite level is only close to the same infinity.
        A level of ``None`` is not a number, so it is not close either. Use
        ``same_as`` for those ranks: ``is_close`` does not imply it, and it
        does not follow from it.

        The tolerance is only absolute. A relative tolerance has no meaning
        on a rank scale: the zero of the level is not special, so the same
        difference counts the same at any level.

        The default ``abs_tol`` is 0.005, the rounding of ``str`` to two
        decimals, plus a margin of ``1e-9`` for the error of ``float``: a
        level such as 0.065 is written ``0.07``, and in ``float`` the two
        differ by slightly more than 0.005. With it, the round trip of
        ``str`` holds from 30 kyu to 9 dan (see "Text" in the class
        docstring).
        """
        if not isinstance(other, RankABC) or not (
            isinstance(other, type(self)) or isinstance(self, type(other))
        ):
            return False
        if self.is_unknown != other.is_unknown or self.grade != other.grade:
            return False
        if self.level is None or other.level is None:
            return False
        try:
            return isclose(self.level, other.level, rel_tol=0.0, abs_tol=abs_tol)
        except TypeError:
            return False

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

        return f"{_format_level(self.level)}{self.grade.symbol}"

    def __repr__(self) -> str:
        name = type(self).__name__
        if self.is_unknown:
            constructor = "unknown_pro" if self.grade is Grade.PRO else "unknown"
            return f"{name}.{constructor}()"
        if self == type(self).beginner():
            return f"{name}.beginner()"
        grade = "None" if self.grade is None else f"Grade.{self.grade.name}"
        return f"{name}.traditional({self.level!r}, {grade})"


def _format_level(level: Real) -> str:
    """
    Write a level with at most two decimals, as a plain decimal that
    ``from_str`` can read: ``5``, ``2.5``, ``0.33``. It never uses an
    exponent, and it drops the trailing zeros.
    """
    if isinstance(level, Integral):
        return str(int(level))
    return format(float(level), ".2f").rstrip("0").rstrip(".")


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

    # Text: ``from_str(str(rank))`` is close to or the same as the rank
    # (``str`` rounds; ``same_as`` covers levels such as ``nan``, ``inf`` or
    # ``None``), and ``repr(rank)`` is Python code that builds the same rank.
    samples = {
        "unknown()": unknown,
        "unknown_pro()": unknown_pro,
        "beginner()": beginner,
        **derived,
    }
    namespace = {"__builtins__": {}, cls.__name__: cls, "Grade": Grade}
    for name, rank in samples.items():
        try:
            parsed = cls.from_str(str(rank))
        except Exception as exc:
            fail(f"from_str(str({name})) fails for {str(rank)!r}", exc)
        if not (parsed.is_close(rank) or parsed.same_as(rank)):
            fail(
                f"from_str(str({name})) must be close to or the same as {name}, "
                f"but {str(rank)!r} gives {parsed!r}"
            )
        try:
            rebuilt = eval(repr(rank), namespace)
        except Exception as exc:
            fail(f"repr({name}) is not valid Python: {repr(rank)}", exc)
        if not (isinstance(rebuilt, cls) and rebuilt.same_as(rank)):
            fail(f"repr({name}) must rebuild the same rank: {repr(rank)}")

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
