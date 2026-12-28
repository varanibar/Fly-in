# Built-in modules
from enum import StrEnum


class Colors(StrEnum):
    BLACK = "\033[30m"
    RED = "\033[91m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    MAGENTA = "\033[95m"
    CYAN = "\033[96m"
    WHITE = "\033[97m"
    GRAY = "\033[90m"

    ORANGE = "\033[38;5;208m"
    PINK = "\033[38;5;213m"
    PURPLE = "\033[38;5;129m"
    VIOLET = "\033[38;5;135m"
    BROWN = "\033[38;5;130m"
    LIME = "\033[38;5;118m"
    TURQUOISE = "\033[38;5;80m"
    TEAL = "\033[38;5;37m"
    GOLD = "\033[38;5;220m"
    SILVER = "\033[38;5;250m"
    CORAL = "\033[38;5;203m"
    SALMON = "\033[38;5;209m"
    INDIGO = "\033[38;5;54m"
    LAVENDER = "\033[38;5;183m"
    BEIGE = "\033[38;5;230m"
    MAROON = "\033[38;5;52m"
    DARKRED = "\033[38;5;88m"
    CRIMSON = "\033[38;5;161m"

    BOLD = "\033[1m"
    DIM = "\033[2m"
    ITALIC = "\033[3m"
    UNDERLINE = "\033[4m"
    RESET = "\033[0m"

    @classmethod
    def colorize(
            cls,
            text: str,
            color: str,
            format: str = ""
            ) -> str:
        color_code: Colors | str = ""
        format_code: Colors | str = ""

        if color.upper() == "RAINBOW":
            rainbow = [
                cls.RED,
                cls.ORANGE,
                cls.YELLOW,
                cls.GREEN,
                cls.BLUE,
                cls.VIOLET
            ]

            colored_text = ""
            for i, char in enumerate(text):
                color_idx = i % len(rainbow)
                color_code = rainbow[color_idx]
                colored_text += f"{color_code}{char}"

            return f"{colored_text}{cls.RESET}"

        color_code = cls.__members__.get(color.upper()) or ""
        format_code = cls.__members__.get(format.upper()) or ""

        return f"{color_code}{format_code}{text}{cls.RESET}"
