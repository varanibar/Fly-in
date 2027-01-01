"""Parse map files and validate their declarations and structure."""

# Standard library modules
from pathlib import Path
from typing import Any

# Third-party modules
from pydantic import ValidationError

# Project modules
from .errors import CustomErrors, FlyInErrors, SyntaxErr, RegexErr, PydanticErr
from .patterns import Patterns
from .models import Zone, Connection, Map
from .colors import Colors


class Parser:
    """Parse and validate a map file.

    Uses regular expressions to extract declaration fields and
    Pydantic models to validate individual zones and connections.
    Checks the consistency of the complete map and collects
    validation errors before returning the validated map data.
    """

    _VALID_KEYS = {"nb_drones", "start_hub", "end_hub", "hub", "connection"}

    # Mandatory declarations that must appear exactly once.
    _UNIQUE_KEYS = {"nb_drones", "start_hub", "end_hub"}

    # Declarations that follow the same zone format.
    _ZONE_KEYS = {"start_hub", "end_hub", "hub"}

    def __init__(self, file_path: Path) -> None:
        """Initialize the parser and load the map file.

        Args:
            file_path: Path to the map file.

        Raises:
            OSError: If the file cannot be opened or read.
            UnicodeDecodeError: If the file cannot be decoded as text.
        """
        self._file_path: Path = file_path
        self._lines: list[str] = self._get_lines()

        self._nb_drones: int = 0
        self._zones: list[Zone] = []
        self._connections: list[Connection] = []
        self._start_zone: Zone
        self._end_zone: Zone

        # Collect errors throughout parsing instead of stopping
        # at the first invalid declaration.
        self._err_list: list[CustomErrors] = []

        # Track declarations to detect duplicates and missing data.
        self._seen_keys: set[str] = set()
        self._seen_zones: set[str] = set()
        self._seen_connections: set[frozenset[str]] = set()

    def _get_lines(self) -> list[str]:
        """Read the map file while preserving the original line numbers.

        Returns:
            List of lines, including comments and empty lines.

        Raises:
            OSError: If the file cannot be opened or read.
            UnicodeDecodeError: If the file cannot be decoded as text.
        """
        # The context manager closes the file automatically.
        with open(self._file_path, "r") as file:
            lines = file.read().splitlines()

        return lines

    def _validate_pair_structure(
            self,
            line: str,
            index: int
            ) -> dict[str, Any] | None:
        """Validate the key-value structure of a declaration.

        Checks that the declaration key is supported and that
        unique keys are not declared more than once.

        Args:
            line: Map declaration to validate.
            index: Line number associated with the declaration.

        Returns:
            Dictionary containing the extracted key and value,
            or None if a validation error was recorded.
        """
        try:
            pair = Patterns.match_value(
                key="pair",
                val=line,
                idx=index
            )

        except RegexErr as error:
            self._err_list.append(error)
            return None

        else:
            key = pair["key"]

            if key not in Parser._VALID_KEYS:
                err_type = "invalid_key"
                err_msg = f"Allowed keys = {Parser._VALID_KEYS}"

            elif (
                key in Parser._UNIQUE_KEYS
                and key in self._seen_keys
            ):
                err_type = "duplicate_key"
                err_msg = f"{key} must be declared only once"

            else:
                self._seen_keys.add(key)
                return pair

            self._err_list.append(
                SyntaxErr(
                    idx=index,
                    input=line,
                    type=err_type,
                    msg=err_msg
                )
            )

            return None

    def _validate_nb_drones(
            self,
            pair: dict[str, Any],
            index: int,
            is_first: bool
            ) -> int:
        """Validate the number of drones and its declaration order.

        Ensures that the drone count is a positive integer and
        that nb_drones is the first declaration in the map.

        Args:
            pair: Dictionary containing the declaration key and value.
            index: Line number associated with the declaration.
            is_first: Whether this is the first accepted declaration.

        Returns:
            The parsed drone count, or zero if its format is invalid.
            A placement error is recorded without discarding the count.
        """
        value = pair["value"]

        try:
            data = Patterns.match_value(
                key="nb_drones",
                val=value,
                idx=index
            )

        except RegexErr as error:
            self._err_list.append(error)
            return 0

        else:
            nb_drones = int(data["nb_drones"])

            if nb_drones == 0:
                err_type = "zero_value"
                err_msg = "nb_drones must be greater than 0"

            elif not is_first:
                err_type = "line_placement"
                err_msg = "nb_drones must be the first declaration"

            else:
                return nb_drones

            self._err_list.append(
                SyntaxErr(
                    idx=index,
                    input=value,
                    type=err_type,
                    msg=err_msg
                )
            )

            return nb_drones

    def _validate_zone(
            self,
            pair: dict[str, Any],
            index: int
            ) -> Zone | None:
        """Validate a zone declaration and its uniqueness within the map.

        Args:
            pair: Dictionary containing the declaration key and value.
            index: Line number associated with the declaration.

        Returns:
            The validated Zone instance, or None if a validation
            error was recorded.
        """
        key, value = pair["key"], pair["value"]

        try:
            # Extract the name, coordinates, and optional metadata.
            data = Patterns.match_value(
                key=key,
                val=value,
                idx=index
            )

        except RegexErr as error:
            self._err_list.append(error)
            return None

        else:
            try:
                # Validate the extracted fields through the Pydantic model.
                zone = Zone(**data)

            except ValidationError as error:
                self._err_list.append(
                    PydanticErr(
                        idx=index,
                        input=value,
                        err=error
                    )
                )
                return None

            # Check uniqueness across all types of hub declarations.
            name = zone.name

            if name in self._seen_zones:
                err_type = "duplicate_zone"
                err_msg = f"Zone '{name}' is already defined"

            else:
                self._seen_zones.add(name)
                return zone

            self._err_list.append(
                SyntaxErr(
                    idx=index,
                    input=value,
                    type=err_type,
                    msg=err_msg
                )
            )

            return None

    def _validate_connection(
            self,
            pair: dict[str, Any],
            index: int
            ) -> Connection | None:
        """Validate a connection and its relationship with existing zones.

        Ensures that both zones were previously defined and that
        the connection is unique, regardless of its direction.

        Args:
            pair: Dictionary containing the declaration key and value.
            index: Line number associated with the declaration.

        Returns:
            The validated Connection instance, or None if a
            validation error was recorded.
        """
        key, value = pair["key"], pair["value"]

        try:
            # Extract the zone names and optional connection metadata.
            data = Patterns.match_value(
                key=key,
                val=value,
                idx=index
            )

        except RegexErr as error:
            self._err_list.append(error)
            return None

        else:
            try:
                # Validate the extracted fields through the Pydantic model.
                connection = Connection(**data)

            except ValidationError as error:
                self._err_list.append(
                    PydanticErr(
                        idx=index,
                        input=value,
                        err=error
                    )
                )
                return None

            start, end = connection.start, connection.end

            # Use a frozenset so a-b and b-a are treated as duplicates.
            current = frozenset({start, end})

            if start not in self._seen_zones or end not in self._seen_zones:
                err_type = "undefined_zone"
                err_msg = (
                    "Connections must link only"
                    " previously defined zones"
                )

            elif current in self._seen_connections:
                err_type = "duplicate_connection"
                err_msg = (
                    "Connections must be unique, "
                    "a-b and b-a are considered duplicates"
                )

            else:
                self._seen_connections.add(current)
                return connection

            self._err_list.append(
                SyntaxErr(
                    idx=index,
                    input=value,
                    type=err_type,
                    msg=err_msg
                )
            )

            return None

    def _check_missing_keys(self) -> None:
        """Check that all mandatory declarations are present."""
        # Find mandatory keys that were not encountered during parsing.
        missing_keys = Parser._UNIQUE_KEYS - self._seen_keys

        if missing_keys:
            self._err_list.append(
                SyntaxErr(
                    idx=None,
                    input=None,
                    type="missing_keys",
                    msg=f"Missing mandatory keys: {missing_keys}"
                )
            )

    def _get_data(self) -> Map:
        """Process all map declarations and construct the validated map.

        Returns:
            A Map instance containing all validated map data.

        Raises:
            FlyInErrors: If parsing or validation errors are found.
        """
        is_first = True
        lines = self._lines

        for index, line in enumerate(lines, start=1):

            # Skip comments and empty lines.
            if line.startswith("#") or not line:
                continue

            # Validate the key-value structure before processing its value.
            pair = self._validate_pair_structure(line, index)
            if pair is None:
                continue

            key = pair["key"]

            # Validate the number of drones.
            if key == "nb_drones":
                nb_drones = self._validate_nb_drones(pair, index, is_first)

                if nb_drones != 0:
                    self._nb_drones = nb_drones

            # Validate and store zones according to their declaration type.
            elif key in Parser._ZONE_KEYS:
                zone = self._validate_zone(pair, index)

                if zone is not None:
                    if key == "start_hub":
                        self._start_zone = zone
                    elif key == "end_hub":
                        self._end_zone = zone
                    else:
                        self._zones.append(zone)

            # Validate and store connections.
            elif key == "connection":
                connection = self._validate_connection(pair, index)

                if connection is not None:
                    self._connections.append(connection)

            # Stop treating subsequent declarations as the first one.
            # Skipped lines and rejected key-value pairs do not count.
            is_first = False

        self._check_missing_keys()

        # Report all collected errors before constructing the map.
        if self._err_list:
            raise FlyInErrors(err_list=self._err_list)

        return Map(
            nb_drones=self._nb_drones,
            start_zone=self._start_zone,
            end_zone=self._end_zone,
            zones=self._zones,
            connections=self._connections
        )

    def run(
            self,
            details: bool = False
            ) -> Map:
        """Run the parser and optionally display the validated map.

        Args:
            details: Whether to display a map overview after parsing.

        Returns:
            The validated map data required by the simulation.

        Raises:
            FlyInErrors: If parsing or validation errors are found.
        """
        map_data = self._get_data()

        if details:
            text = "Parsing successful!"
            print(Colors.colorize(text, "green", "bold"))
            print(map_data)

        return map_data
