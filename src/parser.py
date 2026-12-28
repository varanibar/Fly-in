# Built-in modules
from pathlib import Path
from typing import Any
from pydantic import ValidationError

# Project modules
from .errors import CustomErrors, FlyInErrors, SyntaxErr, RegexErr, PydanticErr
from .patterns import Patterns
from .models import Zone, Connection, Map
from .colors import Colors


class Parser:

    _VALID_KEYS = {"nb_drones", "start_hub", "end_hub", "hub", "connection"}
    _UNIQUE_KEYS = {"nb_drones", "start_hub", "end_hub"}
    _ZONE_KEYS = {"start_hub", "end_hub", "hub"}

    def __init__(self, file_path: Path) -> None:
        self._file_path: Path = file_path
        self._lines: list[str] = self._get_lines()

        self._nb_drones: int = 0
        self._zones: list[Zone] = []
        self._connections: list[Connection] = []
        self._start_zone: Zone
        self._end_zone: Zone

        self._err_list: list[CustomErrors] = []
        self._seen_keys: set[str] = set()
        self._seen_zones: set[str] = set()
        self._seen_connections: set[frozenset[str]] = set()

    def _get_lines(self) -> list[str]:
        file = open(self._file_path, "r")
        lines = file.read().splitlines()
        file.close()
        return lines

    def _validate_pair_structure(
                            self,
                            line: str,
                            index: int
                        ) -> dict[str, Any] | None:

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

            elif key in Parser._UNIQUE_KEYS and \
                    key in self._seen_keys:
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

            elif is_first is not True:
                err_type = "line_placement"
                err_msg = "nb_drones must be declared in the first line"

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

        key, value = pair["key"], pair["value"]

        try:
            # data: name x y [metadata]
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
                zone = Zone(**data)

            except ValidationError as err:
                self._err_list.append(
                        PydanticErr(
                            idx=index,
                            input=value,
                            err=err
                        )
                )
                return None

            name = zone.name
            if zone.name in self._seen_zones:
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

        key, value = pair["key"], pair["value"]

        try:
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
                connection = Connection(**data)

            except ValidationError as err:
                self._err_list.append(
                        PydanticErr(
                            idx=index,
                            input=value,
                            err=err
                        )
                    )
                return None
            start, end = connection.start, connection.end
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
        is_first = True
        lines = self._lines

        for index, line in enumerate(lines, start=1):

            # Ommit comments or empty lines
            if line.startswith("#") or not line:
                continue

            # Validate key-value structure
            pair = self._validate_pair_structure(line, index)
            if pair is None:
                continue

            key = pair["key"]

            if key == "nb_drones":
                nb_drones = self._validate_nb_drones(pair, index, is_first)
                is_first = False

                if nb_drones != 0:
                    self._nb_drones = nb_drones

            elif key in Parser._ZONE_KEYS:
                zone = self._validate_zone(pair, index)

                if zone is not None:
                    if key == "start_hub":
                        self._start_zone = zone
                    elif key == "end_hub":
                        self._end_zone = zone
                    else:
                        self._zones.append(zone)

            # connections
            elif key == "connection":
                connection = self._validate_connection(pair, index)

                if connection is not None:
                    self._connections.append(connection)

            is_first = False

        # Check missing keys
        self._check_missing_keys()

        # If errors were found, they are raised using a custom error class
        if self._err_list:
            raise FlyInErrors(err_list=self._err_list)

        # If no errors were found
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

        map_data = self._get_data()
        if details:
            text = "Parsing succesful!"
            print(f"{Colors.colorize(text, 'green', 'bold')}")
            print(map_data)
        return map_data
