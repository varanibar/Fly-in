"""Run the Fly-in drone simulation from the command line."""

# Standard library modules
import argparse
import sys
from pathlib import Path

# Project modules
try:
    from src import Parser, FlyInErrors, Simulation

except ModuleNotFoundError as error:
    # Distinguish missing project modules from missing dependencies.
    if error.name and (
        error.name == "src" or error.name.startswith("src.")
    ):
        print(
            f"Caught {error.__class__.__name__}: "
            f"missing project module '{error.name}'.",
            file=sys.stderr
        )
    else:
        print(
            f"Caught {error.__class__.__name__}: {error}. "
            "Please check that all dependencies are installed.",
            file=sys.stderr
        )

    sys.exit(1)

except ImportError as error:
    print(
        f"Caught {error.__class__.__name__}: {error}",
        file=sys.stderr
    )
    sys.exit(1)


def main() -> None:
    """Parse command-line arguments and run the drone simulation.

    Supports standard movement output and detailed planning
    and execution information through the --details flag.

    Raises:
        SystemExit: If help is requested, arguments are invalid,
            or an error occurs during parsing or simulation.
    """
    arg_parser = argparse.ArgumentParser(
        description=(
            "Design an efficient drone routing system that "
            "navigates multiple drones through connected zones."
        ),
        allow_abbrev=False
    )

    arg_parser.add_argument(
        dest="map_path",
        metavar="map_path",
        type=Path,
        help="Path to the file containing the map data"
    )

    arg_parser.add_argument(
        "-d",
        "--details",
        action="store_true",
        dest="details",
        default=False,
        help="Show detailed information about the program's execution"
    )

    # Validate command-line arguments.
    args = arg_parser.parse_args()
    map_path = args.map_path
    details = args.details

    try:
        # Parse and validate the map before running the simulation.
        parser = Parser(map_path)
        map_data = parser.run(details)

        # Plan and execute the drone movements.
        simulation = Simulation(map_data)
        simulation.run(details)

    except FlyInErrors as error:
        # Display the summary followed by all collected parsing errors.
        print(error, file=sys.stderr)

        for detail in error.details:
            print(detail, file=sys.stderr)

        sys.exit(1)

    except Exception as error:
        print(
            f"Caught {error.__class__.__name__}: {error}",
            file=sys.stderr
        )
        sys.exit(1)


if __name__ == "__main__":
    main()
