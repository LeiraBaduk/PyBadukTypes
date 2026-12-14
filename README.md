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

## Sorting ranks

An unknown `Rank` has a `nan` scale number, so ordering comparisons with it are always `False`. Do not mix unknown ranks in a plain `sorted`. To sort a list that may contain them, use `Rank.sorting_key`, which places unknown ranks first:

```python
sorted(ranks, key=Rank.sorting_key)
```

## Development

```
uv sync
uv run pytest
```
