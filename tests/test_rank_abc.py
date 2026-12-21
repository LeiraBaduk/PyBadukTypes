from dataclasses import dataclass, field
from fractions import Fraction
from functools import cache
from itertools import count

from math import inf, nan

import pytest

from baduktypes import (
    Grade,
    RankABC,
    RankError,
    RankTypeError,
    RankValueError,
    check_rank_contract,
)

GRADES = {
    "k": Grade.KYU,
    "kyu": Grade.KYU,
    "d": Grade.DAN,
    "dan": Grade.DAN,
    "p": Grade.PRO,
    "pro": Grade.PRO,
}


def to_grade(grade):
    if isinstance(grade, Grade):
        return grade
    if isinstance(grade, str) and grade.lower() in GRADES:
        return GRADES[grade.lower()]
    raise RankTypeError(f"invalid grade: {grade!r}")


def order_value(rank):
    """Position on a line; None for an unknown rank."""
    if rank.is_unknown:
        return None
    if rank.level is None:  # beginner
        return float("-inf")
    match rank.grade:
        case Grade.KYU:
            return -rank.level
        case Grade.DAN:
            return rank.level - 1
        case Grade.PRO:
            return 100 + rank.level


class ToyRank(RankABC):
    """A plain class. Special ranks use None as their level."""

    def __init__(self, level, grade, unknown=False):
        self._level = level
        self._grade = grade
        self._unknown = unknown

    @classmethod
    def traditional(cls, level, grade):
        return cls(level, to_grade(grade))

    @classmethod
    @cache
    def unknown(cls):
        return cls(None, None, unknown=True)

    @classmethod
    @cache
    def unknown_pro(cls):
        return cls(None, Grade.PRO, unknown=True)

    @classmethod
    @cache
    def beginner(cls):
        return cls(None, Grade.KYU)

    @property
    def level(self):
        return self._level

    @property
    def grade(self):
        return self._grade

    @property
    def is_unknown(self):
        return self._unknown

    def __lt__(self, other):
        if not isinstance(other, ToyRank):
            return NotImplemented
        a, b = order_value(self), order_value(other)
        if a is None or b is None:
            return NotImplemented
        return a < b

    def __add__(self, value):
        return self

    def __sub__(self, value):
        if isinstance(value, ToyRank):
            return order_value(self) - order_value(value)
        return self


class Child(ToyRank):
    """A subclass with a superfluous difference."""

    def describe(self):
        return "child"


class Sibling(ToyRank):
    pass


@check_rank_contract
@dataclass(frozen=True, slots=True, eq=False, repr=False)
class DataRank(RankABC):
    """A dataclass implementation."""

    level: int | None = field()
    grade: Grade | None = field()
    unknown_flag: bool = False

    @classmethod
    def traditional(cls, level, grade):
        return cls(level, to_grade(grade))

    @classmethod
    @cache
    def unknown(cls):
        return cls(None, None, True)

    @classmethod
    @cache
    def unknown_pro(cls):
        return cls(None, Grade.PRO, True)

    @classmethod
    @cache
    def beginner(cls):
        return cls(None, Grade.KYU)

    @property
    def is_unknown(self):
        return self.unknown_flag

    def __lt__(self, other):
        if not isinstance(other, DataRank):
            return NotImplemented
        return order_value(self) < order_value(other)

    def __add__(self, value):
        return self

    def __sub__(self, value):
        return self


class Partial(RankABC):
    """Still abstract."""


# Contract checker on valid implementations

def test_checker_returns_the_same_class():
    assert check_rank_contract(ToyRank) is ToyRank


def test_plain_subclass_can_assign_attributes():
    assert ToyRank(5, Grade.KYU).level == 5


def test_abstract_subclass_cannot_be_instantiated():
    with pytest.raises(TypeError):
        Partial()


# Equality and hash

def test_equality_and_hash_come_from_the_values():
    a = ToyRank.traditional(5, "k")
    b = ToyRank(5, Grade.KYU)
    assert a == b
    assert hash(a) == hash(b)
    assert a != ToyRank(5, Grade.DAN)


def test_unknown_with_none_level_is_equal_to_itself():
    fresh = ToyRank(None, None, unknown=True)
    assert fresh == ToyRank.unknown()
    assert hash(fresh) == hash(ToyRank.unknown())


