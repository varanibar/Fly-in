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

# Project modules
from .colors import Colors


class ZoneTypes(StrEnum):
    NORMAL = "normal"
    BLOCKED = "blocked"
    RESTRICTED = "restricted"
    PRIORITY = "priority"


class ZoneMetadata(BaseModel):
    zone: ZoneTypes = Field(default=ZoneTypes.NORMAL)
    color: str = Field(default="none", pattern=r"^[a-zA-Z]+$")
    max_drones: int = Field(default=1, gt=0)

    model_config = {"extra": "forbid"}  # reject unknown metadata properties

    @model_validator(mode="before")
    @classmethod
    def get_tags(cls, metadata: Any) -> Any:
        #it can be a str or an empty dict (bc handle_missing_metadata())
        if not isinstance(metadata, str):
            return metadata  # an empty dict, gets filled with the default values

        # if its a string, it gets parsed and if it succeeds it returns
        # a dict containing the tags ready for pydantic validation
        parts = metadata.split()
        if metadata != " ".join(parts):
            raise PydanticCustomError(
                "invalid_spacing",
                "Metadata must have no leading, "
                "trailing, or repeated spaces"
                )

        if len(parts) > 3:
            raise PydanticCustomError(
                "too_many_parts",
                "A max of 3 tags is allowed. "
                "Make sure no extra espaces are found in between."
                )

        tags = {}  # to keep track of the tags

        for tag in parts:
            key, separator, value = tag.partition("=")

            if not separator or not key or not value:
                err_type = "invalid_format"
                err_msg = f"Invalid format: '{tag}'. Expected <tag>=<value>"

            elif key in tags:
                err_type = "duplicate_tag"
                err_msg = f"Duplicate metadata tag: '{key}'"

            else:
                tags[key] = value
                continue

            raise PydanticCustomError(err_type, err_msg)

        return tags # dict containing the tags, ready for field validation


class Zone(BaseModel):
    name: str = Field(pattern=r"^[^-\s]+$")
    x: int
    y: int
    metadata: ZoneMetadata

    # If metadata=None, we need to have the default values
    @field_validator("metadata", mode="before")
    @classmethod
    def handle_missing_metadata(cls, metadata: str | None) ->  Any:
        if metadata is None: #In case its None, we need the default values
            return {}  # an empty dict, gets filled with the default values
        return metadata

    @property
    def zone_type(self) -> ZoneTypes:
        return self.metadata.zone

    @property
    def color(self) -> str | None:
        return self.metadata.color

    @property
    def max_drones(self) -> int:
        return self.metadata.max_drones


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
        key, separator, value = metadata.partition("=")

        if metadata != " ".join(parts):
            err_type = "invalid_spacing"
            err_msg = (
                "Metadata must have no leading, "
                "trailing, or repeated spaces"
            )

        elif len(parts) > 1:
            err_type = "too_many_tags"
            err_msg = "Only one tag allowed"


        elif not separator or not key or not value:
            err_type = "invalid_structure"
            err_msg = "Expected '[max_link_capacity=<positive_integer>]'"


        elif key != "max_link_capacity":
            err_type = "invalid_tag"
            err_msg = "Expected '[max_link_capacity=...]'"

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
        zones = "\n".join(
            f"    - {zone.name} (x={zone.x}, y={zone.y})   max_drones={zone.max_drones}   type={zone.zone_type}"
            for zone in self.zones
        )

        connections = "\n".join(
            f"    - {connection.name}   max_link_capacity={connection.max_link_capacity}"
            for connection in self.connections
        )
        header = Colors.colorize("MAP OVERVIEW", "cyan", "bold")
        header_zones = Colors.colorize(
                f"Zones ({len(self.zones)})",
                "bold"
            )
        header_connections = Colors.colorize(
                f"Connections ({len(self.connections)})",
                "bold"
            )
        return (
            f"\n{header}\n"
            f"{'─' * 40}\n"
            f"Number of drones: {self.nb_drones}\n"
            f"Start zone:  {self.start_zone.name!r}  max_drones={self.start_zone.max_drones}\n"
            f"End zone:  {self.end_zone.name!r}  max_drones={self.end_zone.max_drones}\n"
            f"\n{header_zones}\n"
            f"{zones}\n"
            f"\n{header_connections}\n"
            f"{connections}\n"
            f"{'─' * 40}\n"
        )
