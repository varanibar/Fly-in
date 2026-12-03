from .models import Map, Zone, Connection, ZoneTypes
from dataclasses import dataclass, field
from enum import IntEnum

class MovementCosts(IntEnum):
    NORMAL = 1
    BLOCKED = 99999
    RESTRICTED = 2
    PRIORITY = 1

@dataclass
class Vertex():
    name: str
    x: int
    y: int
    zone_type: str
    color: str | None
    max_drones: int
    is_start: bool =  field(init=False)
    is_end: bool =  field(init=False)
    is_priority: bool =  field(init=False)
    is_blocked: bool = field(init=False)
    turns_cost: int = field(init=False)
    current_drones: int = field(init=False)

    def __post_init__(self) -> None:
        self.is_priority = self.zone_type == "PRIORITY"
        self.is_blocked = self.zone_type == "BLOCKED"
        self.turns_cost = MovementCosts[self.zone_type].value
        self.current_drones = 0
        self.is_start = False
        self.is_end = False


class Graph:
    def __init__(self, map: Map) -> None:
        self._nb_drones = map.nb_drones
        self._start_zone = map.start_zone
        self._end_zone = map.end_zone
        self._zones = map.zones
        self._connections = map.connections
        self._neighbors = 0
        self._vertices = self._create_vertex()

    def _get_edges(self):
        pass

    def _create_vertex(self) -> list[Vertex]:
        vertices = []
        for zone in self._zones:
            vertex = Vertex(
                name=zone.name,
                x=zone.x,
                y=zone.y,
                zone_type=zone.zone_type.name,
                color=zone.color,
                max_drones=zone.max_drones
            )
            vertices.append(vertex)
        zone = self._start_zone
        vertex = Vertex(
            name=zone.name,
            x=zone.x,
            y=zone.y,
            zone_type=zone.zone_type.name,
            color=zone.color,
            max_drones=zone.max_drones
        )
        vertex.is_start = True
        vertices.append(vertex)
        zone = self._end_zone
        vertex = Vertex(
            name=zone.name,
            x=zone.x,
            y=zone.y,
            zone_type=zone.zone_type.name,
            color=zone.color,
            max_drones=zone.max_drones
        )
        vertex.is_end = True
        vertices.append(vertex)
        print(vertices)



