# Built-in modules
from __future__ import annotations
from dataclasses import dataclass, field
from enum import IntEnum
import heapq

# Project modules
from .models import Map, Zone, Connection, ZoneTypes

class MovementCosts(IntEnum):
    NORMAL = 1
    BLOCKED = 99999
    RESTRICTED = 2
    PRIORITY = 1


@dataclass
class Vertex:
    name: str
    x: int
    y: int
    zone_type: ZoneTypes
    color: str | None
    max_drones: int

    is_start: bool = False
    is_end: bool = False

    is_priority: bool = field(init=False)
    is_restricted: bool = field(init=False)
    is_blocked: bool = field(init=False)

    cost: int = field(init=False)
    occupancy: int = field(init=False, default=0)
    neighbors: list[Vertex] = field(init=False, default_factory=list, repr=False, compare=False)

    def __post_init__(self) -> None:
        self.is_priority = self.zone_type == ZoneTypes.PRIORITY
        self.is_restricted = self.zone_type == ZoneTypes.RESTRICTED
        self.is_blocked = self.zone_type == ZoneTypes.BLOCKED
        self.cost = MovementCosts[self.zone_type.name].value


@dataclass
class Link:
    connection: Connection = field(repr=False)

    name: str = field(init=False)
    max_link_capacity:  int = field(init=False, default=1)
    occupancy: int = field(init=False, default=0)
    def __post_init__(self) -> None:
        self.name = self.connection.name
        self.max_link_capacity = self.connection.max_link_capacity


@dataclass
class Drone:
    drone_id: int
    current_vertex: Vertex

    path: list[tuple[int, str]] = field(default_factory=list)
    path_index: int = field(init=False, default=0)

    in_transit: Link | None = field(init=False, default=None)

    def __repr__(self) -> str:
        return (
            f"Drone("
            f"drone_id={self.drone_id}, "
            f"current_vertex={self.current_vertex.name!r}, "
            f"path={[vertex.name for vertex in self.path]}, "
            f"path_index={self.path_index} "
            f"in_transit={self.in_transit}"
            f")"
        )


@dataclass
class Turn:
    turn_id: int

    link_reservations: dict[str, list[int]] = field(
        init=False,
        default_factory=dict
        )

    vertex_reservations: dict[str, list[int]] = field(
        init=False,
        default_factory=dict
        )

    movements: list[str] = field(
        init=False,
        default_factory=list
        )

    def __repr__(self) -> str:
        return (
            f"Turn("
            f"turn_id={self.turn_id}, "
            f"link_reservations={self.link_reservations}, "
            f"vertex_reservations={self.vertex_reservations} "
            f"movements={self.movements}"
            f")"
        )

    def __str__(self) -> str:
        link_reservations= "".join([
            f"    {link!r}={drones}\n"
            for link, drones in self.link_reservations.items()]
            )

        vertex_reservations = "".join([
            f"    {vertex!r}={drones}\n"
            for vertex, drones in self.vertex_reservations.items()
        ])

        movements = "".join(
            [
            f"    movements={movement!r}\n"
            for movement in self.movements
            ]
        )
        return (
            f"-------->TURN {self.turn_id}<--------\n"
            f"link_reservations:\n{link_reservations}\n"
            f"vertex_reservations:\n{vertex_reservations}\n"
            f"movements:\n{movements}\n"
        )


