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


@pytest.mark.parametrize("text", ["?k", "?d", "?p"])
def test_unknown_instances_are_not_deduplicated_like_nan(text):
    assert Rank(text) != Rank(text)
    assert len({Rank(text), Rank(text)}) == 2
    assert Rank(text) not in [Rank(text)]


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