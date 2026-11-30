from pydantic import ValidationError

GREEN = "\033[92m"
RED = "\033[91m"
BLUE = "\033[94m"
CYAN = "\033[96m"
ORANGE = "\033[38;5;208m"
BOLD = "\033[1m"
RESET = "\033[0m"


class CustomErrors(Exception):
    _color = GREEN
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
        return(
            f"{self.__class__.__name__}("
            f"idx={self.idx}  "
            f"type={self.type}  "
            f"input='{self.input}'\n"
            f"           msg='{self.msg})'"
        )

    def __str__(self) -> str:
        if self.idx == None:
            return(
                F"{BOLD}{self._color}  > Absent data:\n{RESET}"
                f"          {BOLD}Type: {RESET}{self.type}\n"
                f"          {BOLD}Msg:  {RESET}{self.msg}\n"
            )

        return(
            f"{BOLD}{self._color}  > Line {self.idx} -> {RESET}{BOLD}'{self.input}'{RESET}\n"
            f"          Type: {RESET}{self.type}\n"
            f"          Msg:  {RESET}{self.msg}\n"
        )


class SyntaxErr(CustomErrors):
    _color = RED


class RegexErr(CustomErrors):
    _color = BLUE


class PydanticErr(CustomErrors):
    _color = ORANGE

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
            print(tmp)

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
        self.msg = f"{RED}{BOLD}Caught {len(err_list)} errors.{RESET}"
        super().__init__(self.msg)

