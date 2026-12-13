# AGENTS.md

`baduktypes` is a typed Python library with building blocks for Go (Baduk/Weiqi) software: ranks (`Rank`, `RankScale`, `Grade`), game results (`GameResult`, `PlayerColor`, `ResultType`) and their exceptions. It has no runtime dependencies. It is meant for other developers.

Status: pre-alpha, version `0.0.0`. The API is unstable. There are no tags or releases until the alpha `0.1.0`.

## Language

This is a public repository. Documentation, code comments, docstrings, commit messages, PR descriptions and new issues are written in English.

## Stack and commands (PowerShell, Windows)

- Python >= 3.14, managed with `uv`. Build backend: `uv_build`. Runtime dependencies: none. Dev group: `pytest`. Do not add or remove dependencies without asking.
- Environment: `.venv`. Run with `uv run ...` or `.\.venv\Scripts\python.exe`. `uv` writes to stderr: that is not a failure.
- Tests: `uv run pytest`. While developing, run only the tests that cover the change (`uv run pytest tests/test_rank.py -k name`).
- Build: `uv build` (creates `dist/`, which is git-ignored).
- Separate commands with `;`, not `&&`.

## Structure

```
src/baduktypes/
  __init__.py      public API: re-exports everything below
  enums.py         Grade, PlayerColor, ResultType, ScoreType
  exceptions.py    BadukTypesError and every specific exception
  abc.py           RankABC, GameResultABC, check_rank_contract
  rank.py          RankScale, Rank
  game_result.py   GameResult
  _utils.py        private helpers
  py.typed         marks the package as typed
tests/             pytest, one file per area
```

## Conventions

- Strict typing in new code. The package ships `py.typed`.
- The public API is whatever `baduktypes.__all__` lists. Every public exception is defined in `exceptions.py` and re-exported at the top level.
- Imports go one way: `enums` and `exceptions`, then `abc`, then `rank` and `game_result`. No cycles. `_utils.py` is private.
- The version lives only in `pyproject.toml` (and `uv.lock`). There is no `__version__`.
- No secrets, tokens or personal data in the repo. Never commit `.venv`, `dist` or caches.
- Before pushing to `main`: review the version (`pyproject.toml`), `README.md` and `RELEASE_NOTES.md`, and update them in the same change when needed.
- Every behavior change comes with a test. Bugs get a regression test.

## Issues: types, fields and labels

Types and fields are defined at the `LeiraBaduk` account level and apply to every repo. Anything a type or field already says is not repeated with a label.

- **Types:**
  - **Feature:** new functionality, or an improvement to an existing one.
  - **Bug:** unexpected behavior or error.
  - **Decision:** an ambiguity the maintainer has to resolve. It has no Priority or Effort.
  - **Task:** a sub-issue of a large Feature or Bug, only created once the parent is in progress.
- **Fields** (Feature, Bug and Task):

  | Field | Values | When it is set |
  |---|---|---|
  | Priority | Urgent, High, Medium, Low, Optional | When the issue is created |
  | Effort | Very High, High, Medium, Low | When the issue is created. High-level estimate of the cost |
  | Change | Major, Minor, Patch | When the work starts. Semver kind of change |
  | Target release | Text `vX.Y.Z++` | When the work starts. The release after the latest published one |
  | Start date, End date, Target date | Date | Start date when the work starts. Target date only if a date is committed |

- **Labels:** a Feature carries exactly one of `enhancement` (improves something that exists) or `new` (does not exist yet; create the label first if it is missing). Bugs and Decisions carry none. Do not create other labels without asking.
- **Status:** a new issue starts in Backlog. Set it with `gh api -X PATCH repos/LeiraBaduk/PyBadukTypes/issues/N -f "status=In progress"` (also `In review`).
- **Cross references:** issues reference each other by number (`#N`). A Decision that blocks a Bug or Feature is mentioned in both.

### Creating an issue

Use `gh` (already authenticated). Send the type, labels and text as JSON so accents and Markdown survive:

```powershell
# issue.json: {"title": "...", "body": "...", "type": "Bug"}   (UTF-8 without BOM)
gh api repos/LeiraBaduk/PyBadukTypes/issues -X POST --input issue.json
```

Set Priority and Effort with GraphQL, using the issue `node_id` returned by the call above (`query.json` is `{"query": "mutation{...}"}`):

```powershell
gh api graphql -H "GraphQL-Features: issue_fields" --input query.json
```

```
mutation{setIssueFieldValue(input:{issueId:"NODE_ID",issueFields:[
  {fieldId:"IFSS_kgDOAwqBvg",singleSelectOptionId:"PRIORITY_OPTION"},
  {fieldId:"IFSS_kgDOAwqBwQ",singleSelectOptionId:"EFFORT_OPTION"}]}){clientMutationId}}
```

| Field | ID | Options |
|---|---|---|
| Priority | `IFSS_kgDOAwqBvg` | Urgent `IFSSO_kgDOBVNDJQ`, High `IFSSO_kgDOBVNDJg`, Medium `IFSSO_kgDOBVNDJw`, Low `IFSSO_kgDOBVNDKA`, Optional `IFSSO_kgDOBVNRzg` |
| Effort | `IFSS_kgDOAwqBwQ` | Very High `IFSSO_kgDOBVRSCA`, High `IFSSO_kgDOBVNDKQ`, Medium `IFSSO_kgDOBVNDKg`, Low `IFSSO_kgDOBVNDKw` |
| Change | `IFSS_kgDOAwqHbg` | Major `IFSSO_kgDOBVNNHg`, Minor `IFSSO_kgDOBVNNHw`, Patch `IFSSO_kgDOBVNNIA` |
| Target release | `IFT_kgDOAwsesg` | `textValue` |
| Start date | `IFD_kgDOAwqF5A` | `dateValue` (`YYYY-MM-DD`) |
| End date | `IFD_kgDOAwqGFQ` | `dateValue` |
| Target date | `IFD_kgDOAwqBwA` | `dateValue` |

Issue bodies use short sections: `## Description` (or `## Context` for a Decision), `## Example`, `## Requirements` or `## Options`, and `## Notes` when needed.

## Commits and issues

- Conventional style: `feat:`, `fix:`, `docs:`, `test:`, `chore:`, `refactor:`.
- Not every commit needs an issue. If a commit belongs to one or more issues, list them at the end of the title: `fix: restore pickle support (#1)` or `(#1, #9)`. Do not create an issue only to have something to reference.
- Closing words (`Closes #N`) are used when the work is ready to be considered done.

## Versions and releases

- Current version `0.0.0` (pre-alpha, no release). The next milestone is the alpha `0.1.0`. The version stays below `1.0.0` until there is a complete, stable release.
- Each published version needs a new version in `pyproject.toml` and `uv.lock`, and an entry in `RELEASE_NOTES.md`.
- The release workflow is not defined yet. Ask before creating tags, releases or publishing to PyPI.

## Branches and pull requests

- One branch per issue, created from `main` and linked to the issue: `gh issue develop N --base main --name feature/<topic> --checkout`.
- When the work starts: set the status to In progress and fill Change, Target release and Start date.
  - Change: while the version is `0.x`, Major is not used. A change that breaks the API is Minor.
  - Target release: `vX.Y.Z++` from the latest tag. While there are no tags, use `v0.0.0++`.
- When the work is done: open a PR against `main` with `Closes #N` in its description, set the issue to In review and fill End date. The maintainer reviews and merges it.
- Do not push directly to `main`.
