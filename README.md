# baduktypes

Typed building blocks for Go (Baduk/Weiqi) software: ranks, game results and combinatorics helpers. No runtime dependencies.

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
| `baduktypes.abc` | `RankABC`, `GameResultABC` |
| `baduktypes.exceptions` | `BadukTypesError` and all specific errors |

## Development

```
uv sync
uv run pytest
```