def test_unknown_amateur_and_pro_are_different():
    assert ToyRank.unknown() != ToyRank.unknown_pro()


def test_subclass_is_equal_in_both_directions():
    assert Child(5, Grade.KYU) == ToyRank(5, Grade.KYU)
    assert ToyRank(5, Grade.KYU) == Child(5, Grade.KYU)


def test_siblings_are_not_equal():
    assert Child(5, Grade.KYU) != Sibling(5, Grade.KYU)


def test_unrelated_implementations_are_not_equal():
    assert ToyRank(5, Grade.KYU) != DataRank(5, Grade.KYU)


def test_same_as_follows_the_values():
    assert ToyRank(5, Grade.KYU).same_as(ToyRank.traditional(5, "k"))
    assert not ToyRank(5, Grade.KYU).same_as(ToyRank(5, Grade.DAN))
    assert not ToyRank(5, Grade.KYU).same_as(ToyRank(4, Grade.KYU))
    assert ToyRank.unknown().same_as(ToyRank.unknown())
    assert ToyRank.unknown_pro().same_as(ToyRank.unknown_pro())


def test_same_as_distinguishes_unknown_ranks_from_others():
    assert not ToyRank.unknown().same_as(ToyRank.unknown_pro())
    assert not ToyRank.unknown().same_as(ToyRank(5, Grade.KYU))
    assert not ToyRank(5, Grade.KYU).same_as(ToyRank.unknown())


def test_same_as_treats_nan_levels_as_the_same():
    a = ToyRank(nan, Grade.KYU, unknown=True)
    b = ToyRank(float("nan"), Grade.KYU, unknown=True)
    assert a != a
    assert a != b
    assert a.same_as(a)
    assert a.same_as(b)
    assert b.same_as(a)
    assert not a.same_as(ToyRank(nan, Grade.PRO, unknown=True))


def test_equal_ranks_are_the_same_rank():
    a, b = ToyRank(5, Grade.KYU), ToyRank.traditional(5, "k")
    assert a == b
    assert a.same_as(b)


def test_same_as_holds_between_a_class_and_its_subclass():
    assert Child(5, Grade.KYU).same_as(ToyRank(5, Grade.KYU))
    assert ToyRank(5, Grade.KYU).same_as(Child(5, Grade.KYU))


def test_same_as_is_false_for_siblings_and_unrelated_classes():
    assert not Child(5, Grade.KYU).same_as(Sibling(5, Grade.KYU))
    assert not ToyRank(5, Grade.KYU).same_as(DataRank(5, Grade.KYU))
    assert not DataRank(5, Grade.KYU).same_as(ToyRank(5, Grade.KYU))


@pytest.mark.parametrize("other", ["5k", 5, None, object()])
def test_same_as_is_false_for_objects_that_are_not_ranks(other):
    assert not ToyRank(5, Grade.KYU).same_as(other)


def test_same_as_can_be_overridden():
    class Coarse(ToyRank):
        def same_as(self, other):
            return isinstance(other, Coarse) and self.grade == other.grade

    assert Coarse(5, Grade.KYU).same_as(Coarse(1, Grade.KYU))
    assert not Coarse(5, Grade.KYU).same_as(Coarse(5, Grade.DAN))


# Comparisons built from __lt__

def test_derived_comparisons():
    low, high = ToyRank.traditional(5, "k"), ToyRank.traditional(1, "d")
    assert low < high
    assert low <= high
    assert low <= low
    assert high > low
    assert high >= low
    assert high >= high
    assert not low > high
    assert not low >= high


@pytest.mark.parametrize("op", ["<", "<=", ">", ">="])
def test_comparisons_follow_lt_when_it_refuses(op):
    with pytest.raises(TypeError):
        eval(f"a {op} b", {"a": ToyRank.unknown(), "b": ToyRank.shodan()})


@pytest.mark.parametrize("op", ["<", "<=", ">", ">="])
def test_comparisons_with_foreign_types_raise_type_error(op):
    with pytest.raises(TypeError):
        eval(f"a {op} 3", {"a": ToyRank.shodan()})


# Derived constants

def test_derived_constants_come_from_traditional():
    assert ToyRank.shodan() == ToyRank(1, Grade.DAN)
    assert ToyRank.shodan_pro() == ToyRank(1, Grade.PRO)
    assert ToyRank.beginner_traditional() == ToyRank(30, Grade.KYU)


