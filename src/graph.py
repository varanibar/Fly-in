from .models import Map, Zone, Connection, ZoneTypes
from dataclasses import dataclass, field
from enum import IntEnum
import heapq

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

Costs = dict[str, float]            # zone name -> cheapest cost found
CameFrom = dict[str, str | None]    # zone name -> zone we came from
Adjacency = dict[str, list[str]]    # zone name -> list of neighbor names

@dataclass
class QueueItem:
    cost: float
    name: str

Queue = list[QueueItem]

class Graph:
    def __init__(self, map: Map) -> None:
        self._nb_drones = map.nb_drones
        self._start_zone = map.start_zone
        self._end_zone = map.end_zone
        self._zones = map.zones
        self._connections = map.connections

        self._vertices = self._create_vertices()
        self._adjacency = self._build_adjacency()
        self._path = self.dijkstra()
        print(self._path)

    def _create_vertices(self) -> dict[str, Vertex]:
        vertices: dict[str, Vertex] = {}

        vertices[self._start_zone.name] = self._make_vertex(self._start_zone, True, False)
        for zone in self._zones:
            vertices[zone.name] = self._make_vertex(zone, False, False)
        vertices[self._end_zone.name] = self._make_vertex(self._end_zone, False, True)

        for name, vertex in vertices.items():
            print(f"{name} x={vertex.x} y={vertex.y}")

        return vertices

    @staticmethod
    def _make_vertex(zone: Zone, is_start: bool, is_end: bool) -> Vertex:
        vertex = Vertex(
            name=zone.name, x=zone.x, y=zone.y,
            zone_type=zone.zone_type.name,
            color=zone.color,
            max_drones=zone.max_drones
        )

        if is_start:
            vertex.is_start = True
        elif is_end:
            vertex.is_end = True

        return vertex

    def _build_adjacency(self) -> Adjacency:
        adjacency: Adjacency = {name: [] for name in self._vertices}

        for connection in self._connections:
            a, b = connection.start, connection.end
            adjacency[a].append(b)
            adjacency[b].append(a)

        isolated = list(filter(lambda zone: adjacency[zone] == [], adjacency))
        if isolated:
            raise ValueError(f"Found isolated zones {isolated}")

        return adjacency

    def dijkstra(self)-> list[str]:
        start: str = self._start_zone.name
        end: str = self._end_zone.name

        costs: Costs = {name: float("inf") for name in self._vertices}
        costs[start] = 0
        previous: CameFrom = {name: None for name in self._vertices}
        queue: Queue = [QueueItem(0, start)]

        while queue:
            current = heapq.heappop(queue)
            logged_cost = costs[current.name]
            if current.cost > logged_cost:
                continue
            if current.name == end:
                break
            adjacency = self._adjacency[current.name]
            for neighbor in adjacency:
                vertex = self._vertices[neighbor]
                if vertex.is_blocked:
                    continue
                cost_to_neighbor = vertex.turns_cost
                new_cost = current.cost + cost_to_neighbor
                logged_cost = costs[neighbor]
                if new_cost < logged_cost:
                    costs[neighbor] = new_cost
                    previous[neighbor] = current.name
                    heapq.heappush(queue, QueueItem(new_cost, neighbor))

        if costs[end] == float("inf"):
            raise ValueError("No path from start to end")
        path: list[str] = []
        node: str | None = end

        while node is not None:
            path.append(node)
            node = previous[node]

        return path[::-1]






