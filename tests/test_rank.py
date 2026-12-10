from math import inf, isnan

import pytest

from baduktypes import (
    Grade,
    InvalidRankError,
    Rank,
    RankError,
    RankScale,
    RankTypeError,
    RankValueError,
)


@pytest.mark.parametrize("text", ["5k", "3d", "2p", "2.5k"])
def test_parse_and_str_round_trip(text):
    assert str(Rank(text)) == text


@pytest.mark.parametrize(
    ("text", "level", "grade"),
    [("5k", 5, Grade.KYU), ("3d", 3, Grade.DAN), ("2p", 2, Grade.PRO)],
)
def test_traditional_matches_parsed(text, level, grade):
    assert Rank(text) == Rank(level, grade) == Rank.traditional(level, grade)


def test_grade_accepts_symbol():
    assert Rank(2, "d") == Rank("2d")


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
    assert hash(Rank("1d")) == hash(Rank(1, Grade.DAN))


def test_comparison_with_other_types_raises_type_error():
    with pytest.raises(TypeError):
        Rank("1d") < 3


def test_canonical_constants():
    assert Rank.SHODAN == Rank("1d")
    assert Rank.SHODAN_PRO == Rank("1p")
    assert Rank.BEGINNER_TRADITIONAL == Rank("30k")
    assert isnan(Rank.UNKNOWN.scale.number)


@pytest.mark.parametrize("text", ["?", "-", "unknown", ""])
def test_unknown_strings(text):
    assert Rank.from_str(text) is Rank.UNKNOWN


def test_invalid_string_raises_value_error():
    with pytest.raises(RankValueError):
        Rank("Noob")


def test_invalid_grade_raises_type_error():
    with pytest.raises(RankTypeError):
        Rank(1, "expert")


def test_infinite_dan_is_rejected():
    with pytest.raises(InvalidRankError):
        Rank("1d") + inf


def test_exception_hierarchy():
    assert issubclass(InvalidRankError, RankValueError)
    assert issubclass(RankValueError, (RankError, ValueError))
    assert issubclass(RankTypeError, (RankError, TypeError))


def test_scale_is_ordered_with_pro_above_amateur():
    assert RankScale(pro_rank=False, number=100) < RankScale(pro_rank=True, number=0)