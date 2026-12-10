# Release notes

## 0.0.0 (pre-alpha, unreleased)

Initial state of the repository. There is no tag or release for this version; the first release will be the alpha 0.1.0.

- Extracted from Jubango Blues: `Rank`, `RankScale`, `Grade`, `GameResult`, `PlayerColor`, `ResultType`, `ScoreType` and the abstract bases `RankABC` and `GameResultABC`.
- All exceptions live in `baduktypes.exceptions`, derive from `BadukTypesError` and are re-exported at the top level.
- Fixed: `GameResult.sgf_string` now includes the `+` separator (`B+3.5`, `W+R`).
- License: MIT.
- Known problems are tracked as GitHub issues.