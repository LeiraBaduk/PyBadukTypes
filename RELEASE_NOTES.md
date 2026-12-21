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
- Text format of `RankABC` (#17):
  - `from_str` normalizes the text (whitespace collapsed to single spaces, stripped, casefolded) and builds `unknown()`, `unknown_pro()`, `beginner()`, `shodan()` and `shodan_pro()` explicitly, never through `traditional`. The accepted texts live in one block at the top of `baduktypes.abc`, and the text of a grade comes from `Grade`.
  - Accepted texts: `?`, `-`, `unknown`, `none`, `null` and the empty text are `unknown()`. `p` and `pro`, with an optional `?`, `? ` or `unknown ` before, are `unknown_pro()`. `bc` and `beginner` are `beginner()`. `shodan` is 1 dan. `shodan p` and `shodan pro` are 1 pro.
  - Breaking: `k` and `kyu` alone no longer mean the beginner, `d` and `dan` alone no longer mean 1 dan, and `p` and `pro` alone mean the unknown pro rank instead of 1 pro. `?k` and `?d` are no longer accepted.
  - A level and a grade (`5k`, `5 kyu`, `2,5d`) must have a level made of ASCII digits with an optional decimal part separated by `.` or `,`. There is no sign, no `nan` or `inf`, no exponent and no thousands separator. `0` is accepted by the parser, and `traditional` decides whether it is valid. Breaking: `-3k` and `+3k` raise `RankValueError`.
  - `str` writes the level with at most two decimals, without trailing zeros and never with an exponent (`0.33k`). `repr` is a faithful representation: Python code that rebuilds the rank, with the canonical `repr` of the level. For the special ranks it is `Rank.unknown()`, `Rank.unknown_pro()` and `Rank.beginner()`.
  - New method `RankABC.is_close(other, *, abs_tol=0.005 + 1e-9)`: whether the levels are close, with the meaning of `math.isclose` and `rel_tol=0` (there is no relative tolerance: the zero of the level is not special). It needs the same `is_unknown` and `grade`, so ranks of different grades are never close. As in `math`, a `nan` level is not close to anything, itself included, and a `None` level is not close either. The default tolerance is the rounding of `str` plus a margin for the error of `float`.
  - Round trips: `eval(repr(rank)).same_as(rank)` is exact, and `from_str(str(rank))` is `is_close` or `same_as` to `rank` from 30 kyu to 9 dan (`same_as` covers levels such as `nan`, `inf` or `None`). `check_rank_contract` checks both for the special ranks and the derived constants.
  - The unknown `Rank` has a `nan` level and follows the behavior of `nan` strictly: it is not equal to any rank, itself included, and two instances are not deduplicated in a `set` (#2). A strict alternative is tracked in #22.
- Enums (#10, #15):
  - `Grade`, `PlayerColor` and `ResultType` are plain `Enum` classes, no longer `StrEnum`. `PlayerColor.BLACK == "b"` is false and the members cannot be ordered with `<`. Use the constructor to convert text: `PlayerColor("b")`.
  - The value of a member is its name in lower case (`PlayerColor.BLACK.value == "black"`). Each member also has a `symbol`: its first alias, or its value when it has none (`"b"`, `"k"`, `"r"`, `"0"`, `"?"`).
  - The constructor accepts the value and any alias, ignoring case: `PlayerColor("B")`, `ResultType("R")` and `Grade("k")` work. `from_symbol` finds a member by its symbol only.
  - The enums are decorated with `@unique` and `global_enum`: a repeated value or alias is an error, and the members are also module-level names of `baduktypes.enums`. Their `repr` is now `baduktypes.enums.BLACK`.
  - New aliases of `ResultType`: `ResultType.JIGO` is `DRAW` and `ResultType.NO_RESULT` is `VOID` (name aliases), and the texts `"jigo"`, `"no result"`, `"no_result"`, `"no-result"` and `"noresult"` are accepted. `GameResult.from_string` accepts them too.
  - Removed `PlayerColor.full_name`, `PlayerColor.order` and `ResultType.full_name`.
  - `GameResult.sgf_string` writes `Void` (it was `VOID`). `GameResult.from_string` still ignores case.
- Ordering of unknown ranks (#14): the behavior of `Rank` does not change. Its unknown ranks keep a `nan` scale number, so ordering with them is not meaningful and users must not mix them in comparisons. New static method `Rank.sorting_key`, a key function for `sorted(ranks, key=Rank.sorting_key)`. Unknown ranks go first. A strict implementation (unknown value `None` and comparisons that raise) may come later as an alternative to `Rank`.
- `Rank` constructor, `pickle`, `copy` and `replace` (#1, #24):
  - `Rank.from_scale` is the canonical constructor. `Rank(scale)` accepts only a `RankScale` or a `str`, and raises `RankTypeError` for anything else. The `Rank(level, grade)` form is removed: use `Rank.traditional(level, grade)`. The parameter is named `scale` so that `dataclasses.replace` can call it.
  - `pickle`, `copy.copy` and `copy.deepcopy` work on `Rank`. The copies return the same object, since a rank is immutable. `pickle` rebuilds a rank with `from_scale`, and an unknown rank with `unknown()` or `unknown_pro()`.
  - `scale` is the only field of the constructor: `level` and `grade` are derived. `dataclasses.replace(rank, scale=...)` and `copy.replace` work, and replacing `level` or `grade` raises `TypeError`.
  - `RankScale` checks its types: `pro_rank` must be a `bool`, and `number` a `numbers.Real` that is not a `bool`. Anything else raises `RankTypeError`. `Decimal` is not a `numbers.Real`, so it is rejected. `dataclasses.replace` runs these checks too.
  - New property `RankScale.isnan`, true when `number` is `nan`.
  - New method `RankABC.same_as(other)`: whether two ranks are the same rank within the implementation, also when `==` cannot say so (two unknown ranks with a `nan` level are the same rank and are not equal). If `a == b`, then `a.same_as(b)`. It is false for ranks of unrelated classes and for objects that are not ranks. An implementation may override it. `check_rank_contract` uses it, and the private `_same_rank` is removed.
  - New method `RankABC.same_as(other)`: whether two ranks are the same rank within the implementation, also when `==` cannot say so (two unknown ranks with a `nan` level are the same rank and are not equal). If `a == b`, then `a.same_as(b)`. It is false for ranks of unrelated classes and for objects that are not ranks. An implementation may override it. `check_rank_contract` uses it, and the private `_same_rank` is removed.
  - `Rank.traditional` raises `RankTypeError` when the level is not a real number, and returns the cached `Rank.unknown()` or `Rank.unknown_pro()` for a `nan` level. So `Rank("?k")`, `Rank("?d")` and `Rank("?p")` currently return the cached unknown ranks and a `set` deduplicates them. That is an implementation detail, not a promise. Their equality does not change: an unknown rank is still not equal to itself (#2).
  - Known limitation: `bool` is an `int`, so `Rank.traditional(True, "d")` is 1 dan and `Rank.traditional(False, "d")` is 1 kyu. It is an easter egg, not supported behavior.
- Levels (#3): `Rank` does not check that a level is valid for its grade, and this is now documented as a known limitation. A level of 0 or less becomes the opposite grade, a dan level between 0 and 1 becomes kyu, and a pro level below 1 is not meaningful. A strict alternative that rejects them is tracked in #22.
- License: MIT.
- Known problems are tracked as GitHub issues.