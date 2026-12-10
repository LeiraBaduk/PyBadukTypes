import pytest

from baduktypes import (
    GameResult,
    InvalidGameResultError,
    InvalidGameResultValueError,
    PlayerColor,
    ResultType,
)


def test_score_win():
    result = GameResult.from_string("B+3.5")
    assert result.winner is PlayerColor.BLACK
    assert result.result_type is ResultType.SCORE
    assert result.score == 3.5


@pytest.mark.parametrize(
    ("text", "winner", "result_type"),
    [
        ("W+R", PlayerColor.WHITE, ResultType.RESIGN),
        ("B+T", PlayerColor.BLACK, ResultType.TIME),
        ("blAck+f", PlayerColor.BLACK, ResultType.FORFEIT),
        ("B+", PlayerColor.BLACK, ResultType.UNKNOWN),
    ],
)
def test_non_score_wins(text, winner, result_type):
    result = GameResult.from_string(text)
    assert result.winner is winner
    assert result.result_type is result_type
    assert result.score is None


@pytest.mark.parametrize(
    ("text", "expected"),
    [("0", GameResult.DRAW), ("void", GameResult.VOID), ("?", GameResult.UNKNOWN), ("", GameResult.UNKNOWN)],
)
def test_results_without_winner(text, expected):
    assert GameResult.from_string(text) == expected
    assert GameResult.from_string(text).winner is None


def test_aliases_of_canonical_constants():
    assert GameResult.JIGO is GameResult.DRAW
    assert GameResult.NO_RESULT is GameResult.VOID


def test_from_sgf_spec_accepts_strings():
    assert GameResult.from_sgf_spec("b", plus=3.5) == GameResult.from_string("B+3.5")


@pytest.mark.parametrize("text", ["X+1", "B+0", "B+inf", "B+-3"])
def test_invalid_strings_raise_value_error(text):
    with pytest.raises(InvalidGameResultValueError):
        GameResult.from_string(text)


def test_value_error_is_both_game_result_error_and_value_error():
    with pytest.raises(InvalidGameResultError) as info:
        GameResult.from_string("X+1")
    assert isinstance(info.value, ValueError)


def test_player_color_order():
    assert (PlayerColor.BLACK.order, PlayerColor.WHITE.order) == (0, 1)


@pytest.mark.parametrize("text", ["B+3.5", "W+R", "B+T", "B+", "0", "VOID", "?"])
def test_sgf_string_round_trip(text):
    assert GameResult.from_string(text).sgf_string == text