def test_derived_constants_are_cached_per_class():
    assert ToyRank.shodan() is ToyRank.shodan()
    assert type(Child.shodan()) is Child
    assert Child.shodan() is not ToyRank.shodan()


# Text

@pytest.mark.parametrize(
    ("rank", "text"),
    [
        (ToyRank(5, Grade.KYU), "5k"),
        (ToyRank(2.5, Grade.DAN), "2.5d"),
        (ToyRank.unknown(), "?"),
        (ToyRank.unknown_pro(), "?p"),
        (ToyRank.beginner(), "BC"),
    ],
)
def test_str(rank, text):
    assert str(rank) == text


def test_repr():
    assert repr(ToyRank(5, Grade.KYU)) == "ToyRank.traditional(5, Grade.KYU)"
    assert repr(ToyRank.unknown()) == "ToyRank.unknown()"
    assert repr(ToyRank.unknown_pro()) == "ToyRank.unknown_pro()"
    assert repr(ToyRank.beginner()) == "ToyRank.beginner()"


def test_dataclass_keeps_the_equality_and_repr_of_the_base():
    assert DataRank(5, Grade.KYU) == DataRank.traditional(5, "k")
    assert hash(DataRank(5, Grade.KYU)) == hash(DataRank.traditional(5, "k"))
    assert repr(DataRank(5, Grade.KYU)) == "DataRank.traditional(5, Grade.KYU)"


# Default parser

def test_from_str_uses_the_contract_constructors():
    assert ToyRank.from_str("5k") == ToyRank(5, Grade.KYU)
    assert ToyRank.from_str("?") is ToyRank.unknown()
    assert ToyRank.from_str("BC") is ToyRank.beginner()
    assert ToyRank.from_str("shodan") is ToyRank.shodan()
    assert ToyRank.from_str("pro") is ToyRank.unknown_pro()
    assert ToyRank.from_str("shodan pro") is ToyRank.shodan_pro()


@pytest.mark.parametrize(
    ("text", "constructor"),
    [
        *[(t, "unknown") for t in ("?", "-", "unknown", "none", "null", "", "   ")],
        *[
            (t, "unknown_pro")
            for t in (
                "?p", "? p", "?pro", "? pro", "unknown p", "unknown pro",
                "p", "pro",
            )
        ],
        ("bc", "beginner"),
        ("beginner", "beginner"),
        ("shodan", "shodan"),
        ("shodan p", "shodan_pro"),
        ("shodan pro", "shodan_pro"),
    ],
)
def test_from_str_special_texts(text, constructor):
    assert ToyRank.from_str(text) is getattr(ToyRank, constructor)()


@pytest.mark.parametrize(
    "text",
    ["  Shodan\t\tPRO ", "SHODAN  p", "\u00a0shodan\u00a0pro", "SHODAN\nPro"],
)
def test_from_str_normalizes_case_and_whitespace(text):
    assert ToyRank.from_str(text) is ToyRank.shodan_pro()


@pytest.mark.parametrize(
    "text", ["k", "kyu", "d", "dan", "?k", "?d", "unknown k", "shodan d", "shodan dan"]
)
def test_from_str_rejects_texts_that_are_not_accepted(text):
    with pytest.raises(RankValueError):
        ToyRank.from_str(text)


@pytest.mark.parametrize(
    ("text", "level", "grade"),
    [
        ("5k", 5, Grade.KYU),
        ("5 k", 5, Grade.KYU),
        ("5   KYU", 5, Grade.KYU),
        ("3d", 3, Grade.DAN),
        ("3 Dan", 3, Grade.DAN),
        ("2p", 2, Grade.PRO),
        ("0k", 0, Grade.KYU),
        ("0d", 0, Grade.DAN),
        ("2.5k", 2.5, Grade.KYU),
        ("2,5k", 2.5, Grade.KYU),
        ("2.50000k", 2.5, Grade.KYU),
        ("1,000k", 1, Grade.KYU),
        ("1.000 d", 1, Grade.DAN),
        ("007k", 7, Grade.KYU),
    ],
)
def test_from_str_level_and_grade(text, level, grade):
    assert ToyRank.from_str(text) == ToyRank(level, grade)


