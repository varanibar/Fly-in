# Built-in modules
from __future__ import annotations
from dataclasses import dataclass, field
import heapq

# Project modules
from .models import Map
from .graph import Vertex, Link, Graph
from .colors import Colors


@dataclass
class Drone:
    drone_id: int
    current_vertex: Vertex

    path: list[tuple[int, str]] = field(default_factory=list)

    in_transit: Link | None = field(init=False, default=None)
    name: str = field(init=False)

    def __post_init__(self) -> None:
        self.name = f"D{self.drone_id}"


    def __repr__(self) -> str:
        return (
            f"Drone("
            f"drone_id={self.drone_id}, "
            f"name={self.name}, "
            f"current_vertex={self.current_vertex.name!r}, "
            f"path={self.path}, "
            f"in_transit={self.in_transit}"
            f")"
        )


@dataclass
class Turn:
    turn_id: int

    link_reservations: dict[str, list[str]] = field(
        init=False,
        default_factory=dict
    )

    vertex_reservations: dict[str, list[str]] = field(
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

        header = f"{'─' * 19} TURN {self.turn_id} {'─' * 19}"
        header = Colors.colorize(header, "magenta", "bold")

        text = f"\n{header}\n"

        # Vertex reservations
        title = Colors.colorize("VERTEX RESERVATIONS", "blue", "bold")
        text += f"\n{title}\n"
        # text += f"{'─' * 45}\n"

        if self.vertex_reservations:
            columns = f"{'Zone':<25}{'Reserved':<12}Drones"
            text += Colors.colorize(columns, "dim") + "\n"

            for vertex, drones in self.vertex_reservations.items():
                drone_names = ", ".join(drones)
                text += f"{vertex:<25}{len(drones):<12}{drone_names}\n"
        else:
            text += Colors.colorize("No vertex reservations", "dim") + "\n"

        # Link reservations
        title = Colors.colorize("LINK RESERVATIONS", "blue", "bold")
        text += f"\n{title}\n"
        # text += f"{'─' * 45}\n"

        if self.link_reservations:
            columns = f"{'Connection':<25}{'Reserved':<12}Drones"
            text += Colors.colorize(columns, "dim") + "\n"

            for link, drones in self.link_reservations.items():
                drone_names = ", ".join(drones)
                text += f"{link:<25}{len(drones):<12}{drone_names}\n"
        else:
            text += Colors.colorize("No link reservations", "dim") + "\n"

        # Movements
        title = Colors.colorize("MOVEMENTS", "blue", "bold")
        text += f"\n{title}\n"
        # text += f"{'─' * 45}\n"

        if self.movements:
            text += " ".join(self.movements) + "\n\n"
        else:
            text += Colors.colorize("No movements", "dim") + "\n\n"

        return text



class Simulation:
    def __init__(self, map_data: Map) -> None:
        self.graph = Graph(map_data)
        self._nb_drones = map_data.nb_drones
        self._drones = self._create_drones()

    def _create_drones(self) -> list[Drone]:
        start = self.graph.start
        end = self.graph.end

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

    def _path_finding_algorithm(
            self,
            turns: dict[int, Turn]
            )-> list[tuple[int, str]]:
        start = self.graph.start
        vertices = self.graph.vertices
        links = self.graph.links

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
        max_turn = max(turns, default=0) + 2 * len(vertices)

        while queue:
            # Explore the earliest reachable state.
            turn_id, _, name = heapq.heappop(queue)
            src = vertices[name]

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
                # print("\nSTATE AND TURN CHECK")
                if arrival_turn > max_turn or state in previous:
                    continue

                # Check connection capacity on the turn
                # when the drone starts its movement.
                link = links[(src.name, dst.name)]

                movement_turn = turn_id + 1

                turn = turns.get(
                    movement_turn, Turn(movement_turn)
                    )

                reserved_capacity = len(
                    turn.link_reservations.get(link.name, [])
                    )

                if reserved_capacity >= link.max_link_capacity:
                    continue # drone can't move to dst because link is fully occupied

                # Check destination capacity on the turn
                # when the drone arrives at the vertex.
                turn = turns.get(
                    arrival_turn, Turn(arrival_turn)
                    )

                reserved_capacity = len(
                    turn.vertex_reservations.get(dst.name, [])
                    )

                if not dst.is_start and not dst.is_end:
                    if reserved_capacity >= dst.max_drones:
                        continue # drone can't move to dst because dst has reached the max_drone

                # Register the valid state and add it to the queue.
                previous[state] = (turn_id, name)

                priority = 0 if dst.is_priority else 1

                heapq.heappush(
                    queue, (arrival_turn, priority, dst.name)
                    )

            # OPTION 2: Wait at the current vertex

            # Waiting may allow the drone to use a shorter path
            # when a currently unavailable connection becomes free.
            next_turn = turn_id + 1
            waiting_state = (next_turn, src.name)

            if next_turn > max_turn or waiting_state in previous:
                continue

            # Waiting does not use a connection, but the drone
            # must have enough space to remain at its vertex.
            turn = turns.get(next_turn, Turn(next_turn))

            reserved_capacity = len(
                turn.vertex_reservations.get(src.name, [])
            )

            if src.is_start or reserved_capacity < src.max_drones:

                priority = 0 if src.is_priority else 1

                previous[waiting_state] = (turn_id, name)

                heapq.heappush(
                    queue, (next_turn, priority, src.name)
                    )

        raise ValueError("No path from start to end")

    def _plan_simulation(
            self
            ) -> dict[int, Turn]:

        turns: dict[int, Turn] = {}
        links = self.graph.links

        for drone in self._drones:
            drone.path = self._path_finding_algorithm(turns)

            # Reserve each step of the selected path.
            for src, dst in zip(drone.path, drone.path[1:]):

                departure_turn, src_name = src
                arrival_turn, dst_name = dst

                # Reserve the connection only when moving
                # between two different vertices.
                # Waiting does not require a connection.
                if src_name != dst_name:

                    link = links[(src_name, dst_name)]

                    movement_turn = departure_turn + 1

                    turn = turns.setdefault(
                        movement_turn, Turn(movement_turn)
                    )

                    turn.link_reservations.setdefault(
                        link.name, []
                    ).append(drone.name)

                # Reserve the destination vertex on arrival.
                # When waiting, this is the current vertex.
                if dst_name != self.graph.start.name and \
                    dst_name != self.graph.end.name:

                    turn = turns.setdefault(
                        arrival_turn, Turn(arrival_turn)
                    )

                    turn.vertex_reservations.setdefault(
                        dst_name, []
                    ).append(drone.name)

        return turns

    def _run_simulation(self) -> None:
        pass

    def _create_output(
            self,
            turns: dict[int, Turn]
            ) -> None:

        for drone in self._drones:
            path = drone.path

            for src, dst in zip(path, path[1:]):
                departure_turn, src_name = src
                arrival_turn, dst_name = dst

                # Waiting does not create a movement
                if src_name == dst_name:
                    continue

                movement_turn = departure_turn + 1

                src_color = self.graph.vertices[src_name].color
                dst_color = self.graph.vertices[dst_name].color

                colored_src = Colors.colorize(src_name, src_color)
                colored_dst = Colors.colorize(dst_name, dst_color)

                if movement_turn < arrival_turn:
                    # Restricted movement
                    line = f"{drone.name}-{colored_src}-{colored_dst}"

                else:
                    # Regular movement
                    line = f"{drone.name}-{colored_dst}"

                # Record movement
                turns[movement_turn].movements.append(line)

    def _print_movements(
            self,
            turns: dict[int, Turn],
            colored: bool = True
            ) -> None:

        for turn_id in sorted(turns):
            movements = turns[turn_id].movements
            line = " ".join(movements)

            print(line)

    def run_details(
            self
            ) -> None:

        turns = self._plan_simulation()
        self._create_output(turns)

        # Planned paths
        title = f"{'═' * 16} PLANNED PATHS {'═' * 16}"
        title = Colors.colorize(title, "cyan", "bold")
        print(f"\n{title}\n")

        for drone in self._drones:
            name = Colors.colorize(drone.name, "magenta", "bold")
            print(f"{name}: {drone.path}")

        # Turn details
        title = f"{'═' * 16} TURN DETAILS {'═' * 17}"
        title = Colors.colorize(title, "cyan", "bold")
        print(f"\n{title}\n")

        for turn_id in sorted(turns):
            print(turns[turn_id])

        # Movement summary
        title = f"{'═' * 16} MOVEMENT SUMMARY {'═' * 16}"
        title = Colors.colorize(title, "cyan", "bold")
        print(f"\n{title}\n")

        self._print_movements(turns, colored=False)

        print(f"\n{'─' * 50}")
        text = f"Total turns: {max(turns, default=0)}"
        print(Colors.colorize(text, "yellow", "bold"))


    def run(
            self
            ) -> None:

        turns = self._plan_simulation()
        self._create_output(turns)

        self._print_movements(turns)
