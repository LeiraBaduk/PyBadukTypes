import baduktypes
from baduktypes import abc, enums, exceptions


def test_all_names_are_importable():
    for name in baduktypes.__all__:
        assert hasattr(baduktypes, name), name


def test_public_exceptions_are_reexported_at_top_level():
    for name in exceptions.__dict__:
        if name.endswith("Error"):
            assert name in baduktypes.__all__, name


def test_submodules_share_objects_with_top_level():
    assert abc.RankABC is baduktypes.RankABC
    assert abc.GameResultABC is baduktypes.GameResultABC
    assert enums.Grade is baduktypes.Grade


def test_no_version_attribute():
    assert not hasattr(baduktypes, "__version__")