@pytest.mark.parametrize(
    "text",
    [
        "-3k", "+3k", "-0k", "nank", "infd", "inf k", "nan",
        ".5k", "5.k", ",5k", "5,k", "1.2.3k", "1,2,3k", "1.000,5k", "1 000k",
        "5", "5x", "5 shodan", "5 5k", "5kk", "5k5", "5 k p", "1e3k", "1e-3k",
        "\u0665k",  # an Arabic-Indic digit is not an ASCII digit
        "9" * 400 + ".5k",
        "noob",
    ],
)
def test_from_str_rejects_invalid_levels(text):
    with pytest.raises(RankValueError):
        ToyRank.from_str(text)


def test_from_str_never_builds_special_ranks_with_traditional():
    class Spy(ToyRank):
        calls = []

        @classmethod
        def traditional(cls, level, grade):
            cls.calls.append((level, grade))
            return super().traditional(level, grade)

    for text in ("?", "?p", "bc", "pro", "unknown", "shodan"):
        Spy.from_str(text)
    assert Spy.calls == [(1, Grade.DAN)]  # only shodan(), built by the ABC


def test_special_texts_have_no_duplicates():
    from baduktypes import abc

    assert len(abc._SPECIAL_TEXTS) == sum(
        len(a) for a in abc._SPECIAL_ALIASES.values()
    )


def test_a_new_alias_of_grade_is_accepted_without_changing_the_parser():
    # Grade is the only source of truth for the text of a grade: an alias
    # added to the enum must reach every rule of the parser.
    alias = "\u30d7\u30ed"  # "puro", katakana
    Grade.PRO._add_value_alias_(alias)
    try:
        assert ToyRank.from_str(f"3{alias}") == ToyRank(3, Grade.PRO)
        assert ToyRank.from_str(f"3 {alias}") == ToyRank(3, Grade.PRO)
        assert ToyRank.from_str(alias) is ToyRank.unknown_pro()
        assert ToyRank.from_str(f"?{alias}") is ToyRank.unknown_pro()
        assert ToyRank.from_str(f"unknown {alias}") is ToyRank.unknown_pro()
        assert ToyRank.from_str(f"shodan {alias}") is ToyRank.shodan_pro()
    finally:
        del Grade._value2member_map_[alias]
    with pytest.raises(RankValueError):
        ToyRank.from_str(f"3{alias}")


def test_a_repeated_alias_is_an_error():
    from baduktypes import abc

    original = abc._SPECIAL_ALIASES
    abc._SPECIAL_ALIASES = {**original, "beginner": ("bc", "?")}
    try:
        with pytest.raises(ValueError):
            abc._build_special_texts()
    finally:
        abc._SPECIAL_ALIASES = original


# Text of levels and round trip

@pytest.mark.parametrize(
    ("level", "text"),
    [
        (5, "5"),
        (0, "0"),
        (5.0, "5"),
        (10.0, "10"),
        (2.5, "2.5"),
        (2.123456, "2.12"),
        (1 / 3, "0.33"),
        (2 / 3, "0.67"),
        (0.1 + 0.2, "0.3"),
        (2.999, "3"),
        (0.00001, "0"),
        (1e16, "10000000000000000"),
        (100, "100"),
        (Fraction(1, 3), "0.33"),
    ],
)
def test_str_writes_the_level_with_two_decimals_and_no_exponent(level, text):
    assert str(ToyRank(level, Grade.KYU)) == text + "k"


def test_repr_writes_the_canonical_level():
    assert repr(ToyRank(1 / 3, Grade.KYU)) == (
        "ToyRank.traditional(0.3333333333333333, Grade.KYU)"
    )


ROUND_TRIP_RANKS = [
    ToyRank.unknown(),
    ToyRank.unknown_pro(),
    ToyRank.beginner(),
    ToyRank.shodan(),
    ToyRank.shodan_pro(),
    ToyRank.beginner_traditional(),
    ToyRank(5, Grade.KYU),
    ToyRank(0, Grade.DAN),
    ToyRank(2.123456, Grade.DAN),
    ToyRank(1 / 3, Grade.KYU),
    ToyRank(0.00001, Grade.PRO),
    ToyRank(9.5, Grade.PRO),
]


@pytest.mark.parametrize("rank", ROUND_TRIP_RANKS)
def test_from_str_str_round_trip_is_close_or_same(rank):
    parsed = ToyRank.from_str(str(rank))
    assert parsed.is_close(rank) or parsed.same_as(rank)


