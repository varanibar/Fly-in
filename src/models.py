# Built-in modules
from typing import Any
from enum import StrEnum
from pydantic import (
    BaseModel,
    Field,
    model_validator,
    field_validator
    )
from dataclasses import dataclass
from pydantic_core import PydanticCustomError
import re

# Project modules
from .colors import Colors


class ZoneTypes(StrEnum):
    NORMAL = "normal"
    BLOCKED = "blocked"
    RESTRICTED = "restricted"
    PRIORITY = "priority"


class Zone(BaseModel):
    name: str
    x: int
    y: int
    zone_type: ZoneTypes = Field(default=ZoneTypes.NORMAL)
    color: str = Field(default="none")
    max_drones: int = Field(default=1, gt=0)

    model_config = {"extra": "forbid"}  # reject unknown attributes

    @model_validator(mode="before")
    @classmethod
    def parse_metadata(cls, data: dict[str, Any]) -> dict[str, Any]:
        metadata = data.pop("metadata")

        if metadata is None:
            return data  # metadata will be filled with default values

        if not isinstance(metadata, str):
            raise PydanticCustomError(
                "invalid_metadata",
                "Metadata must be a string"
            )

        if metadata.isspace():
            raise PydanticCustomError(
                "empty_string",
                "Empty metadata"
            )

        parts = metadata.split()

        if len(parts) > 3:
            raise PydanticCustomError(
                "too_many_parts",
                "A max of 3 tags is allowed"
                )

        tags = {}
        valid_tags = ["zone", "color", "max_drones"]

        for tag in parts:
            key, separator, value = tag.partition("=")

            if not separator or not key or not value:
                err_type = "invalid_structure"
                err_msg = f"Found invalid: '{tag}'. Expected <tag>=<value>"

            elif key in tags:
                err_type = "duplicate_tag"
                err_msg = f"Duplicate metadata tag: '{key}'"

            elif key not in valid_tags:
                err_type = "invalid_tag"
                err_msg = f"Allowed tags = {valid_tags}"

            else:
                tags[key] = value
                continue

            raise PydanticCustomError(err_type, err_msg)

        # Rename the metadata tag to match the class attribute
        if "zone" in tags:
            tags["zone_type"] = tags.pop("zone")

        # Update data dictionary with the found tags
        data.update(tags)

        return data  # data updated with the processed metadata

    @field_validator("x", "y", "max_drones", mode="before")
    @classmethod
    def validate_integer(cls, value: str) -> str:
        integer_pattern = r"^[+-]?\d+$"

        if not re.fullmatch(integer_pattern, value):
            raise PydanticCustomError(
                "invalid_integer",
                "Value must be an integer"
            )

        return value

    @field_validator("color", mode="after")
    @classmethod
    def validate_color(cls, color: str) -> str:
        color_pattern = r"^[a-zA-Z]+$"

        if not re.fullmatch(color_pattern, color):
            raise PydanticCustomError(
                "invalid_color",
                "Color must be a single word string containing only ASCII letters"
            )

        return color

    @field_validator("name", mode="after")
    @classmethod
    def validate_name(cls, name: str) -> str:

        name_pattern = r"^[^-\s]+$"

        if not re.fullmatch(name_pattern, name):
            raise PydanticCustomError(
                "invalid_name",
                "Zone names must not contain dashes nor spaces"
            )

        return name


class Connection(BaseModel):
    start: str
    end: str
    max_link_capacity: int = Field(default=1, gt=0)

    @model_validator(mode="before")
    @classmethod
    def parse_metadata(cls, data: dict[str, Any]) -> dict[str, Any]:
        metadata = data.pop("metadata")

        if metadata is None:
            return data

        parts = metadata.split()
        key, separator, value = metadata.strip().partition("=")

        if metadata.isspace():
            err_type = "empty_string"
            err_msg = (
                "Empty metadata"
            )

        elif len(parts) > 1:
            err_type = "too_many_tags"
            err_msg = "Too many parts"

        elif not separator or not key or not value:
            err_type = "invalid_structure"
            err_msg = "Expected '[max_link_capacity=<positive_integer>]'"

        elif key != "max_link_capacity":
            err_type = "invalid_tag"
            err_msg = "Allowed tag: 'max_link_capacity'"

        else:
            data[key] = value
            return data

        raise PydanticCustomError(err_type, err_msg)

    @model_validator(mode="after")
    def validate_start_end(self) -> "Connection":

        if self.start != self.end:
            return self

        err_type = "connection_zones"
        err_msg = "Start zone and end zone can't be the same"
        raise PydanticCustomError(err_type, err_msg)

    @property
    def name(self) -> str:
        return f"{self.start}-{self.end}"


@dataclass
class Map:
    nb_drones: int
    start_zone: Zone
    end_zone: Zone
    zones: list[Zone]
    connections: list[Connection]

    def __repr__(self) -> str:
        zones = "".join(
            f"        {zone!r},\n"
            for zone in self.zones
        )

        connections = "".join(
            f"        {connection!r},\n"
            for connection in self.connections
        )

        return (
            f"{self.__class__.__name__}(\n"
            f"    nb_drones={self.nb_drones},\n\n"
            f"    start_zone={self.start_zone!r},\n\n"
            f"    end_zone={self.end_zone!r},\n\n"
            f"    zones=[\n{zones}    ],\n\n"
            f"    connections=[\n{connections}    ]\n"
            f")"
        )

    def __str__(self) -> str:

        header = f"{'═' * 16} MAP OVERVIEW {'═' * 16}"
        header = Colors.colorize(header, "cyan", "bold")

        text = f"\n{header}\n\n"

        # General information
        text += f"{'Number of drones:':<20}{self.nb_drones}\n"
        text += f"{'Start zone:':<20}{self.start_zone.name}\n"
        text += f"{'End zone:':<20}{self.end_zone.name}\n"

        # Zones
        title = f"ZONES ({len(self.zones)})"
        title = Colors.colorize(title, "magenta", "bold")

        text += f"\n{title}\n"
        text += f"{'─' * 65}\n"

        columns = f"{'Name':<25}{'X':<6}{'Y':<6}{'Max drones':<15}Type"
        text += Colors.colorize(columns, "dim") + "\n"

        for zone in self.zones:
            text += (
                f"{zone.name:<25}"
                f"{zone.x:<6}"
                f"{zone.y:<6}"
                f"{zone.max_drones:<15}"
                f"{zone.zone_type}\n"
            )

        # Connections
        title = f"CONNECTIONS ({len(self.connections)})"
        title = Colors.colorize(title, "magenta", "bold")

        text += f"\n{title}\n"
        text += f"{'─' * 65}\n"

        columns = f"{'Name':<40}Max link capacity"
        text += Colors.colorize(columns, "dim") + "\n"

        for connection in self.connections:
            text += (
                f"{connection.name:<40}"
                f"{connection.max_link_capacity}\n"
            )

        return text