class Graph:
    def __init__(self, map_data: Map) -> None:
        self._nb_drones = map_data.nb_drones
        self._start_zone = map_data.start_zone
        self._end_zone = map_data.end_zone
        self._zones = map_data.zones
        self._connections = map_data.connections

        self._vertices = self._create_vertices()
        self._connect_vertices()
        self._links = self._build_links()
        self._drones = self._create_drones()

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
        # more information than the zone class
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

    def _build_links(self) -> dict[tuple[str, str], Link]:
        links: dict[tuple[str, str], Link] = {}

        for connection in self._connections:
            a, b = connection.start, connection.end
            link = Link(connection)

            links[(a, b)] = link
            links[(b, a)] = link

        return links

    def _create_drones(self) -> list[Drone]:
        start: Vertex = self._vertices[self._start_zone.name]
        end: Vertex = self._vertices[self._end_zone.name]
        start.occupancy = self._nb_drones
        end.max_drones = self._nb_drones

        drones: list[Drone] = []

        for drone_id in range(1, self._nb_drones +1):
            drone = Drone(
                drone_id=drone_id,
                current_vertex=start
                )
            drones.append(drone)

        return drones

    # def check_link(self, link: Link, arrival_turn: int, turns: dict[int, Turn]) -> bool:
    #     print(f"\nCHECK LINK:")
    #     turns.setdefault(arrival_turn, Turn(arrival_turn))
    #     turn = turns[arrival_turn]
    #     if not turn.link_reservations:
    #         reserved_link_capacity = 0
    #     else:
    #         reserved_link_capacity = len(turn.link_reservations)
    #     print(f" turn.link_reservations={turn.link_reservations}")

    #     print(f"   reserved_link_capacity={reserved_link_capacity}")
    #     print(f"   link.max_link_capacity={link.max_link_capacity}")
    #     if reserved_link_capacity >= link.max_link_capacity:
    #         return False  #drone couldnt move: link fully occupied in this turn
    #     return True

    # def check_vertex(self, src: Vertex, dst:Vertex, arrival_turn: int, turns: dict[int, Turn]) -> bool:
    #     print(f"\nCHECK VERTEX")
    #     print(f"arrival_turn={arrival_turn}")
    #     turn = turns.setdefault(arrival_turn, Turn(arrival_turn))
    #     if not turn.vertex_reservations:
    #         reserved_vertex_capacity = 0
    #     else:
    #         reserved_vertex_capacity = len(turn.vertex_reservations)
    #     print(f" turn.vertex_reservations={turn.vertex_reservations}")
    #     if dst.is_restricted: # if drone stays in the connection
    #         if reserved_vertex_capacity >= dst.max_drones:
    #             print(f"reserved_vertex_capacity={reserved_vertex_capacity}")
    #             print(f"dst.max_drones={dst.max_drones}")
    #             return False #the zone will be full and drone wont complete its movement if zone is already reserved

    #     else:
    #         if not dst.is_end: #zone capacity check for all except end
    #             if dst.occupancy >= dst.max_drones:
    #                 print(f"dst.occupancy={dst.occupancy}")
    #                 print(f"dst.max_drones={dst.max_drones}")
    #                 return False #drone couldnt move: zone fully occupied
    #     return True

    def _build_path(
            self,
            previous: dict[tuple[int, str], tuple[int, str] | None],
            state: tuple[int, str] | None
            ) -> list[tuple[int, str]]:

        path: list[tuple[int, str]] = []

        # Follow the predecessors from end to start.
        while state is not None:
            path.append(state)
            state = previous[state]

        # Reverse the path to obtain chronological order.
        return path[::-1]

    def path_finding(
            self,
            turns: dict[int, Turn]
            )-> list[tuple[int, str]]:
        start: Vertex = self._vertices[self._start_zone.name]

        # Queue items: (arrival_turn, priority, vertex_name)
        # Priority zones are preferred when arrival turns are equal.
        queue: list[tuple[int, int, str]] = [
            (0, 1, start.name)
        ]
        # States: (arrival_turn, vertex_name)
        #
        # Maps each discovered state to its predecessor.
        # Also prevents exploring the same state twice.
        previous: dict[tuple[int, str], tuple[int, str] | None] = {
            (0, start.name): None
        }

        # Prevent infinite exploration caused by waiting
        # or moving repeatedly between the same vertices.
        max_turn = max(turns, default=0) + 2 * len(self._vertices)

        while queue:
            # Explore the earliest reachable state.
            turn_id, _, name = heapq.heappop(queue)
            src = self._vertices[name]

            # Stop searching once the end zone is reached.
            if src.is_end:
                last_state = (turn_id, name)
                path = self._build_path(previous, last_state)
                return path

            # OPTION 1: Move to a neighboring vertex

            for dst in src.neighbors:

                if dst.is_blocked:
                    continue

                # Calculate when the drone reaches the destination.
                # Normal / priority: in 1 turn
                # Restricted: in 2 turns
                arrival_turn = turn_id + dst.cost
                state = (arrival_turn, dst.name)

                # Skip states outside the search limit or
                # states that have already been discovered.
                if arrival_turn > max_turn or state in previous:
                    continue

                # Check connection capacity on the turn
                # when the drone starts its movement.
                link = self._links[(src.name, dst.name)]

                movement_turn = turn_id + 1
                turn = turns.get(movement_turn, Turn(movement_turn))

                reserved_link_capacity

        return path


    def _plan_paths(self) -> dict[int, Turn]:
        turns: dict[int, Turn] = {}

        for drone in self._drones:
            drone.path = self.path_finding(turns)
            print(f" path after  = {drone.path}\n")


    def run(self) -> None:
        self._plan_paths()








