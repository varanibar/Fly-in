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

    turn_cost: int = field(init=False)
    occupancy: int = field(init=False, default=0)
    neighbors: list[Vertex] = field(init=False, default_factory=list, repr=False, compare=False)

    def __post_init__(self) -> None:
        self.is_priority = self.zone_type == ZoneTypes.PRIORITY
        self.is_restricted = self.zone_type == ZoneTypes.RESTRICTED
        self.is_blocked = self.zone_type == ZoneTypes.BLOCKED
        self.turn_cost = MovementCosts[self.zone_type.name].value


@dataclass(order=True) #heapq needs to be able to compare the objects in the queue. Ordering needs to be implemented
class QueueItem:
    turn: int
    cost: float
    vertex: Vertex = field(compare=False) #only compares the cost not the vertex objects

    def __repr__(self) -> str:
        return (
            f"("
            f"turn={self.turn}, "
            f"cost={self.cost}, "
            f"vertex={self.vertex.name}"
            f")"
        )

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

    path: list[QueueItem] = field(default_factory=list)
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

    def dijkstra(self, drone: Drone, turns: dict[int, Turn])-> list[QueueItem]:
        start: Vertex = self._vertices[self._start_zone.name]
        end: Vertex = self._vertices[self._end_zone.name]

        best_costs: dict[str, float] = {
            name: float("inf") for name in self._vertices
            }            # zone name: cheapest cost found
        print(f"best_costs={best_costs}")

        came_from: dict[str, str | None] = {
            name: None for name in self._vertices
            }    # zone name: zone we came from

        queue: list[QueueItem] = [QueueItem(0, 0, start)]

        best_costs[start.name] = 0
        while queue:
            print(f"QUEUE = {queue}")
            item: QueueItem = heapq.heappop(queue)
            current = item.vertex

            best_cost = best_costs[current.name]
            if best_cost < item.cost:
                continue

            if current.is_end:
                break

            for neighbor in current.neighbors:
                print(neighbor.name)
                if neighbor.is_blocked:
                    continue

                nbr_new_cost = item.cost + neighbor.turn_cost
                nbr_best_cost = best_costs[neighbor.name]
                if nbr_new_cost < nbr_best_cost:
                    best_costs[neighbor.name] =  nbr_new_cost
                    came_from[neighbor.name] = current.name

                    new_item = QueueItem(0, nbr_new_cost, neighbor)
                    heapq.heappush(queue, new_item)

        if best_costs[end.name] == float("inf"):
            raise ValueError("No path from start to end")

        path: list[str] = []
        name: str | None = end.name
        while name is not None:
            path.append(name)
            name = came_from[name]

        return path[::-1]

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

    # def _plan_movement(self, drone: Drone, turn: Turn) -> None:
    #     #check capacities
    #     #register reservations
    #     src = drone.current_vertex
    #     idx_dst = drone.path_index + 1
    #     dst = drone.path[idx_dst]
    #     link = self._links[(src.name, dst.name)]

    #     #turn's link reservation information
    #     turn_link_rsvns: dict[str, list[int]] = turn.link_reservations

    #     link_name: str = link.name
    #     link_rsvn: list[int] = turn_link_rsvns.setdefault(link_name, [])

    #     reserved_link_capacity: int = len(link_rsvn)
    #     if reserved_link_capacity >= link.max_link_capacity:
    #         return  #drone cant move: link is fully reserved in this turn

    #     #turn's dst vertex reservation information
    #     turn_vertex_rsvns: dict[str, list[int]] = turn.vertex_reservations

    #     dst_name: str = dst.name
    #     dst_rsvn: list[int] = turn_vertex_rsvns.setdefault(dst_name, [])

    #     reserved_vertex_capacity = len(dst_rsvn)
    #     if dst.is_restricted: # if drone stays in the connection
    #         if reserved_vertex_capacity >= dst.max_drones:
    #             return

    #     turn.link_reservations[link.name].append(drone.drone_id)
    #     turn.vertex_reservations[dst.name].append(drone.drone_id)


    # def _execute_movement(self, drone: Drone, turn: Turn) -> None:
    #     # update positions
    #     # update occupancies
    #     # record the movement
    #     src = drone.current_vertex
    #     idx_dst = drone.path_index + 1
    #     dst = drone.path[idx_dst]
    #     link = self._links[(src.name, dst.name)]

    #     # update zone occupancies
    #     src.occupancy -= 1
    #     dst.occupancy += 1

    #     # update drone position
    #     drone.current_vertex = dst
    #     drone.path_index += 1


    def _move_drone(self, drone: Drone, turn: Turn) -> None:
        print(f"-----\nDRONE {drone.drone_id}")
        src = drone.current_vertex
        dst = drone.path[drone.path_index + 1]
        link = self._links[(src.name, dst.name)]

        reserved_link_capacity = len(turn.link_reservations.setdefault(link.name,[]))
        if reserved_link_capacity >= link.max_link_capacity:
            return  #drone couldnt move: link fully occupied in this turn

        reserved_vertex_capacity = len(turn.vertex_reservations.setdefault(dst.name,[]))
        if dst.is_restricted: # if drone stays in the connection
            if reserved_vertex_capacity >= dst.max_drones:
                return #the zone will be full and drone wont complete its movement if zone is already reserved
            movement = f"D{drone.drone_id}-{link.name}"
            src.occupancy -= 1 # frees espace in src
            link.occupancy += 1 # takes up espace in the link
            drone.in_transit = link # link object

        else:
            if not dst.is_end: #zone capacity check for all except vertex
                if dst.occupancy >= dst.max_drones:
                    return #drone couldnt move: zone fully occupied

            movement = f"D{drone.drone_id}-{dst.name}"

            src.occupancy -= 1
            dst.occupancy += 1
            drone.current_vertex = dst
            drone.path_index += 1

        turn.link_reservations[link.name].append(drone.drone_id)
        turn.vertex_reservations[dst.name].append(drone.drone_id)
        turn.movements.append(movement)

    def _complete_transit(self, drone: Drone, turn: Turn) -> None:
        print(f"----\nDRONE {drone.drone_id}")
        print(f"IN TRANSIT IN {drone.in_transit.name!r}")
        print(f"reserved_vertices={turn.vertex_reservations}\n----")
        dst = drone.path[drone.path_index + 1]

        if not dst.is_end:
            if dst.occupancy >= dst.max_drones:
                raise RuntimeError("DRONE CANT STAY IN CONNECTION AGAIN")

        movement = f"D{drone.drone_id}-{dst.name}"

        link = drone.in_transit
        link.occupancy -= 1
        dst.occupancy += 1
        drone.current_vertex = dst
        drone.path_index += 1

        drone.in_transit = None
        turn.movements.append(movement)

    def _simulate(self) -> dict[int, Turn]:
        current_turn = 0
        simulation: dict[int, Turn] = {current_turn: Turn(turn_id=current_turn)}
        print(simulation)

        while not all(
                drone.current_vertex.is_end for drone in self._drones
            ):
            current_turn += 1
            if not current_turn in simulation:
                simulation.setdefault(current_turn, Turn(current_turn))

            print(f"CURRENT TURN = {current_turn}")
            print(f">>INITIAL STATE = {simulation[current_turn]}")
            for drone in self._drones:
                if drone.current_vertex.is_end:
                    continue
                if drone.in_transit:
                    self._complete_transit(drone, simulation[current_turn])
                else:
                    self._move_drone(drone, simulation[current_turn])

            if not simulation[current_turn].movements:
                raise RuntimeError("No drones can move")
            print(f">>FINAL STATE = {simulation[current_turn]}")
            print()
            print(f"zone states = ")
            for vertex in self._vertices:
                print(f"        {vertex}: {self._vertices[vertex].occupancy}")
            print()
            print(f"link states = ")
            for link in self._links:
                print(f"        {link}: {self._links[link].occupancy}")
            print()
        return simulation

    def _plan_paths(self):
        turns: dict[int, Turn] = {0: Turn(0)}

        for drone in self._drones:
            print(f" path before = {drone.path}")
            drone.path = self.dijkstra(drone, turns)
            print(f" path after  = {drone.path}\n")


    # def print_turns(self, simulation: dict[int, Turn]) -> None:
    #     for _, turn in simulation.items():
    #         line = " ".join(movement for movement in turn.movements)
    #         if line:
    #             print(f"{line}")

    # def print_simulation(self, simulation: dict[int, Turn]) -> None:
    #     for _, turn in simulation.items():
    #         print(turn)

    def run(self) -> None:
        self._plan_paths()


        # path = self.dijkstra()
        # path_vertices: list[Vertex] = [
        #     self._vertices[name] for name in path
        #     ]        # list of vertices that belong to the path
        # print(f"path = {path}\n")
        # for drone in self._drones:
        #     drone.path = path_vertices.copy()
        # print()
        # simulation = self._simulate()
        # print("-"*40)
        # self.print_simulation(simulation)
        # print("-"*40)
        # self.print_turns(simulation)







