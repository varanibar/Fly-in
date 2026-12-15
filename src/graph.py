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
    current_drones: int = field(init=False, default=0)
    neighbors: list[Vertex] = field(init=False, default_factory=list, repr=False, compare=False)

    def __post_init__(self) -> None:
        self.is_priority = self.zone_type == ZoneTypes.PRIORITY
        self.is_restricted = self.zone_type == ZoneTypes.RESTRICTED
        self.is_blocked = self.zone_type == ZoneTypes.BLOCKED
        self.turn_cost = MovementCosts[self.zone_type.name].value



@dataclass(order=True) #heapq needs to be able to compare the objects in the queue. Ordering needs to be implemented
class QueueItem:
    cost: float
    vertex: Vertex = field(compare=False) #only compares the cost not the vertex objects

@dataclass
class Link:
    connection: Connection = field(repr=False)

    name: str = field(init=False)
    max_link_capacity:  int = field(init=False, default=1)
    current_drones: int = field(init=False, default=0)
    def __post_init__(self) -> None:
        self.name = self.connection.name
        self.max_link_capacity = self.connection.max_link_capacity

@dataclass
class Drone:
    drone_id: int
    current_vertex: Vertex

    path: list[Vertex] = field(default_factory=list)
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
    links_to_be_used: dict[str, list[int]] = field(init=False,default_factory=dict)
    movements: list[str] = field(default_factory=list)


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

    def dijkstra(self)-> list[str]:
        start: Vertex = self._vertices[self._start_zone.name]
        end: Vertex = self._vertices[self._end_zone.name]

        best_costs: dict[str, float] = {
            name: float("inf") for name in self._vertices
            }            # zone name: cheapest cost found

        came_from: dict[str, str | None] = {
            name: None for name in self._vertices
            }    # zone name: zone we came from

        queue: list[QueueItem] = [QueueItem(0, start)]

        best_costs[start.name] = 0
        idx = 0
        while queue:
            # print(f"\nITERATION = {idx}")
            idx += 1
            # print(f"QUEUE[{len(queue)}] = {[(item.cost ,item.vertex.name) for item in queue]}")
            item: QueueItem = heapq.heappop(queue)
            current = item.vertex
            # print(f"POPPED = {current.name}")

            best_cost = best_costs[current.name]
            # print(f"best_cost = {best_cost}     vs      item.cost={item.cost}       -> {best_cost < item.cost}")
            if best_cost < item.cost:
                continue

            if current.is_end:
                break

            # print(f"QUEUE BEFORE NEIGHBORS[{len(queue)}] = {[(item.cost ,item.vertex.name) for item in queue]}")
            # print(f"    NEIGHBORS(len={len(current.neighbors)}) = {[nbr.name for nbr in current.neighbors]}")
            for neighbor in current.neighbors:
                # print(f"        NEIGHBOR={neighbor.name} ----- is_blocked:{neighbor.is_blocked}")
                if neighbor.is_blocked:
                    continue
                nbr_new_cost = item.cost + neighbor.turn_cost
                nbr_best_cost = best_costs[neighbor.name]
                # print(f"        nbr_new_cost={nbr_new_cost}     vs      nbr_best_cost={nbr_best_cost}       ->{nbr_new_cost < nbr_best_cost}")
                if nbr_new_cost < nbr_best_cost:
                    best_costs[neighbor.name] =  nbr_new_cost
                    came_from[neighbor.name] = current.name

                    new_item = QueueItem(nbr_new_cost, neighbor)
                    heapq.heappush(queue, new_item)
                    # print(f"        >>>>NEW ITEM = ({new_item.cost}, {new_item.vertex.name})")

                    # print(f"        >>>>QUEUE = {[(i.cost , i.vertex.name) for i in queue]}")

            # print(f"QUEUE AFTER NEIGHBORS[{len(queue)}] = {[(item.cost ,item.vertex.name) for item in queue]}")

        # print("\nBEST COSTS =")
        # print(best_costs)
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
        start.current_drones = self._nb_drones
        end.max_drones = self._nb_drones

        drones: list[Drone] = []

        for drone_id in range(1, self._nb_drones +1):
            drone = Drone(
                drone_id=drone_id,
                current_vertex=start
                )
            drones.append(drone)

        return drones

    def _move_drone(self, drone: Drone, turn: Turn) -> None:
        print(f"DRONE {drone.drone_id}")
        src = drone.current_vertex
        dst = drone.path[drone.path_index + 1]

        link = self._links[(src.name, dst.name)]
        links_to_be_used = turn.links_to_be_used
        used_link_capacity = len(links_to_be_used.setdefault(link.name,[]))
        if used_link_capacity >= link.max_link_capacity:
            return  #drone couldnt move: link fully occupied in this turn

        links_to_be_used[link.name].append(drone.drone_id)
        #regarless if it stays or goes, the link capacity must be respected
        print(links_to_be_used)

        if dst.is_restricted: # if drone stays in the connection
            movement = f"D{drone.drone_id}-{link.name}"
            src.current_drones -= 1 # frees espace in src
            link.current_drones += 1 # takes up espace in the link
            drone.in_transit = link # link object

        else:
            if not dst.is_end: #zone capacity check for all except vertex
                if dst.current_drones >= dst.max_drones:
                    return #drone couldnt move: zone fully occupied


            movement = f"D{drone.drone_id}-{dst.name}"

            src.current_drones -= 1
            dst.current_drones += 1
            drone.current_vertex = dst
            drone.path_index += 1

        turn.movements.append(movement)


    # def _check_link_occupancy(self):
    #     src = drone.current_vertex
    #     dst = drone.path[drone.path_index + 1]
    #     link = self._links[(src.name, dst.name)]

    def _complete_transit(self, drone: Drone, turn: Turn) -> None:
        print(f"DRONE {drone.drone_id}")
        print(f"IN TRANSIT IN {drone.in_transit.name!r}")
        dst = drone.path[drone.path_index + 1]

        if not dst.is_end:
            if dst.current_drones >= dst.max_drones:
                raise RuntimeError("DRONE CANT STAY IN CONNECTION AGAIN")
            print(turn.links_to_be_used)

        movement = f"D{drone.drone_id}-{dst.name}"

        link = drone.in_transit
        link.current_drones -= 1
        dst.current_drones += 1
        drone.current_vertex = dst
        drone.path_index += 1

        drone.in_transit = None
        turn.movements.append(movement)

    def _simulate(self) -> dict[int, Turn]:
        current_turn = 0
        simulation: dict[int, Turn] = {current_turn: Turn(turn_id=current_turn)}
        print(simulation)

        drones = self._drones

        while not all(
                drone.current_vertex.is_end for drone in drones
            ):
            current_turn += 1
            if not current_turn in simulation:
                simulation.setdefault(current_turn, Turn(current_turn))

            print(f"CURRENT TURN = {current_turn}")
            print(f">>INITIAL STATE = {simulation[current_turn]}")
            drones_by_path_index = sorted(drones, key=lambda d: d.path_index, reverse=True)
            for drone in drones_by_path_index:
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
                print(f"        {vertex}: {self._vertices[vertex].current_drones}")
            print()
            print(f"link states = ")
            for link in self._links:
                print(f"        {link}: {self._links[link].current_drones}")
            print()
        return simulation


    def path_to_turns(self, path: list[str]) -> dict[int, list[str]]:
        turns: dict[int, list[str]] = {}        # turn number: list of moves that happen that turn
        path_vertices: list[Vertex] = [
            self._vertices[name] for name in path
            ]        # list of vertices that belong to the path

        for drone_id in range(1, self._nb_drones + 1):
            current_turn: int = drone_id - 1

            for src, dst in zip(path_vertices, path_vertices[1:]):

                if dst.is_restricted:
                    link = self._links[(src.name, dst.name)]
                    current_turn += 1
                    move = f"D{drone_id}-{link.name}"
                    turns.setdefault(current_turn,[]).append(move)

                current_turn += 1
                move = f"D{drone_id}-{dst.name}"
                turns.setdefault(current_turn,[]).append(move)

        return turns

    def print_turns(self, turns: dict[int, list[str]]) -> None:
        for turn in sorted(turns):
            print(f"turn={turn}  ",end="")
            print(f"{turns[turn]}")

    def run(self) -> None:
        path = self.dijkstra()
        path_vertices: list[Vertex] = [
            self._vertices[name] for name in path
            ]        # list of vertices that belong to the path
        print(f"path = {path}\n")
        for drone in self._drones:
            drone.path = path_vertices.copy()
        print()
        print(self._simulate())





