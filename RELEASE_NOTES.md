# Release notes

## 0.0.0 (pre-alpha, unreleased)

Initial state of the repository. There is no tag or release for this version; the first release will be the alpha 0.1.0.

- Extracted from Jubango Blues: `Rank`, `RankScale`, `Grade`, `GameResult`, `PlayerColor`, `ResultType`, `ScoreType` and the abstract bases `RankABC` and `GameResultABC`.
- All exceptions live in `baduktypes.exceptions`, derive from `BadukTypesError` and are re-exported at the top level.
- Fixed: `GameResult.sgf_string` now includes the `+` separator (`B+3.5`, `W+R`).
- `RankABC` contract (#16):
  - The class constants are now classmethods: `Rank.SHODAN` is `Rank.shodan()`, and likewise `shodan_pro()`, `beginner_traditional()`, `unknown()`, `unknown_pro()` and `beginner()`. The derived ones are cached with `functools.cache`.
  - Implementations provide `traditional`, `unknown()`, `unknown_pro()`, `beginner()`, the properties `level`, `grade` and `is_unknown`, `__lt__`, `__add__` and `__sub__`.
  - `RankABC` provides equality and hash (from `is_unknown`, `level` and `grade`), `<=`, `>` and `>=` (built from `__lt__`), `str`, `repr` and the default parser `from_str`.
  - `RankABC` is no longer a dataclass, and it no longer computes anything when a subclass is defined.
  - New optional decorator `check_rank_contract` that checks the conventions of the contract.
  - `from_str` raises `RankTypeError` when its argument is not a `str`.
  - Known issue: the unknown `Rank` has a `nan` level, so it is no longer equal to itself (#2).
- License: MIT.
- Known problems are tracked as GitHub issues.