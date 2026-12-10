from dataclasses import dataclass
from math import isfinite
from typing import Self, overload

from ._utils import case_insensitive_strenum_lookup
from .abc import GameResultABC
from .enums import PlayerColor, ResultType, ScoreType
from .exceptions import (
    InvalidGameResultTypeError,
    InvalidGameResultValueError,
)

__all__ = ["GameResult"]


@dataclass(frozen=True, slots=True, init=False)
class GameResult(GameResultABC):
    """
    Immutable representation of a Go game result.

    A game result consists of an optional winner, a result type, and an
    optional score margin. The class validates that all combinations of
    values are logically consistent.

    Valid state combinations
    ------------------------
    +-------------+-------------------------+---------+-----------------+
    | winner      | result_type             | score   | meaning         |
    +=============+=========================+=========+=================+
    | BLACK/WHITE | SCORE                   | > 0     | Win by points   |
    +-------------+-------------------------+---------+-----------------+
    | BLACK/WHITE | RESIGN                  | None    | Win by resign   |
    +-------------+-------------------------+---------+-----------------+
    | BLACK/WHITE | TIME                    | None    | Win on time     |
    +-------------+-------------------------+---------+-----------------+
    | BLACK/WHITE | FORFEIT                 | None    | Win by forfeit  |
    +-------------+-------------------------+---------+-----------------+
    | BLACK/WHITE | UNKNOWN                 | None    | Unspecified win |
    +-------------+-------------------------+---------+-----------------+
    | None        | DRAW                    | 0       | Draw (jigo)     |
    +-------------+-------------------------+---------+-----------------+
    | None        | VOID                    | None    | Void game       |
    +-------------+-------------------------+---------+-----------------+
    | None        | UNKNOWN                 | None    | Unknown result  |
    +-------------+-------------------------+---------+-----------------+

    Examples
    --------
    >>> GameResult.from_string("B+R")
    GameResult.from_sgf_spec(PlayerColor.BLACK,
                             plus=ResultType.RESIGN)

    >>> GameResult.from_string("W+3.5")
    GameResult.from_sgf_spec(PlayerColor.WHITE,
                             plus=3.5)

    >>> GameResult.DRAW
    GameResult.from_sgf_spec(ResultType.DRAW)

    Class Attributes
    ----------------
    DRAW
        Canonical drawn game result.

    JIGO
        Alias for DRAW.

    VOID
        Canonical void game result.

    NO_RESULT
        Alias for VOID.

    UNKNOWN
        Canonical unknown result.
    """

    winner: PlayerColor | None = None
    result_type: ResultType = ResultType.UNKNOWN
    score: ScoreType = None

    @overload
    def __new__(cls, sgf_string: str, /) -> Self: ...

    @overload
    def __new__(
        cls: type[Self],
        spec: PlayerColor | str,
        /,
        *,
        plus: ScoreType | ResultType | None = None,
    ) -> Self: ...

    @overload
    def __new__(
        cls: type[Self],
        spec: ResultType | str,
        /,
    ) -> Self:
        ...
    
    def __new__(
        cls: type[Self],
        arg1: str | PlayerColor | ResultType,
        /,
        *,
        plus: ScoreType | ResultType | str | None = None,
    ) -> Self:
        if plus is not None:
            arg1_pc = case_insensitive_strenum_lookup(
                PlayerColor,
                arg1,
            )
            if arg1_pc is None:
                raise InvalidGameResultTypeError(
                    "plus can only be used if the first argument represents a PlayerColor"
                )
            return cls.from_sgf_spec(arg1_pc, plus=plus)

        if isinstance(arg1, (PlayerColor, ResultType)):
            return cls.from_sgf_spec(arg1)
        
        if isinstance(arg1, str):
            return cls.from_string(arg1)

        raise InvalidGameResultTypeError(
            "Rank expects one of the following arg patterns: "
            "(str,), (PlayerColor | ResultType,) "
            "or (PlayerColor | str, plus: ScoreType | ResultType | str)"
        )
    
    def __init__(
        self: Self,
        arg1: str | PlayerColor | ResultType,
        /,
        *,
        plus: ScoreType | ResultType | str | None = None,
    ) -> None:
        pass
    
    def _validate(self):
        """
        Validate game result invariants.

        Ensures that the winner, result type, and score values are
        individually valid and that their combination represents a
        logically consistent game result.

        Raises
        ------
        InvalidGameResultTypeError
            If any field has an invalid type or value domain.

        InvalidGameResultValueError
            If the combination of fields violates game result rules.
        """
        has_valid_winner = (
            isinstance(self.winner, PlayerColor)
            or self.winner is None
        )
        if not has_valid_winner:
            raise InvalidGameResultTypeError(
                "winner must be a of type PlayerColor"
            )

        has_valid_type = (
            isinstance(self.result_type, ResultType)
            or self.result_type is None
        )
        if not has_valid_type:
            raise InvalidGameResultTypeError(
                "result_type must be a of type ResultType"
            )
        
        has_valid_score = (
            self.score is None
            or (
                isinstance(self.score, int | float)
                and not isinstance(self.score, bool)
                and isfinite(self.score)
                and self.score >= 0
            )
        )      
        if not has_valid_score:
            raise InvalidGameResultTypeError(
                "score value must be a (non-boolean) positive finite real number or None"
            )

        must_have_winner = self.result_type in {
            ResultType.SCORE,
            ResultType.RESIGN,
            ResultType.TIME,
            ResultType.FORFEIT,
        }
        if must_have_winner and self.winner is None:
            raise InvalidGameResultValueError(
                f"{self.result_type.full_name} must have a winner"
            )
        
        mustnt_have_winner = self.result_type in {
            ResultType.DRAW,
            ResultType.VOID,
        }
        if mustnt_have_winner and self.winner is not None:
            raise InvalidGameResultValueError(
                f"{self.result_type.full_name} must not have a winner"
            )
        
        must_have_score = self.result_type in {
            ResultType.SCORE,
            ResultType.DRAW
        }
        if must_have_score and self.score is None:
            raise InvalidGameResultValueError(
                f"{self.result_type.full_name} must have a score value"
            )
        
        mustnt_have_score = not must_have_score

        if mustnt_have_score and self.score is not None:
            raise InvalidGameResultValueError(
                f"{self.result_type.full_name} must not have a score"
            )
        
        if self.result_type == ResultType.SCORE and self.score <= 0:
            raise InvalidGameResultValueError(
                "score result must have a finite positive score value"
            )
        
        if self.result_type == ResultType.DRAW and self.score != 0:
            raise InvalidGameResultValueError(
                "draw result must have a score value of 0"
            )
    
    @property
    def sgf_string(self) -> str:

        if self.winner is None:
            return self.result_type.value.upper()
        
        if self.result_type == ResultType.UNKNOWN:
            return f"{self.winner.value}+".upper()
        
        return (
            self.winner.value
            + "+"
            + self.result_type.sgf_format(self.score)
        ).upper()
    

    def __str__(self) -> str:
        return self.sgf_string
    
    def __repr__(self) -> str:
        spec: str
        plus: str = ""
        if self.winner is not None:
            spec = f"PlayerColor.{self.winner.name}"
            if self.score is not None:
                plus = ResultType.SCORE.sgf_format(self.score)
            elif self.result_type != ResultType.UNKNOWN:
                plus = f"ResultType.{self.result_type.name}"
        else:
            spec = f"ResultType.{self.result_type.name}"
        
        if plus:
            return (
                f"{type(self).__name__}.from_sgf_spec"
                f"({spec}, plus={plus})"
            )
        else:
            return (
                f"{type(self).__name__}.from_sgf_spec"
                f"({spec})"
            )   
            
    
    @classmethod
    def from_sgf_spec(
        cls: type[Self],
        spec: PlayerColor | ResultType | str,
        /,
        *,
        plus: ScoreType | ResultType | str | None = None,
    ) -> Self:
        """
        Construct a game result from SGF FF[4]-style components.

        Parameters
        ----------
        spec : PlayerColor | ResultType
            Primary SGF component. A player color indicates a winning
            player, while a result type represents a result without a
            winner.
        plus : int | float | ResultType | None, optional
            Additional SGF information following the ``+`` separator.

            - Numeric values represent a winning score margin.
            - ``ResultType`` values represent result reasons such as
            resignation or timeout.
            - ``None`` represents an unspecified win.

        Returns
        -------
        Self
            Constructed game result.

        Raises
        ------
        InvalidGameResultValueError
            If the supplied combination of values is invalid.

        Examples
        --------
        >>> GameResult.from_sgf_spec(PlayerColor.BLACK, plus=3.5)
        GameResult.from_sgf_spec(PlayerColor.BLACK, plus=3.5)

        >>> GameResult.from_sgf_spec(PlayerColor.BLACK,
        ...                          plus=ResultType.RESIGN)
        GameResult.from_sgf_spec(PlayerColor.BLACK,
                                plus=ResultType.RESIGN)

        >>> GameResult.from_sgf_spec(ResultType.DRAW)
        GameResult.from_sgf_spec(ResultType.DRAW)
        """
        winner: PlayerColor | None
        result_type: ResultType
        score: ScoreType

        spec_pc = case_insensitive_strenum_lookup(
            PlayerColor,
            spec
        )
        if spec_pc is not None:
            winner = spec_pc

            if isinstance(plus, int | float):
                result_type = ResultType.SCORE
                score = plus
                return cls._from_fields(winner, result_type, score)
            if plus is None:
                result_type = ResultType.UNKNOWN
                score = None
                return cls._from_fields(winner, result_type, score)
            
            plus_rt = case_insensitive_strenum_lookup(
                ResultType,
                plus
            )
            if plus_rt is not None:
                result_type = plus_rt
                score = None
                return cls._from_fields(winner, result_type, score)
            
            raise InvalidGameResultTypeError(
                "The plus argument must be ResultType, str, float, int or None. "
                f"Given {plus}"
            )
        
        spec_rt = case_insensitive_strenum_lookup(
            ResultType,
            spec
        )
        if spec_rt is None:
            raise InvalidGameResultTypeError(
                "spec must be PlayerType, ResultType or str. "
                f"Given {spec}"
            )
        winner = None
        result_type = spec_rt
        score = 0 if result_type == ResultType.DRAW else None

        return cls._from_fields(winner, result_type, score)
    
    @classmethod
    def _from_fields(
        cls: type[Self],
        winner: PlayerColor | None,
        result_type: ResultType,
        score: ScoreType
    ) -> Self:
        obj = object.__new__(cls)

        object.__setattr__(obj, "winner", winner)
        object.__setattr__(obj, "result_type", result_type)
        object.__setattr__(obj, "score", score)

        obj._validate()

        return obj
