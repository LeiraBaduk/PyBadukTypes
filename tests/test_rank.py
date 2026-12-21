import copy
import pickle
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


@pytest.mark.parametrize(
    ("text", "grade"),
    [
        ("k", Grade.KYU), ("K", Grade.KYU), ("kyu", Grade.KYU),
        ("KYU", Grade.KYU), ("Kyu", Grade.KYU),
        ("d", Grade.DAN), ("D", Grade.DAN), ("dan", Grade.DAN),
        ("DAN", Grade.DAN), ("Dan", Grade.DAN),
        ("p", Grade.PRO), ("P", Grade.PRO), ("pro", Grade.PRO),
        ("PRO", Grade.PRO), ("Pro", Grade.PRO),
    ],
)
def test_traditional_ignores_the_case_of_the_grade(text, grade):
    # #4: the string parser and the traditional constructor must agree.
    assert Rank.traditional(2, text) == Rank.traditional(2, grade)


@pytest.mark.parametrize("text", ["2D", "2d", "2 D", "2Dan", "2 DAN", " 2d "])
def test_traditional_and_parser_agree_on_a_grade_in_any_case(text):
    assert Rank.traditional(2, "D") == Rank(text)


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
def test_traditional_with_nan_level_returns_the_unknown_rank(level, grade, expected):
    rank = Rank.traditional(level, grade)
    assert rank.is_unknown
    assert rank.same_as(expected())


@pytest.mark.parametrize("text", ["?k", "?d"])
def test_unknown_amateur_with_a_grade_is_not_a_valid_string(text):
    # The unknown rank is "?"; the parser does not build it with traditional.
    with pytest.raises(RankValueError):
        Rank(text)


def test_unknown_pro_string_is_the_unknown_pro_rank():
    assert Rank("?p").same_as(Rank.unknown_pro())


def test_unknown_ranks_are_the_same_rank_although_not_equal():
    a = Rank.from_scale(RankScale())
    b = Rank.from_scale(RankScale())
    assert a != b
    assert a.same_as(a)
    assert a.same_as(b)
    assert Rank.traditional(nan, "k").same_as(Rank.traditional(nan, "d"))
    assert Rank("?p").same_as(Rank.unknown_pro())


def test_same_as_tells_unknown_ranks_from_other_ranks():
    assert not Rank.unknown().same_as(Rank.unknown_pro())
    assert not Rank.unknown().same_as(Rank("5k"))
    assert not Rank.unknown().same_as(Rank.beginner())
    assert not Rank("5k").same_as(Rank.unknown())


@pytest.mark.parametrize(
    ("a", "b"),
    [("5k", "5k"), ("1d", "1d"), ("2p", "2p"), ("5k", "4k"), ("1d", "1p")],
)
def test_same_as_matches_equality_for_known_ranks(a, b):
    assert Rank(a).same_as(Rank(b)) == (Rank(a) == Rank(b))


def test_same_as_is_false_for_values_that_are_not_ranks():
    assert not Rank("5k").same_as("5k")
    assert not Rank("5k").same_as(None)


def test_containers_find_the_same_unknown_object():
    unknown = Rank.unknown()
    assert unknown in [unknown]
    assert len({unknown, unknown}) == 1


@pytest.mark.parametrize("text", ["?", "-", "unknown", "none", "null", "", "  "])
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

# pickle, copy and replace (#24)


class SubRank(Rank):
    """A subclass, defined at module level so that it can be pickled."""

    __slots__ = ()


KNOWN_RANKS = [
    Rank("5k"),
    Rank("1d"),
    Rank("2.5d"),
    Rank("3p"),
    Rank.beginner(),
    Rank.traditional(Fraction(7, 2), "k"),
]
UNKNOWN_RANKS = [
    Rank.unknown(),
    Rank.unknown_pro(),
    Rank.from_scale(RankScale()),
    Rank.from_scale(RankScale(pro_rank=True)),
]
ALL_RANKS = KNOWN_RANKS + UNKNOWN_RANKS


def assert_same_rank(copied, original):
    """A known rank is equal to its copy. An unknown rank is not equal to
    anything, so it is only the same rank."""
    assert type(copied) is type(original)
    assert copied.same_as(original)
    assert copied.is_unknown == original.is_unknown
    if not original.is_unknown:
        assert copied == original
        assert hash(copied) == hash(original)


@pytest.mark.parametrize("protocol", range(pickle.HIGHEST_PROTOCOL + 1))
@pytest.mark.parametrize("rank", ALL_RANKS, ids=str)
def test_pickle_round_trip(rank, protocol):
    copied = pickle.loads(pickle.dumps(rank, protocol))
    assert_same_rank(copied, rank)


def test_pickle_keeps_the_level_and_grade_of_a_known_rank():
    copied = pickle.loads(pickle.dumps(Rank("2.5d")))
    assert (copied.level, copied.grade) == (2.5, Grade.DAN)
    assert copied.scale == RankScale(False, 1.5)


@pytest.mark.parametrize("rank", ALL_RANKS, ids=str)
def test_copy_and_deepcopy(rank):
    assert_same_rank(copy.copy(rank), rank)
    assert_same_rank(copy.deepcopy(rank), rank)


def test_copy_and_deepcopy_return_the_same_object():
    rank = Rank("5k")
    assert copy.copy(rank) is rank
    assert copy.deepcopy(rank) is rank


def test_deepcopy_of_a_container_with_ranks():
    ranks = [Rank("5k"), Rank.unknown(), Rank("1d")]
    copied = copy.deepcopy(ranks)
    assert all(c.same_as(r) for c, r in zip(copied, ranks, strict=True))


@pytest.mark.parametrize("rank", [SubRank("3d"), SubRank.unknown()], ids=str)
def test_subclasses_keep_their_class(rank):
    assert_same_rank(pickle.loads(pickle.dumps(rank)), rank)
    assert_same_rank(copy.deepcopy(rank), rank)


@pytest.mark.parametrize("replace_function", [replace, copy.replace])
def test_replace_the_scale(replace_function):
    assert replace_function(Rank("1d"), scale=Rank("2d").scale) == Rank("2d")
    assert replace_function(Rank("5k"), scale=RankScale(True, 0)) == Rank("1p")


@pytest.mark.parametrize("replace_function", [replace, copy.replace])
def test_replace_from_and_to_an_unknown_rank(replace_function):
    known = replace_function(Rank.unknown(), scale=Rank("1d").scale)
    assert known == Rank("1d")
    unknown = replace_function(Rank("1d"), scale=RankScale())
    assert unknown.is_unknown
    assert unknown.same_as(Rank.unknown())


@pytest.mark.parametrize("rank", ALL_RANKS, ids=str)
def test_replace_without_changes(rank):
    assert_same_rank(replace(rank), rank)


@pytest.mark.parametrize("field", ["level", "grade"])
def test_replace_rejects_derived_fields(field):
    with pytest.raises(TypeError, match="init=False"):
        replace(Rank("1d"), **{field: 3})


@pytest.mark.parametrize("scale", [5, 2.5, None, Grade.DAN])
def test_replace_checks_the_type_of_the_scale(scale):
    with pytest.raises(RankTypeError):
        replace(Rank("1d"), scale=scale)


def test_replace_keeps_the_class():
    assert type(replace(SubRank("1d"), scale=Rank("2d").scale)) is SubRank


def test_rank_fields():
    from dataclasses import fields

    assert [(f.name, f.init) for f in fields(Rank)] == [
        ("level", False),
        ("grade", False),
        ("scale", True),
    ]
