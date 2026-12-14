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
- Enums (#10, #15):
  - `Grade`, `PlayerColor` and `ResultType` are plain `Enum` classes, no longer `StrEnum`. `PlayerColor.BLACK == "b"` is false and the members cannot be ordered with `<`. Use the constructor to convert text: `PlayerColor("b")`.
  - The value of a member is its name in lower case (`PlayerColor.BLACK.value == "black"`). Each member also has a `symbol`: its first alias, or its value when it has none (`"b"`, `"k"`, `"r"`, `"0"`, `"?"`).
  - The constructor accepts the value and any alias, ignoring case: `PlayerColor("B")`, `ResultType("R")` and `Grade("k")` work. `from_symbol` finds a member by its symbol only.
  - The enums are decorated with `@unique` and `global_enum`: a repeated value or alias is an error, and the members are also module-level names of `baduktypes.enums`. Their `repr` is now `baduktypes.enums.BLACK`.
  - New aliases of `ResultType`: `ResultType.JIGO` is `DRAW` and `ResultType.NO_RESULT` is `VOID` (name aliases), and the texts `"jigo"`, `"no result"`, `"no_result"`, `"no-result"` and `"noresult"` are accepted. `GameResult.from_string` accepts them too.
  - Removed `PlayerColor.full_name`, `PlayerColor.order` and `ResultType.full_name`.
  - `GameResult.sgf_string` writes `Void` (it was `VOID`). `GameResult.from_string` still ignores case.
- Ordering of unknown ranks (#14): the behavior of `Rank` does not change. Its unknown ranks keep a `nan` scale number, so ordering with them is not meaningful and users must not mix them in comparisons. New static method `Rank.sorting_key`, a key function for `sorted(ranks, key=Rank.sorting_key)`. Unknown ranks go first. A strict implementation (unknown value `None` and comparisons that raise) may come later as an alternative to `Rank`.
- Unknown ranks (#2): `Rank` overrides the equality and hash of `RankABC`. Two unknown ranks of the same scale are equal and have the same hash, however they were built (`Rank("?k") == Rank("?d") == Rank.unknown()`, and `Rank("?p") == Rank.unknown_pro()`). The unknown `Rank` keeps its `nan` scale number (#14).
- License: MIT.
- Known problems are tracked as GitHub issues.