# Built-in modules
from pathlib import Path
import sys
import argparse

# Project modules
try:
    from src import Parser, FlyInErrors, Simulation

except ModuleNotFoundError as e:
    if e.name and (e.name == "src" or e.name.startswith("src.")):
        print(f"Caught {e.__class__.__name__}: "
              f"missing project module '{e.name}'.",
              file=sys.stderr)
    else:
        print(f"Caught {e.__class__.__name__}: {e}. "
              f"Please check that all dependencies are installed.",
              file=sys.stderr)
    sys.exit(1)

except ImportError as e:
    print(f"Error: failed to import required modules: {e}",
          file=sys.stderr)
    sys.exit(1)


def main() -> None:
    arg_parser = argparse.ArgumentParser(
            description="Design an efficient drone routing system that"
            "navigates multiple drones through connected zones.",
            allow_abbrev=False
            )

    arg_parser.add_argument(
        dest="map_path", metavar="map_path", type=Path,
        help="Path to the file containing the map data"
        )

    arg_parser.add_argument(
        "-d", "--details", action="store_true", dest="details", default=False,
        help="Show detailed infomation about the program's execution"
        )

    args = arg_parser.parse_args()
    map_path = args.map_path
    details = args.details

    try:
        parser = Parser(map_path)
        map_data = parser.run(details)

        simulation = Simulation(map_data)
        simulation.run(details)

    except FlyInErrors as errors:
        print(f"xx {errors}")
        for err in errors.details:
            print((err))
        sys.exit(1)

    except Exception as err:
        print(f"xx Caught {err.__class__.__name__}: {err}")
        sys.exit(1)


if __name__ == "__main__":
    main()
