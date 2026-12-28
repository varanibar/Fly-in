# Built-in modules
from __future__ import annotations
from dataclasses import dataclass, field

# Project modules
from .models import Map
from .graph import Vertex, Link, Graph
from .colors import Colors
from .planner import ReservationTable, PathFinder


@dataclass
class Drone:
    drone_id: int
    current_vertex: Vertex
    name: str = field(init=False)

    path: list[tuple[int, str]] = field(default_factory=list)
    path_index: int = field(init=False, default=0)

    in_transit: Link | None = field(init=False, default=None)

    def __post_init__(self) -> None:
        self.name = f"D{self.drone_id}"

    def __repr__(self) -> str:
        return (
            f"Drone("
            f"drone_id={self.drone_id}, "
            f"name={self.name}, "
            f"current_vertex={self.current_vertex.name!r}, "
            f"path={self.path}, "
            f"path_index={self.path_index}, "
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

    link_states: dict[str, list[str]] = field(
        init=False,
        default_factory=dict
    )

    vertex_states: dict[str, list[str]] = field(
        init=False,
        default_factory=dict
    )

    movements: list[tuple[str, str, str, bool]] = field(
        init=False,
        default_factory=list
    )

    def add_movement(
                self,
                drone: str,
                src: str,
                dst: str,
                in_transit: bool = False
            ) -> None:

        self.movements.append((drone, src, dst, in_transit))

    def __repr__(self) -> str:
        return (
            f"Turn("
            f"turn_id={self.turn_id}, "
            f"link_reservations={self.link_reservations}, "
            f"vertex_reservations={self.vertex_reservations} "
            f"movements={self.movements}"
            f")"
        )

    def print_planning(self) -> None:

        header = f"{'─' * 20} TURN {self.turn_id} {'─' * 20}"
        header = Colors.colorize(header, "magenta", "bold")

        text = f"\n{header}"

        # Vertex reservations
        title = Colors.colorize("VERTEX RESERVATIONS", "blue", "bold")
        text += f"\n{title}\n"

        if self.vertex_reservations:
            columns = f"{'Zone':<30}{'Reserved':<12}Drones"
            text += Colors.colorize(columns, "dim") + "\n"

            for vertex, drones in self.vertex_reservations.items():
                drone_names = ", ".join(drones)
                text += f"{vertex:<30}{len(drones):<12}{drone_names}\n"
        else:
            text += Colors.colorize("No vertex reservations", "dim") + "\n"

        # Link reservations
        title = Colors.colorize("LINK RESERVATIONS", "blue", "bold")
        text += f"\n{title}\n"

        if self.link_reservations:
            columns = f"{'Connection':<30}{'Reserved':<12}Drones"
            text += Colors.colorize(columns, "dim") + "\n"

            for link, drones in self.link_reservations.items():
                drone_names = ", ".join(drones)
                text += f"{link:<30}{len(drones):<12}{drone_names}\n"
        else:
            text += Colors.colorize("No link reservations", "dim") + "\n"

        print(text)

    def print_execution(self, graph: Graph) -> None:

        links = {link.name: link for link in graph.links.values()}

        header = f"{'─' * 20} TURN {self.turn_id} {'─' * 20}"
        header = Colors.colorize(header, "magenta", "bold")
        print(f"\n{header}")

        # Movements
        title = Colors.colorize("MOVEMENTS", "blue", "bold")
        print(f"\n{title}")
        if self.movements:

            columns = f"{'Drone':<8}{'From':<17}{'To':<17}{'In transit'}"
            print(Colors.colorize(columns, "dim"))
            for drone, src, dst, in_transit in self.movements:
                if in_transit:
                    link_name = graph.links[(src, dst)].name
                    print(f"{drone:<8}{src:<17}{dst:<17}{link_name}")
                else:
                    print(f"{drone:<8}{src:<17}{dst:<17}-")

        else:
            print(Colors.colorize("No movements in this turn", "dim"))

        # Vertex states
        title = Colors.colorize("VERTEX STATES", "blue", "bold")
        print(f"\n{title}")

        columns = f"{'Zone':<30}{'Occupancy':<12}Drones"
        print(Colors.colorize(columns, "dim"))

        for vertex_name, drones in self.vertex_states.items():
            drone_names = ", ".join(drones) or "-"
            capacity = graph.vertices[vertex_name].capacity
            occupancy = f"{len(drones)}/{capacity}"

            print(f"{vertex_name:<30}{occupancy:<12}{drone_names}")

        # Link states
        title = Colors.colorize("LINK STATES", "blue", "bold")
        print(f"\n{title}")

        columns = f"{'Link':<30}{'Occupancy':<12}Drones"
        print(Colors.colorize(columns, "dim"))

        for link_name, drones in self.link_states.items():
            drone_names = ", ".join(drones) or "-"
            capacity = links[link_name].capacity
            occupancy = f"{len(drones)}/{capacity}"

            print(f"{link_name:<30}{occupancy:<12}{drone_names}")


class Simulation:
    def __init__(self, map_data: Map) -> None:
        self.graph = Graph(map_data)
        self._nb_drones = map_data.nb_drones
        self._drones = self._create_drones()

    def _create_drones(self) -> list[Drone]:
        start = self.graph.start
        end = self.graph.end

        start.occupancy = self._nb_drones
        start.capacity = self._nb_drones
        end.capacity = self._nb_drones

        drones: list[Drone] = []

        for drone_id in range(1, self._nb_drones + 1):

            drone = Drone(
                drone_id=drone_id,
                current_vertex=start
                )

            drones.append(drone)

        return drones

    def _plan_simulation(
            self
            ) -> dict[int, Turn]:

        reservations = ReservationTable(self.graph)
        pathfinder = PathFinder(self.graph, reservations)

        for drone in self._drones:
            drone.path = pathfinder.find_path()
            reservations.reserve_path(drone)

        return reservations.turns

    def _add_initial_state(
            self,
            turns: dict[int, Turn]
            ) -> None:

        vertices = self.graph.vertices
        links = self.graph.links
        turn = turns.setdefault(0, Turn(0))

        for vertex_name in vertices:
            turn.vertex_states[vertex_name] = []

        for link in links.values():
            turn.link_states[link.name] = []

        for drone in self._drones:
            turn.vertex_states[drone.current_vertex.name].append(drone.name)

    def _run_simulation(
            self,
            turns: dict[int, Turn]
            ) -> None:

        vertices = self.graph.vertices
        links = self.graph.links
        max_turn = max(turns, default=0)

        # Initial state
        self._add_initial_state(turns)

        # Execute simulation
        for turn_id in range(1, max_turn + 1):

            turn = turns.setdefault(turn_id, Turn(turn_id))

            for drone in self._drones:

                if drone.path_index == len(drone.path) - 1:
                    # Drone completed its path
                    continue

                src = drone.current_vertex

                arrival_turn, dst_name = drone.path[drone.path_index + 1]
                dst = vertices[dst_name]

                if turn_id < arrival_turn:
                    # Entering a connection towards a restricted zone
                    if drone.in_transit is None:
                        link = links[(src.name, dst.name)]

                        src.occupancy -= 1
                        link.occupancy += 1
                        drone.in_transit = link

                        turn.add_movement(
                            drone.name, src.name, dst.name, in_transit=True
                        )

                    continue

                if src.name == dst.name:
                    # Waiting in zone
                    drone.path_index += 1
                    continue

                if drone.in_transit is not None:
                    # Leave connection to complete transit
                    drone.in_transit.occupancy -= 1
                    drone.in_transit = None

                else:
                    # Normal movement
                    src.occupancy -= 1

                dst.occupancy += 1
                drone.current_vertex = dst
                drone.path_index += 1

                turn.add_movement(
                    drone.name, src.name, dst.name
                )

            # Record link and vertex states
            for vertex_name in vertices:
                turn.vertex_states[vertex_name] = []

            for link in links.values():
                turn.link_states[link.name] = []

            for drone in self._drones:
                if drone.in_transit is not None:
                    link = drone.in_transit
                    turn.link_states[link.name].append(drone.name)

                else:
                    vertex = drone.current_vertex
                    turn.vertex_states[vertex.name].append(drone.name)

    def _print_movements(
            self,
            turns: dict[int, Turn]
            ) -> None:

        vertices = self.graph.vertices

        def paint(name: str) -> str:
            return Colors.colorize(name, vertices[name].color)

        for turn_id in sorted(turns):
            if turn_id == 0:
                continue

            line: list[str] = []
            for drone, src, dst, in_transit in turns[turn_id].movements:
                if in_transit:
                    line.append(f"{drone}-{paint(src)}-{paint(dst)}")
                else:
                    line.append(f"{drone}-{paint(dst)}")

            print(" ".join(line))

    def _print_details(
            self,
            turns: dict[int, Turn]
            ) -> None:

        def print_title(text: str) -> None:
            title = f"{'═' * 16} {text} {'═' * 16}"
            print(f"\n{Colors.colorize(title, 'cyan', 'bold')}")

        def paint(name: str, color: str, extra: str) -> str:
            return Colors.colorize(name, color, extra)

        text = "Simulation planned succesfully!"
        print(f"{Colors.colorize(text, 'green', 'bold')}")

        # Planned paths
        print_title("PLANNED PATHS")
        for drone in self._drones:
            name = paint(drone.name, "magenta", "bold")
            print(f"{name}: {drone.path}")

        # Turn details
        print_title("TURN PLANNING")
        for turn_id in sorted(turns):
            turns[turn_id].print_planning()

        text = "\nSimulation executed succesfully!"
        print(f"{Colors.colorize(text, 'green', 'bold')}")

        # Turn details
        print_title("SIMULATION EXECUTION")

        for turn_id in sorted(turns):
            turns[turn_id].print_execution(self.graph)

        # Movement summary
        print_title("MOVEMENT OUTPUT")
        self._print_movements(turns)

        print(f"\n{'─' * 50}")
        text = f"Total turns: {max(turns, default=0)}"
        print(paint(text, "yellow", "bold"))

    def run(
            self,
            details: bool = False,
            count: bool = False
            ) -> None:

        turns = self._plan_simulation()
        self._run_simulation(turns)
        if details:
            self._print_details(turns)
        else:
            self._print_movements(turns)
