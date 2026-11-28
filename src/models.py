from pathlib import Path
from typing import Any
from enum import StrEnum
from pydantic import (
    BaseModel,
    Field,
    ValidationError,
    model_validator,
    field_validator
    )
import webcolors
from pydantic_core import PydanticCustomError

# Project modules

class ZoneTypes(StrEnum):
    NORMAL = "normal"
    BLOCKED = "blocked"
    RESTRICTED = "restricted"
    PRIORITY = "priority"


class ZoneMetadata(BaseModel):
    zone: ZoneTypes = ZoneTypes.NORMAL
    color: webcolors.IntegerRGB = Field(default=None)
    max_drones: int = Field(default=1, gt=0)

    model_config = {"extra": "forbid"}  # reject unknown metadata properties

    @field_validator("color", mode="before")
    def get_rgb(cls, color: str) -> webcolors.IntegerRGB:

        try:
            rgb = webcolors.name_to_rgb(color)

        except Exception as err:
            raise PydanticCustomError(
                    "invalid_color",
                    f"'{color}' is not valid"
                    )

        return rgb

    @model_validator(mode="before")
    @classmethod
    def get_tags(cls, metadata: Any) -> str | Any:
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

        tags = {}  # to keep track of the tags

        for tag in parts:
            key, separator, value = tag.partition("=")

            if not separator or not key or not value:
                err_type = "invalid_tag"
                err_msg = f"Invalid metadata tag: '{tag}'"

            elif key in tags:
                err_type = "duplicate_tag"
                err_msg = f"Duplicate metadata tag: '{key}'"

            else:
                tags[key] = value
                return tags # dict containing the tags, ready for field validation

        raise PydanticCustomError(err_type, err_msg)


class Zone(BaseModel):
    name: str = Field(pattern=r"^[^-\s]+$")
    x: int
    y: int
    metadata: ZoneMetadata

    # If metadata=None, we need to have the default values
    @field_validator("metadata", mode="before")
    @classmethod
    def handle_missing_metadata(cls, metadata: str | None) -> str | Any:
        if metadata is None: #In case its None, we need the default values
            return {}  # an empty dict, gets filled with the default values
        return metadata

    @property
    def zone_type(self) -> str:
        return self.metadata.zone

    @property
    def color(self) -> webcolors.IntegerRGB:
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


class Map(BaseModel):
    nb_drones: int = Field(gt=0)
    start_zone: Zone
    end_zone: Zone
    zones: list[Zone]
    connections: list[Connection]

    def show(self) -> None:
        print(f"nb_drones = {self.nb_drones}")
        start = self.start_zone
        end = self.end_zone
        print()
        print(f"start_zone = {start.name} {start.x} {start.y} {start.metadata}")
        print(f"end_zone = {end.name} {end.x} {end.y} {end.zone_type} {end.color} {end.max_drones}")
        print()
        for z in self.zones:
            print(f"zone = {z.name} {z.x} {z.y} {z.zone_type} {z.color} {z.max_drones}")
        print()
        for c in self.connections:
            print(f"connection = {c}")
