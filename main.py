from pathlib import Path
import sys

#Project modules
try:
    from src import Parser, FlyInErrors
    from src.graph import Simulation
except ModuleNotFoundError as e:
    print(f"Error: missing dependency '{e.name}'. "
          f"Install it with: pip install {e.name}", file=sys.stderr)
    sys.exit(1)
except ImportError as e:
    print(f"Error: failed to import required modules: {e}", file=sys.stderr)
    sys.exit(1)


GREEN = "\033[92m"
RED = "\033[91m"
BLUE = "\033[94m"
CYAN = "\033[96m"
BOLD = "\033[1m"
RESET = "\033[0m"
flags = ["--details"]

def main() -> None:
    # print(sys.argv)
    if len(sys.argv) == 2:
        flag = None
        path = Path(sys.argv[1])
    elif len(sys.argv) == 3:
        if sys.argv[1] not in flags:
            print(f"{BOLD}   Usage:{RESET} python3 <program_name> <file>")
            print(f"{BOLD}   Usage:{RESET} python3 <program_name> --details <file>")
            sys.exit(1)
        else:
            flag = sys.argv[1]
            path = Path(sys.argv[2])
    else:
        print(f"{BOLD}   Usage:{RESET} python3 <program_name> <file>")
        print(f"{BOLD}   Usage:{RESET} python3 <program_name> --details <file>")
        sys.exit(1)


    try:
        if flag:
            print(f"{BOLD}   Reading file...{RESET}", end="")
            parser = Parser(path)
            print(f"{GREEN}{BOLD}  >> Reading successful!{RESET}")
            print(f"{BOLD}   Parsing data...{RESET}", end="")

            map_data = parser.get_data()
            print(f"{GREEN}{BOLD}  >> Data obtained successfully!{RESET}")
            print(map_data)

            simulation = Simulation(map_data)
            simulation.run_details()
        else:
            parser = Parser(path)
            map_data = parser.get_data()
            simulation = Simulation(map_data)
            simulation.run()



    except FlyInErrors as errors:
        print(f"{RED}{BOLD}  xx {errors}{RESET}")
        for err in errors.details:
            print((err))


    except Exception as err:
        print(f"\n{RED}{BOLD}   xx Caught {err.__class__.__name__}:{RESET} {err}{RESET}")



if __name__ == "__main__":
    main()
