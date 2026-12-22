# Built-in modules
from __future__ import annotations
from dataclasses import dataclass, field, InitVar
from enum import IntEnum

# Project modules
from .models import Map, Zone, Connection, ZoneTypes


class MovementCosts(IntEnum):
    NORMAL = 1
    BLOCKED = 0
    RESTRICTED = 2
    PRIORITY = 1


@dataclass
class Vertex:
    zone: InitVar[Zone]

    name: str = field(init=False)
    x: int = field(init=False)
    y: int = field(init=False)
    zone_type: ZoneTypes = field(init=False)
    color: str = field(init=False)
    capacity: int = field(init=False)

    is_start: bool = False
    is_end: bool = False

    is_priority: bool = field(init=False)
    is_restricted: bool = field(init=False)
    is_blocked: bool = field(init=False)

    cost: int = field(init=False)
    occupancy: int = field(init=False, default=0)

    neighbors: list[Vertex] = field(
        init=False,
        default_factory=list,
        repr=False,
        compare=False
        )

    def __post_init__(self, zone: Zone) -> None:
        self.name = zone.name
        self.x = zone.x
        self.y = zone.y
        self.zone_type=zone.zone_type
        self.color = zone.color
        self.capacity = zone.max_drones

        self.is_priority = self.zone_type == ZoneTypes.PRIORITY
        self.is_restricted = self.zone_type == ZoneTypes.RESTRICTED
        self.is_blocked = self.zone_type == ZoneTypes.BLOCKED

        self.cost = MovementCosts[self.zone_type.name].value


@dataclass
class Link:
    connection: InitVar[Connection]

    name: str = field(init=False)
    start: str  = field(init=False)
    end: str = field(init=False)
    capacity:  int = field(init=False)

    occupancy: int = field(init=False, default=0)

    def __post_init__(self, connection: Connection) -> None:
        self.start = connection.start
        self.end = connection.end
        self.name = connection.name
        self.capacity = connection.max_link_capacity


class Graph:
    def __init__(self, map_data: Map) -> None:
        self._start_zone = map_data.start_zone
        self._end_zone = map_data.end_zone
        self._zones = map_data.zones
        self._connections = map_data.connections


        self.vertices = self._create_vertices()
        self._connect_vertices()
        self.links = self._build_links()
        self.start = self.vertices[self._start_zone.name]
        self.end = self.vertices[self._end_zone.name]

    def _create_vertices(self) -> dict[str, Vertex]:
        # central dictionary where we can retrieve
        # any vertex by its unique name
        vertices: dict[str, Vertex] = {}
        start_zone = self._start_zone
        end_zone = self._end_zone

        vertices[start_zone.name] = Vertex(
            zone=start_zone, is_start=True
            )

        for zone in self._zones:
            vertices[zone.name] = Vertex(zone)

        vertices[end_zone.name] = Vertex(
            zone=end_zone, is_end=True
            )

        return vertices


    def _connect_vertices(self) -> None:
        for connection in self._connections:
            vertex_a = self.vertices[connection.start]
            vertex_b = self.vertices[connection.end]

            vertex_a.neighbors.append(vertex_b)
            vertex_b.neighbors.append(vertex_a)


    def _build_links(self) -> dict[tuple[str, str], Link]:
        links: dict[tuple[str, str], Link] = {}

        for connection in self._connections:
            a, b = connection.start, connection.end
            link = Link(connection)

            links[(a, b)] = link
            links[(b, a)] = link

        return links