def test_from_str_str_round_trip_is_close_for_many_levels():
    # The guarantee covers 30 kyu to 9 dan. Every level in that range, in
    # steps of 0.0005, including the halves where rounding to two decimals
    # moves the level by 0.005 (in float, slightly more).
    for grade, top in ((Grade.KYU, 30), (Grade.DAN, 9)):
        for step in range(top * 2000 + 1):
            for level in (step / 2000, step * 0.0005):
                rank = ToyRank(level, grade)
                assert ToyRank.from_str(str(rank)).is_close(rank), level


def test_default_tolerance_is_0_005_plus_a_float_margin():
    a = ToyRank(0.065, Grade.KYU)
    assert a.is_close(ToyRank(0.07, Grade.KYU))
    assert not a.is_close(ToyRank(0.07, Grade.KYU), abs_tol=0.005)
    assert not ToyRank(2.5, Grade.DAN).is_close(ToyRank(2.5051, Grade.DAN))


def test_from_str_str_round_trip_is_not_exact():
    rank = ToyRank(1 / 3, Grade.KYU)
    assert not ToyRank.from_str(str(rank)).same_as(rank)


@pytest.mark.parametrize(
    "rank", [*ROUND_TRIP_RANKS, ToyRank(0.1 + 0.2, Grade.DAN)]
)
def test_repr_round_trip_is_exact(rank):
    namespace = {"ToyRank": ToyRank, "Grade": Grade}
    assert eval(repr(rank), namespace).same_as(rank)


# is_close

@pytest.mark.parametrize(
    ("a", "b"),
    [
        (ToyRank(5, Grade.KYU), ToyRank(5, Grade.KYU)),
        (ToyRank(0.33, Grade.KYU), ToyRank(1 / 3, Grade.KYU)),
        (ToyRank(2.5, Grade.DAN), ToyRank(2.505, Grade.DAN)),
        (ToyRank(2.5, Grade.DAN), ToyRank(Fraction(5, 2), Grade.DAN)),
        (ToyRank(inf, Grade.KYU), ToyRank(inf, Grade.KYU)),
        (Child(5, Grade.KYU), ToyRank(5.001, Grade.KYU)),
    ],
)
def test_is_close(a, b):
    assert a.is_close(b)
    assert b.is_close(a)


@pytest.mark.parametrize(
    "rank",
    [
        ToyRank(nan, Grade.KYU, unknown=True),
        ToyRank(nan, Grade.KYU),
        ToyRank.unknown(),  # level None
        ToyRank.beginner(),  # level None
    ],
)
def test_is_close_follows_math_for_levels_that_are_not_close(rank):
    # Like math.isclose(nan, nan): not close to itself. same_as covers it.
    assert not rank.is_close(rank)
    assert rank.same_as(rank)


def test_is_close_with_infinite_levels():
    assert not ToyRank(inf, Grade.KYU).is_close(ToyRank(-inf, Grade.KYU))
    assert not ToyRank(inf, Grade.KYU).is_close(ToyRank(1e300, Grade.KYU))


@pytest.mark.parametrize(
    ("a", "b"),
    [
        (ToyRank(2.5, Grade.DAN), ToyRank(2.51, Grade.DAN)),
        (ToyRank(1, Grade.KYU), ToyRank(1, Grade.DAN)),
        (ToyRank(1, Grade.DAN), ToyRank(1, Grade.PRO)),
        (ToyRank.unknown(), ToyRank.unknown_pro()),
        (ToyRank.unknown(), ToyRank.beginner()),
        (ToyRank.beginner(), ToyRank(30, Grade.KYU)),
        (ToyRank(5, Grade.KYU), ToyRank(5, Grade.KYU, unknown=True)),
        (Child(5, Grade.KYU), Sibling(5, Grade.KYU)),
    ],
)
def test_is_not_close(a, b):
    assert not a.is_close(b)
    assert not b.is_close(a)


def test_is_close_is_false_for_values_that_are_not_ranks():
    assert not ToyRank(5, Grade.KYU).is_close(5)
    assert not ToyRank(5, Grade.KYU).is_close("5k")
    assert not ToyRank(5, Grade.KYU).is_close(None)


