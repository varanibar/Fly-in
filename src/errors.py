# Built-in modules
from pydantic import ValidationError

# Project modules
from .colors import Colors as Col


class CustomErrors(Exception):
    _color = "green"

    def __init__(
            self,
            idx: int | None,
            input: str | None,
            type: str,
            msg: str
            ) -> None:
        super().__init__(msg)

        self.idx = idx
        self.input = input
        self.type = type
        self.msg = msg

    def __repr__(self) -> str:
        return (
            f"{self.__class__.__name__}("
            f"idx={self.idx}  "
            f"type={self.type}  "
            f"input='{self.input}'\n"
            f"           msg='{self.msg})'"
        )

    def __str__(self) -> str:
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
    _color = "red"


class RegexErr(CustomErrors):
    _color = "blue"


class PydanticErr(CustomErrors):
    _color = "orange"

    def __init__(
            self,
            idx: int | None,
            input: str | None,
            err: ValidationError
            ) -> None:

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
    def __init__(self, err_list: list[CustomErrors]) -> None:
        self.details = err_list
        text = f"Caught {len(err_list)} parsing errors:"
        self.msg = Col.colorize(text, "red", "bold")
        super().__init__(self.msg)
