"""Define custom exceptions for map parsing and validation."""

from pydantic import ValidationError

# Project modules
from .colors import Colors as Col


class CustomErrors(Exception):
    """Provide a common structure for parsing and validation errors.

    Stores information about the invalid input, its location,
    the error type, and its description.
    """

    _color = "green"

    def __init__(
            self,
            idx: int | None,
            input: str | None,
            type: str,
            msg: str
            ) -> None:
        """Initialize a parsing error.

        Args:
            idx: Line number associated with the error, if available.
            input: Invalid input, if available.
            type: Category of the error.
            msg: Description of the error.
        """
        super().__init__(msg)

        self.idx = idx
        self.input = input
        self.type = type
        self.msg = msg

    def __repr__(self) -> str:
        """Return a detailed string representation for debugging."""
        text = (
            f"{self.__class__.__name__}("
            f"idx={self.idx!r}, "
            f"input={self.input!r}, "
            f"type={self.type!r}, "
            f"msg={self.msg!r})"
        )

        return text

    def __str__(self) -> str:
        """Return a formatted and colored error message."""
        text = ""
        color = self._color
        if self.idx is None:
            header = Col.colorize("  > Absent data:\n", color, "bold")
        else:
            header = Col.colorize(f"  > Line {self.idx} -> ", color, "bold")
            header += f"'{self.input}'\n"

        text += header
        text += Col.colorize("          Type: ", "bold")
        text += f"{self.type}\n"
        text += Col.colorize("          Msg: ", "bold")
        text += f"{self.msg}\n"

        return text


class SyntaxErr(CustomErrors):
    """Represent errors related to the map syntax and structure."""

    _color = "red"


class RegexErr(CustomErrors):
    """Represent errors caused by incorrectly formatted declarations."""

    _color = "blue"


class PydanticErr(CustomErrors):
    """Represent validation errors raised by Pydantic models.

    Converts Pydantic validation errors into a formatted message
    consistent with the project's other parsing errors.
    """

    _color = "orange"

    def __init__(
            self,
            idx: int | None,
            input: str | None,
            err: ValidationError
            ) -> None:
        """Initialize a custom error from a Pydantic validation error.

        Args:
            idx: Line number associated with the error, if available.
            input: Invalid input, if available.
            err: Original Pydantic validation error.
        """

        self.validation_errors = err.errors()

        msg = f"Found {len(self.validation_errors)} validation errors"

        for error in self.validation_errors:
            err_type = str(error["type"])
            err_loc = ": ".join(map(str, error["loc"]))
            if not err_loc:
                err_loc = "model_validator"
            err_msg = str(error["msg"])
            tmp = " -> ".join([err_type, err_loc, err_msg])

            msg += (
                f"\n                 - {tmp}"
            )

        super().__init__(
            idx=idx,
            input=input,
            type="pydantic",
            msg=msg
        )


class FlyInErrors(Exception):
    """Groups parsing and validation errors into a single exception.

    Allows multiple errors to be reported together instead of
    stopping the parser after the first invalid declaration.
    """

    def __init__(
            self,
            err_list: list[CustomErrors]
            ) -> None:
        """Initialize the exception with all collected errors.

        Args:
            err_list: List of errors encountered during parsing.
        """
        self.details = err_list
        text = f"Caught {len(err_list)} parsing errors:"
        self.msg = Col.colorize(text, "red", "bold")
        super().__init__(self.msg)
