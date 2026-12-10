class BadukTypesError(Exception):
    """Base exception for all errors raised by baduktypes."""


# Rank

class RankError(BadukTypesError):
    """Base exception for all rank related errors."""
    pass

class RankValueError(RankError, ValueError):
    """Value error from a value sent to a constructor
    
    Examples
    --------
    >>> Rank("Noob")
    RankValueError: Invalid rank string: 'Noob'
    """
    pass

class RankTypeError(RankError, TypeError):
    """Type error from a value sent to a constructor
    
    Examples
    --------
    >>> Rank.traditional(level=1, grade="expert")
    RankTypeError: grade must be an instance of Grade or a Grade symbol.
    """
    pass

class InvalidRankError(RankValueError):
    """Exception when trying to create an usupported rank value.
    
    Examples
    --------
    >>> Rank("1dan") + inf
    InvalidRankError: Ranks in the dan scale do not admit a value of +inf
    """
    pass


# Game result

class InvalidGameResultError (BadukTypesError):
    """
    Base exception for all game result validation errors.

    This exception is raised when a value cannot be interpreted as a
    valid game result or when a game result violates the invariants
    defined by the model.

    Notes
    -----
    Most code should catch this exception rather than its subclasses
    when the specific failure mode is not important.
    """

class InvalidGameResultTypeError (InvalidGameResultError, TypeError):
    """
    Raised when an argument has an unsupported type.

    Examples include:

    - Passing an object that cannot be interpreted as a
      ``PlayerColor`` or ``ResultType``.
    - Supplying a non-numeric score value.
    - Using a value of the correct semantic meaning but the wrong
      Python type.

    This exception mirrors the role of Python's built-in
    ``TypeError`` for game result operations.
    """

class InvalidGameResultValueError (InvalidGameResultError, ValueError):
    """
    Raised when a value is of an acceptable type but represents an
    invalid game result.

    Examples include:

    - A score result with a score of ``0`` or a negative value.
    - A draw result with a non-zero score.
    - A resignation result without a winner.
    - An invalid SGF result string.

    This exception mirrors the role of Python's built-in
    ``ValueError`` for game result operations.
    """
