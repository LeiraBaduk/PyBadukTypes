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

## Unknown ranks

An unknown `Rank` (`"?"`, `"?k"`, `"?p"`...) has a `nan` scale number and follows the behavior of `nan` strictly:

- It is not equal to any rank, itself included: `Rank.unknown() == Rank.unknown()` is `False`.
- Two unknown instances have different hashes, so a `set` does not deduplicate them. Containers check identity first, so the same object is still found: `Rank.unknown()` is cached and `Rank.unknown() in [Rank.unknown()]` is `True`.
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
