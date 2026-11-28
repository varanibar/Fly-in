from pathlib import Path
import sys

#Project modules
from src.parser import Parser
from src.errors import FlyInErrors

GREEN = "\033[92m"
RED = "\033[91m"
BLUE = "\033[94m"
CYAN = "\033[96m"
BOLD = "\033[1m"
RESET = "\033[0m"

def main() -> None:
    if len(sys.argv) != 2:
        print("Usage: <program_name> <file>")
        sys.exit()
    path = Path(sys.argv[1])
    try:
        print(f"{BOLD}   Reading file...{RESET}", end="")
        parser = Parser(path)
        print(f"{GREEN}{BOLD}  >> Reading successful!{RESET}")
        print(f"{BOLD}   Parsing data...{RESET}", end="")

        map = parser.get_data()
        print(f"{GREEN}{BOLD}  >> Data obtained successfully!{RESET}")

        print(map)

    except FlyInErrors as errors:
        print(f"{RED}{BOLD}  xx {errors}{RESET}")
        for err in errors.details:
            print(repr(err))



    # except Exception as err:
    #     print(f"{RED}{BOLD}Caught {err.__class__.__name__}:{RESET} {err}{RESET}")



if __name__ == "__main__":
    main()