def test_is_close_tolerances():
    a, b = ToyRank(2.5, Grade.DAN), ToyRank(2.6, Grade.DAN)
    assert not a.is_close(b)
    assert a.is_close(b, abs_tol=0.2)
    assert not ToyRank(2.5, Grade.DAN).is_close(
        ToyRank(2.504, Grade.DAN), abs_tol=0
    )


def test_is_close_has_no_relative_tolerance():
    with pytest.raises(TypeError):
        ToyRank(2.5, Grade.DAN).is_close(ToyRank(2.6, Grade.DAN), rel_tol=0.05)


@pytest.mark.parametrize("level", [0, 1, 9, 30, 1000])
def test_is_close_counts_the_same_difference_at_any_level(level):
    a = ToyRank(level, Grade.KYU)
    assert a.is_close(ToyRank(level + 0.004, Grade.KYU))
    assert not a.is_close(ToyRank(level + 0.006, Grade.KYU))


def test_from_str_rejects_non_str():
    with pytest.raises(RankTypeError):
        ToyRank.from_str(5)


def test_from_str_rejects_invalid_text():
    with pytest.raises(RankValueError):
        ToyRank.from_str("noob")


def test_from_str_chains_a_type_error_from_traditional():
    class NoPro(ToyRank):
        @classmethod
        def traditional(cls, level, grade):
            if to_grade(grade) is Grade.PRO:
                raise RankTypeError("this implementation has no pro ranks")
            return super().traditional(level, grade)

    with pytest.raises(RankValueError) as info:
        NoPro.from_str("2p")
    assert isinstance(info.value.__cause__, RankTypeError)


# Contract checker on broken implementations

def broken(**overrides):
    """A subclass of ToyRank with some classmethods replaced."""
    namespace = {name: classmethod(fn) for name, fn in overrides.items()}
    return type("Broken", (ToyRank,), namespace)


def test_checker_rejects_a_class_that_is_not_a_rank():
    with pytest.raises(RankError):
        check_rank_contract(int)


def test_checker_rejects_an_abstract_class():
    with pytest.raises(RankError, match="abstract"):
        check_rank_contract(Partial)


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"unknown_pro": lambda cls: cls(None, Grade.DAN, unknown=True)}, "unknown_pro\\(\\).grade"),
        ({"unknown": lambda cls: cls(None, Grade.PRO, unknown=True)}, "unknown\\(\\).grade"),
        ({"unknown_pro": lambda cls: cls(0, Grade.PRO, unknown=True)}, "same level"),
        ({"unknown": lambda cls: cls(None, None)}, "unknown\\(\\).is_unknown"),
        ({"beginner": lambda cls: cls(None, Grade.KYU, unknown=True)}, "beginner\\(\\).is_unknown"),
        ({"traditional": lambda cls, level, grade: cls(None, to_grade(grade))}, "level and a grade"),
    ],
)
def test_checker_rejects_broken_conventions(overrides, message):
    with pytest.raises(RankError, match=message):
        check_rank_contract(broken(**overrides))


def test_checker_rejects_unstable_special_ranks():
    calls = count()

    def beginner(cls):
        return cls(None, Grade.KYU if next(calls) % 2 else Grade.DAN)

    with pytest.raises(RankError, match="same rank on every call"):
        check_rank_contract(broken(beginner=beginner))


def test_checker_rejects_a_special_rank_that_is_not_the_same_as_itself():
    def same_as(self, other):
        return False

    with pytest.raises(RankError, match="same rank on every call"):
        check_rank_contract(
            type("Broken", (ToyRank,), {"same_as": same_as})
        )


def test_checker_reports_special_ranks_that_cannot_be_built():
    def beginner(cls):
        raise ValueError("boom")

    with pytest.raises(RankError, match="cannot be built") as info:
        check_rank_contract(broken(beginner=beginner))
    assert isinstance(info.value.__cause__, ValueError)


def test_checker_rejects_a_text_that_does_not_round_trip():
    def __str__(self):
        return "zzz"

    with pytest.raises(RankError, match="from_str"):
        check_rank_contract(type("Broken", (ToyRank,), {"__str__": __str__}))


def test_checker_rejects_a_repr_that_is_not_python_for_the_rank():
    def __repr__(self):
        return "<rank>"

    with pytest.raises(RankError, match="repr"):
        check_rank_contract(type("Broken", (ToyRank,), {"__repr__": __repr__}))
