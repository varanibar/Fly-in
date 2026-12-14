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
    zone_type: ZoneTypes
    color: str | None
    max_drones: int

    is_start: bool = False
    is_end: bool = False

    is_priority: bool = field(init=False)
    is_blocked: bool = field(init=False)
    turns_cost: int = field(init=False)
    current_drones: int = field(init=False, default=0)
    neighbors: list[Vertex] = field(init=False, default_factory=list, repr=False, compare=False)

    def __post_init__(self) -> None:
        self.is_priority = self.zone_type.name == ZoneTypes.PRIORITY.name
        self.is_blocked = self.zone_type.name == ZoneTypes.BLOCKED.name
        self.turns_cost = MovementCosts[self.zone_type.name].value


Costs = dict[str, float]            # zone name -> cheapest cost found
CameFrom = dict[str, str | None]    # zone name -> zone we came from
Adjacency = dict[str, list[Vertex]]    # zone name -> list of neighbor names
Turns = dict[int, list[str]]        # turn number -> list of moves that happen that turn
Links = dict[tuple[str, str], Connection]    # (zone, zone) -> its connection

@dataclass(order=True) #heapq needs to be able to compare the objects in the queue. Ordering needs to be implemented
class QueueItem:
    cost: float
    vertex: Vertex = field(compare=False) #only compares the cost not the vertex objects


class Graph:
    def __init__(self, map: Map) -> None:
        self._nb_drones = map.nb_drones
        self._start_zone = map.start_zone
        self._end_zone = map.end_zone
        self._zones = map.zones
        self._connections = map.connections

        self._vertices = self._create_vertices()
        self._connect_vertices()
        self._adjacency = self._build_adjacency()
        self._links = self._build_links()

    def _create_vertices(self) -> dict[str, Vertex]:
        # central dictionary where we can retrieve
        # any vertex by its unique name
        vertices: dict[str, Vertex] = {}
        start_zone = self._start_zone
        end_zone = self._end_zone

        vertices[start_zone.name] = self._make_vertex(
            zone=start_zone, is_start=True
            )

        for zone in self._zones:
            vertices[zone.name] = self._make_vertex(zone)

        vertices[end_zone.name] = self._make_vertex(
            zone=end_zone, is_end=True
            )

        return vertices

    @staticmethod
    def _make_vertex(
                zone: Zone,
                is_start: bool = False,
                is_end: bool = False
                ) -> Vertex:
        # Creating a vertex from a zone, this object contains
        # more information than the zone class (maybe i can just use zone?)
        return Vertex(
            name=zone.name,
            x=zone.x,
            y=zone.y,
            zone_type=zone.zone_type,
            color=zone.color,
            max_drones=zone.max_drones,
            is_start=is_start,
            is_end=is_end
        )

    def _connect_vertices(self) -> None:
        for connection in self._connections:
            vertex_a = self._vertices[connection.start]
            vertex_b = self._vertices[connection.end]

            vertex_a.neighbors.append(vertex_b)
            vertex_b.neighbors.append(vertex_a)


    def _build_adjacency(self) -> Adjacency:
        adjacency: Adjacency = {
            name: [] for name in self._vertices
            }

        for connection in self._connections:
            a = self._vertices[connection.start]
            b = self._vertices[connection.end]

            adjacency[a.name].append(b)
            adjacency[b.name].append(a)

        return adjacency

    def _build_links(self) -> Links:
        links: Links = {}

        for connection in self._connections:
            a, b = connection.start, connection.end

            links[(a, b)] = connection
            links[(b, a)] = connection

        return links


    def dijkstra(self)-> list[str]:
        start: Vertex = self._vertices[self._start_zone.name]
        end: Vertex = self._vertices[self._end_zone.name]

        best_costs: Costs = {name: float("inf") for name in self._vertices}
        came_from: CameFrom = {name: None for name in self._vertices}
        queue: list[QueueItem] = [QueueItem(0, start)]

        best_costs[start.name] = 0
        print(best_costs)
        while queue:
            print(queue)
            item: QueueItem = heapq.heappop(queue) #information about the current search candidate
            current = item.vertex                  #the vertex currently being explored
            logged_cost = best_costs[current.name] #last cost 
            print(f"current = {current}")
            print(f"current.turns_cost = {item.cost}")
            print(f"logged_cost = {logged_cost}")
            if item.cost > logged_cost:
                continue
            if current.is_end:
                break
            print(f"current = {current}")
            print(f"neighbors = {current.neighbors}")
            for neighbor in current.neighbors:
                if neighbor.is_blocked:
                    continue
                new_cost = current.turns_cost + neighbor.turns_cost
                logged_cost = best_costs[neighbor.name]
                if new_cost < logged_cost:
                    best_costs[neighbor.name] = new_cost
                    came_from[neighbor.name] = current.name
                    heapq.heappush(queue, QueueItem(new_cost, neighbor.name))

        print(best_costs)
        if best_costs[end.name] == float("inf"):
            raise ValueError("No path from start to end")

        path: list[str] = []
        node: str | None = end
        while node is not None:
            path.append(node)
            node = came_from[node]

        return path[::-1]

    def path_to_turns(self, path: list[str]) -> Turns:
        print(f"path = {path}")
        turns: Turns = {}
        for id in range(1, self._nb_drones + 1):
            print(f"DRONE {id}")
            current_turn: int = id - 1
            print(f"current_turn = {current_turn}")

            for i in range(len(path) - 1):
                src_zone: str = path[i]
                dst_zone: str = path[i + 1]
                cost_to_dst: int = self._vertices[dst_zone].turns_cost

                print(f"src={src_zone}  dst={dst_zone}  cost_to_dst={cost_to_dst}")

                if cost_to_dst == 2:
                    link = self._links[(src_zone, dst_zone)]
                    current_turn += 1
                    print(f"current_turn = {current_turn}")
                    if current_turn not in turns:
                        turns[current_turn] = []
                    movement = f"D{id}-{link.name}"
                    turns[current_turn].append(movement)
                    print(turns)

                current_turn += 1
                print(f"current_turn = {current_turn}")
                if current_turn not in turns:
                    turns[current_turn] = []
                movement = f"D{id}-{dst_zone}"
                turns[current_turn].append(movement)
                print(turns)
                print()

        return turns

    def print_turns(self, turns: Turns) -> None:
        for turn in turns:
            print(f"turn={turn}  ",end="")
            print(f"{turns[turn]}")

    def run(self) -> None:
        path = self.dijkstra()
        turns = self.path_to_turns(path)
        self.print_turns(turns)





