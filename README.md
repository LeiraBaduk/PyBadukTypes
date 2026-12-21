# baduktypes

Typed building blocks for Go (Baduk/Weiqi) software: ranks and game results. No runtime dependencies.

```
pip install baduktypes
```

```python
from baduktypes import Rank
```

The distribution and the import package are both named `baduktypes`. Requires Python 3.14 or later.

> **Status: pre-alpha (0.0.0).** The API is unstable and there are no releases yet. The first alpha will be 0.1.0.

License: MIT.

## Layout

| Module | Contents |
| --- | --- |
| `baduktypes` | Public API, re-exported from the modules below |
| `baduktypes.rank` | `Rank`, `RankScale` |
| `baduktypes.game_result` | `GameResult` |
| `baduktypes.enums` | `Grade`, `PlayerColor`, `ResultType`, `ScoreType` |
| `baduktypes.abc` | `RankABC`, `GameResultABC`, `check_rank_contract` |
| `baduktypes.exceptions` | `BadukTypesError` and all specific errors |

## Custom ranks

`Rank` is one implementation of `RankABC`. To write your own, inherit from `RankABC` and implement its abstract members. The docstring of `RankABC` describes the contract. `check_rank_contract` is an optional decorator that checks the conventions of the contract when the class is defined:

```python
from baduktypes import RankABC, check_rank_contract

@check_rank_contract
class MyRank(RankABC):
    ...
```

## Building ranks

`Rank.from_scale` is the canonical constructor. `Rank(scale)` takes a `RankScale` or a `str`. To build a rank from a level and a grade, use `Rank.traditional`:

```python
from baduktypes import Rank, RankScale

Rank("3d")
Rank(RankScale(pro_rank=False, number=2))  # 3 dan
Rank.traditional(3, "d")
```

`RankScale.number` accepts any `numbers.Real` that is not a `bool`: `int`, `float`, `Fraction`... (`Decimal` is not a `numbers.Real`).

`Rank` does not check that a level is valid for its grade. A level of 0 or less is read on the scale and becomes the opposite grade (`Rank("0d")` is 1 kyu, `Rank("-3k")` is 4 dan), a dan level between 0 and 1 becomes kyu (`Rank("0.5d")` is 0.5 kyu), and a pro level below 1 is not meaningful. It is a known limitation, not supported behavior: do not rely on it.

A `Rank` is immutable. `pickle`, `copy.copy` and `copy.deepcopy` work (the copies return the same object), and `scale` is its only field, so it is the only one that `dataclasses.replace` and `copy.replace` accept:

```python
from dataclasses import replace

replace(Rank("1d"), scale=Rank("2d").scale)  # 2 dan
replace(Rank("1d"), level=2)                 # TypeError: level is declared with init=False
```

## Unknown ranks

An unknown `Rank` has a `nan` scale number and follows the behavior of `nan` strictly:

- It is not equal to any rank, itself included: `Rank.unknown() == Rank.unknown()` is `False`.
- Two distinct unknown instances have different hashes, so a `set` does not deduplicate them. Containers check identity first, so the same object is still found.
- `Rank.unknown()` and `Rank.unknown_pro()` are cached, and the usual ways of building an unknown rank (`Rank("?")`, `Rank.traditional(nan, "k")`...) return them, so `Rank.traditional(nan, "k") in [Rank.traditional(nan, "d")]` is `True`. This is an implementation detail, not a promise: `pickle`, `replace` and `Rank.from_scale(RankScale())` may give another object.
- To ask whether two ranks are the same rank, unknown ones included, use `same_as`: `Rank.from_scale(RankScale()).same_as(Rank.unknown())` is `True`, while `==` is `False`. It is `False` for ranks of unrelated classes.
- Ordering comparisons with it are always `False`. Do not mix unknown ranks in a plain `sorted`.

To sort a list that may contain unknown ranks, use `Rank.sorting_key`, which places them first:

```python
sorted(ranks, key=Rank.sorting_key)
```

## Development

```
uv sync
uv run pytest
```
