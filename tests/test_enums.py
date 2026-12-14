import enum

import pytest

from baduktypes import Grade, PlayerColor, ResultType
from baduktypes.enums import _AliasedEnum, _AliasName, _unique

ENUMS = [Grade, PlayerColor, ResultType]


@pytest.mark.parametrize("enum", ENUMS)
def test_members_are_plain_enums_with_casefold_name_as_value(enum):
    for member in enum:
        assert not isinstance(member, str)
        assert member.value == member.name.casefold()


@pytest.mark.parametrize("enum", ENUMS)
def test_symbols_are_unique_and_do_not_clash_with_values(enum):
    symbols = [member.symbol for member in enum]
    values = [member.value for member in enum]
    assert len(set(symbols)) == len(symbols)
    for member in enum:
        assert enum(member.symbol) is member
        assert enum(member.value) is member
        assert enum(member.value.upper()) is member
        assert enum.from_symbol(member.symbol.upper()) is member
    assert issubclass(enum, _AliasedEnum)
    assert len(set(values)) == len(values)


@pytest.mark.parametrize(
    ("enum", "symbols"),
    [
        (Grade, {"k": Grade.KYU, "d": Grade.DAN, "p": Grade.PRO}),
        (PlayerColor, {"b": PlayerColor.BLACK, "w": PlayerColor.WHITE}),
        (
            ResultType,
            {
                "r": ResultType.RESIGN,
                "t": ResultType.TIME,
                "f": ResultType.FORFEIT,
                "0": ResultType.DRAW,
                "?": ResultType.UNKNOWN,
            },
        ),
    ],
)
def test_symbols(enum, symbols):
    for text, member in symbols.items():
        assert member.symbol == text
        assert enum.from_symbol(text) is member


def test_symbol_defaults_to_value():
    assert ResultType.SCORE.symbol == "score"
    assert ResultType.VOID.symbol == "void"


@pytest.mark.parametrize("enum", ENUMS)
@pytest.mark.parametrize("text", ["", "x", "blackish"])
def test_unknown_text_raises_value_error(enum, text):
    with pytest.raises(ValueError):
        enum(text)
    with pytest.raises(ValueError):
        enum.from_symbol(text)


@pytest.mark.parametrize("value", [None, 1, 1.5, ["b"]])
def test_non_text_raises_value_error(value):
    with pytest.raises(ValueError):
        PlayerColor(value)
    with pytest.raises(ValueError):
        PlayerColor.from_symbol(value)


def test_from_symbol_ignores_values_that_are_not_symbols():
    with pytest.raises(ValueError):
        PlayerColor.from_symbol("black")


def test_enum_accepts_members():
    assert PlayerColor(PlayerColor.BLACK) is PlayerColor.BLACK


def test_enums_do_not_compare_equal_to_text():
    assert PlayerColor.BLACK != "b"
    assert PlayerColor.BLACK != "black"
    with pytest.raises(TypeError):
        PlayerColor.BLACK < PlayerColor.WHITE


@pytest.mark.parametrize(
    ("member", "score", "expected"),
    [
        (ResultType.SCORE, 3.5, "3.5"),
        (ResultType.SCORE, 10, "10"),
        (ResultType.RESIGN, None, "R"),
        (ResultType.TIME, None, "T"),
        (ResultType.FORFEIT, None, "F"),
        (ResultType.DRAW, None, "0"),
        (ResultType.VOID, None, "Void"),
        (ResultType.UNKNOWN, None, "?"),
    ],
)
def test_result_type_sgf_format(member, score, expected):
    assert member.sgf_format(score) == expected

@pytest.mark.parametrize("enum", ENUMS)
def test_values_and_symbols_are_casefolded(enum):
    for member in enum:
        assert member.value == member.value.casefold()
        assert member.symbol == member.symbol.casefold()


def test_sgf_format_of_score_requires_a_score():
    with pytest.raises(ValueError):
        ResultType.SCORE.sgf_format()
    assert ResultType.RESIGN.sgf_format(3.5) == "R"


@pytest.mark.parametrize("enum", ENUMS)
def test_enums_are_exported_to_the_module(enum):
    from baduktypes import enums

    for member in enum:
        assert getattr(enums, member.name) is member


def test_symbol_conflicts_are_not_silent():
    with pytest.raises(ValueError):

        @_unique
        class Repeated(_AliasedEnum):
            A = enum.auto(), "x"
            B = enum.auto(), "X"

    with pytest.raises(ValueError):

        @_unique
        class ClashWithValue(_AliasedEnum):
            A = enum.auto(), "b"
            B = enum.auto()


# Every text that the original enums of Jubango Blues accepted, by name or by
# value (``case_insensitive_strenum_lookup``) and by the grade table of
# ``RankABC.from_str``, must keep working.
LEGACY_TEXTS = {
    PlayerColor: {
        "b": PlayerColor.BLACK,
        "black": PlayerColor.BLACK,
        "w": PlayerColor.WHITE,
        "white": PlayerColor.WHITE,
    },
    Grade: {
        "k": Grade.KYU,
        "kyu": Grade.KYU,
        "d": Grade.DAN,
        "dan": Grade.DAN,
        "p": Grade.PRO,
        "pro": Grade.PRO,
    },
    ResultType: {
        "score": ResultType.SCORE,
        "r": ResultType.RESIGN,
        "resign": ResultType.RESIGN,
        "t": ResultType.TIME,
        "time": ResultType.TIME,
        "f": ResultType.FORFEIT,
        "forfeit": ResultType.FORFEIT,
        "0": ResultType.DRAW,
        "draw": ResultType.DRAW,
        "jigo": ResultType.DRAW,
        "void": ResultType.VOID,
        "no result": ResultType.VOID,
        "no_result": ResultType.VOID,
        "no-result": ResultType.VOID,
        "noresult": ResultType.VOID,
        "?": ResultType.UNKNOWN,
        "unknown": ResultType.UNKNOWN,
    },
}


@pytest.mark.parametrize("enum", ENUMS)
def test_legacy_texts_are_still_accepted(enum):
    for text, member in LEGACY_TEXTS[enum].items():
        for variant in (text, text.upper(), text.title()):
            assert enum(variant) is member

def test_name_aliases():
    assert ResultType.JIGO is ResultType.DRAW
    assert ResultType.NO_RESULT is ResultType.VOID
    assert ResultType["JIGO"] is ResultType.DRAW
    assert ResultType.JIGO.name == "DRAW"
    assert list(ResultType).count(ResultType.DRAW) == 1


def test_declared_name_aliases_are_allowed_by_unique():
    @_unique
    class Declared(_AliasedEnum):
        A = enum.auto(), _AliasName("B")

    assert Declared.B is Declared.A
    assert Declared("b") is Declared.A


def test_name_aliases_are_value_aliases_and_do_not_change_the_symbol():
    assert ResultType("jigo") is ResultType.DRAW
    assert ResultType.DRAW.symbol == "0"
    assert ResultType.NO_RESULT.symbol == "void"