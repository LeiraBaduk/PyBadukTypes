from dataclasses import replace
from decimal import Decimal
from fractions import Fraction
from math import inf, isnan, nan

import pytest

from baduktypes import (
    Grade,
    InvalidRankError,
    Rank,
    RankError,
    RankScale,
    RankTypeError,
    RankValueError,
    check_rank_contract,
)


@pytest.mark.parametrize("text", ["5k", "3d", "2p", "2.5k"])
def test_parse_and_str_round_trip(text):
    assert str(Rank(text)) == text


@pytest.mark.parametrize(
    ("text", "level", "grade"),
    [("5k", 5, Grade.KYU), ("3d", 3, Grade.DAN), ("2p", 2, Grade.PRO)],
)
def test_traditional_matches_parsed(text, level, grade):
    assert Rank(text) == Rank.traditional(level, grade)


def test_grade_accepts_symbol():
    assert Rank.traditional(2, "d") == Rank("2d")


def test_ordering_across_grades():
    assert Rank("5k") < Rank("1k") < Rank("1d") < Rank("1p")


def test_increment_crosses_from_kyu_to_dan():
    assert Rank("1k") + 1 == Rank("1d")
    assert Rank("5k") + 1 == Rank("4k")


def test_difference_between_same_scale_ranks():
    assert Rank("1d") - Rank("1k") == 1


def test_difference_between_pro_and_amateur_is_nan():
    assert isnan(Rank("1p") - Rank("1d"))


def test_hash_is_consistent_with_equality():
    assert hash(Rank("1d")) == hash(Rank.traditional(1, Grade.DAN))


def test_comparison_with_other_types_raises_type_error():
    with pytest.raises(TypeError):
        Rank("1d") < 3


def test_derived_constants():
    assert Rank.shodan() == Rank("1d")
    assert Rank.shodan_pro() == Rank("1p")
    assert Rank.beginner_traditional() == Rank("30k")


def test_constants_are_cached():
    assert Rank.shodan() is Rank.shodan()
    assert Rank.unknown() is Rank.unknown()
    assert Rank.beginner() is Rank.beginner()


def test_special_ranks():
    assert Rank.unknown().is_unknown
    assert isnan(Rank.unknown().scale.number)
    assert Rank.unknown_pro().is_unknown
    assert Rank.unknown_pro().grade is Grade.PRO
    assert not Rank.beginner().is_unknown
    assert not Rank("5k").is_unknown


@pytest.mark.parametrize("make", [Rank.unknown, Rank.unknown_pro])
def test_unknown_is_not_equal_to_itself_like_nan(make):
    # Rank follows nan strictly (#2): no rank is equal to an unknown rank.
    rank = make()
    assert rank is make()
    assert not rank == rank
    assert rank != rank


@pytest.mark.parametrize("pro_rank", [False, True])
def test_unknown_instances_are_not_deduplicated_like_nan(pro_rank):
    # Instances built from a scale are distinct objects, like two nan values.
    a = Rank.from_scale(RankScale(pro_rank))
    b = Rank.from_scale(RankScale(pro_rank))
    assert a is not b
    assert a != b
    assert len({a, b}) == 2
    assert a not in [b]


@pytest.mark.parametrize(
    ("level", "grade", "expected"),
    [
        (nan, "k", Rank.unknown),
        (nan, "d", Rank.unknown),
        (nan, Grade.KYU, Rank.unknown),
        (nan, "p", Rank.unknown_pro),
        (nan, Grade.PRO, Rank.unknown_pro),
    ],
)
def test_traditional_with_nan_level_returns_the_cached_unknown(level, grade, expected):
    assert Rank.traditional(level, grade) is expected()


@pytest.mark.parametrize("text", ["?k", "?d"])
def test_unknown_amateur_strings_return_the_cached_unknown(text):
    assert Rank(text) is Rank.unknown()


def test_unknown_pro_string_returns_the_cached_unknown_pro():
    assert Rank("?p") is Rank.unknown_pro()


def test_containers_find_the_same_unknown_object():
    unknown = Rank.unknown()
    assert unknown in [unknown]
    assert len({unknown, unknown}) == 1


@pytest.mark.parametrize("text", ["?", "-", "unknown", ""])
def test_unknown_strings(text):
    assert Rank.from_str(text) is Rank.unknown()


@pytest.mark.parametrize(
    ("rank", "text"),
    [(Rank.unknown(), "?"), (Rank.unknown_pro(), "?p"), (Rank.beginner(), "BC")],
)
def test_str_of_special_ranks(rank, text):
    assert str(rank) == text


def test_repr():
    assert repr(Rank("5k")) == "Rank.traditional(5, Grade.KYU)"


