from pydantic import ValidationError

GREEN = "\033[92m"
RED = "\033[91m"
BLUE = "\033[94m"
CYAN = "\033[96m"
ORANGE = "\033[38;5;208m"
BOLD = "\033[1m"
RESET = "\033[0m"

class FlyInErrors(Exception):
    def __init__(self, err_list: list[CustomErrors]) -> None:
        self.details = err_list
        self.msg = f"{RED}{BOLD}Caught {len(err_list)} errors.{RESET}"
        super().__init__(self.msg)


class CustomErrors(Exception):
    def __init__(self) -> None:
        super().__init__()


class SyntaxErr(CustomErrors):
    def __init__(
            self,
            idx: int | None,
            input: str | None,
            type: str,
            msg: str
        ) -> None:
        super().__init__()

        self.idx = idx
        self.input = input
        self.type = type
        self.msg = msg

    def __str__(self) -> str:
        if self.idx == None:
            return(
                F"{BOLD}{RED}  > Absent data:\n{RESET}"
                f"          {BOLD}Type: {RESET}{self.type}\n"
                f"          {BOLD}Msg:  {RESET}{self.msg}\n"
            )

        return(
            f"{BOLD}{RED}  > Line {self.idx} -> {RESET}{BOLD}'{self.input}'{RESET}\n"
            f"          Type: {RESET}{self.type}\n"
            f"          Msg:  {RESET}{self.msg}\n"
        )


class RegexErr(CustomErrors):
    def __init__(
            self,
            idx: int | None,
            input: str | None,
            type: str,
            msg: str
        ) -> None:
        super().__init__()

        self.idx = idx
        self.input = input
        self.type = type
        self.msg = msg

    def __str__(self) -> str:
        if self.idx == None:
            return(
                F"{BOLD}{BLUE}  > Absent data:\n{RESET}"
                f"          {BOLD}Type: {RESET}{self.type}\n"
                f"          {BOLD}Msg:  {RESET}{self.msg}\n"
            )

        return(
            f"{BOLD}{BLUE}  > Line {self.idx} -> {RESET}{BOLD}'{self.input}'{RESET}\n"
            f"          Type: {RESET}{self.type}\n"
            f"          Msg:  {RESET}{self.msg}\n"
        )


class PydanticErr(CustomErrors):
    def __init__(
            self,
            idx: int | None,
            input: str | None,
            err: ValidationError
        ) -> None:
        self.idx = idx
        self.input = input
        self.validation_errors = err.errors()
        super().__init__()

    def __str__(self) -> str:
        msg = f"Found {len(self.validation_errors)} validation errors"
        connector = "\n                 - "
        for error in self.validation_errors:
            type = str(error["type"])
            loc = ".".join(map(str, error["loc"]))
            err_msg = str(error["msg"])
            tmp = " -> ".join([type, loc, err_msg])

            msg = connector.join([msg, tmp])
        return(
            f"{BOLD}{ORANGE}  > Line {self.idx} -> {RESET}{BOLD}'{self.input}'{RESET}\n"
            f"          Type: {RESET}{type}\n"
            f"          Msg:  {RESET}{msg}\n"
        )