def test_derived_comparisons():
    assert Rank("1d") <= Rank("1d")
    assert Rank("1k") <= Rank("1d")
    assert Rank("1d") > Rank("1k")
    assert Rank("1d") >= Rank("1d")
    assert not Rank("1d") > Rank("1d")


def test_sorting_key_places_unknown_ranks_first():
    ranks = [
        Rank("1p"),
        Rank("1d"),
        Rank.unknown_pro(),
        Rank("5k"),
        Rank.unknown(),
        Rank.beginner(),
        Rank("9p"),
        Rank("2d"),
    ]
    ordered = sorted(ranks, key=Rank.sorting_key)
    assert ordered == [
        Rank.unknown(),
        Rank.unknown_pro(),
        Rank.beginner(),
        Rank("5k"),
        Rank("1d"),
        Rank("2d"),
        Rank("1p"),
        Rank("9p"),
    ]


def test_sorting_key_is_deterministic_with_repeated_unknowns():
    ranks = [Rank("1d"), Rank.unknown(), Rank("5k"), Rank.unknown()]
    ordered = sorted(ranks, key=Rank.sorting_key)
    assert [r.is_unknown for r in ordered] == [True, True, False, False]
    assert ordered[2:] == [Rank("5k"), Rank("1d")]


def test_sorting_key_matches_comparison_for_known_ranks():
    known = [Rank("3k"), Rank("1d"), Rank("1p"), Rank.beginner(), Rank("2d")]
    assert sorted(known) == sorted(known, key=Rank.sorting_key)


def test_from_str_rejects_non_str():
    with pytest.raises(RankTypeError):
        Rank.from_str(5)


def test_rank_follows_the_contract():
    assert check_rank_contract(Rank) is Rank


def test_invalid_string_raises_value_error():
    with pytest.raises(RankValueError):
        Rank("Noob")


def test_invalid_grade_raises_type_error():
    with pytest.raises(RankTypeError):
        Rank.traditional(1, "expert")


def test_constructor_accepts_a_scale():
    scale = RankScale(False, 2)
    assert Rank(scale) == Rank.from_scale(scale) == Rank("3d")


@pytest.mark.parametrize("value", [5, 2.5, True, None, Grade.DAN])
def test_constructor_rejects_values_that_are_not_scale_or_str(value):
    with pytest.raises(RankTypeError):
        Rank(value)


def test_constructor_no_longer_accepts_level_and_grade():
    with pytest.raises(TypeError):
        Rank(1, "d")

def test_infinite_dan_is_rejected():
    with pytest.raises(InvalidRankError):
        Rank("1d") + inf


def test_exception_hierarchy():
    assert issubclass(InvalidRankError, RankValueError)
    assert issubclass(RankValueError, (RankError, ValueError))
    assert issubclass(RankTypeError, (RankError, TypeError))


def test_scale_is_ordered_with_pro_above_amateur():
    assert RankScale(pro_rank=False, number=100) < RankScale(pro_rank=True, number=0)

@pytest.mark.parametrize(
    ("scale", "expected"),
    [
        (RankScale(), True),
        (RankScale(pro_rank=True), True),
        (RankScale(False, 0), False),
        (RankScale(False, -inf), False),
        (RankScale(True, 3), False),
    ],
)
def test_scale_isnan(scale, expected):
    assert scale.isnan is expected

@pytest.mark.parametrize("number", [3, 2.5, Fraction(1, 3), -inf, nan])
def test_scale_accepts_any_real_number(number):
    assert RankScale(False, number).number is number


@pytest.mark.parametrize(
    "number", [True, False, "3", None, 1 + 2j, Decimal("2.5")]
)
def test_scale_rejects_number_that_is_not_real_or_is_bool(number):
    with pytest.raises(RankTypeError):
        RankScale(False, number)


@pytest.mark.parametrize("pro_rank", [1, 0, "yes", None])
def test_scale_rejects_pro_rank_that_is_not_bool(pro_rank):
    with pytest.raises(RankTypeError):
        RankScale(pro_rank, 0)


def test_replace_runs_the_type_guards():
    scale = RankScale(False, 0)
    with pytest.raises(RankTypeError):
        replace(scale, number="x")
    with pytest.raises(RankTypeError):
        replace(scale, pro_rank="yes")

@pytest.mark.parametrize("grade", ["k", "d", "p"])
@pytest.mark.parametrize("level", ["3", None, [1], 1 + 2j, Decimal("2.5")])
def test_traditional_rejects_level_that_is_not_real(level, grade):
    with pytest.raises(RankTypeError):
        Rank.traditional(level, grade)


def test_traditional_arithmetic_error_keeps_its_cause():
    with pytest.raises(RankTypeError) as info:
        Rank.traditional("3", "d")
    assert isinstance(info.value.__cause__, TypeError)
