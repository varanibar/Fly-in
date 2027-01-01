"""Execute planned drone movements and display simulation results."""

# Standard library modules
from __future__ import annotations
from dataclasses import dataclass, field

# Project modules
from .models import Map
from .graph import Vertex, Link, Graph
from .colors import Colors
from .planner import ReservationTable, PathFinder


@dataclass
class Drone:
    """Represent a drone and its state during the simulation.

    Stores the planned route, current position, and progress
    along the route.
    """

    drone_id: int
    current_vertex: Vertex
    name: str = field(init=False)

    # Planned route containing (turn, zone name) pairs.
    path: list[tuple[int, str]] = field(default_factory=list)
    path_index: int = field(init=False, default=0)

    # While crossing a link, current_vertex still refers to the source.
    # It is updated when the drone reaches its destination.
    in_transit: Link | None = field(init=False, default=None)

    def __post_init__(self) -> None:
        """Generate the drone name from its identifier."""
        self.name = f"D{self.drone_id}"

    def __repr__(self) -> str:
        """Return a detailed string representation for debugging."""
        text = (
            f"Drone("
            f"drone_id={self.drone_id}, "
            f"name={self.name!r}, "
            f"current_vertex={self.current_vertex.name!r}, "
            f"path={self.path!r}, "
            f"path_index={self.path_index}, "
            f"in_transit={self.in_transit!r}"
            f")"
        )

        return text


@dataclass
class Turn:
    """Store planning and execution information for a simulation turn.

    Records the capacity reserved during planning, the movements
    performed during execution, and the resulting drone positions.
    """

    turn_id: int

    # Capacity reservations established during planning.
    link_reservations: dict[str, list[str]] = field(
        init=False,
        default_factory=dict
    )

    vertex_reservations: dict[str, list[str]] = field(
        init=False,
        default_factory=dict
    )

    # Actual drone positions recorded after executing the turn.
    link_states: dict[str, list[str]] = field(
        init=False,
        default_factory=dict
    )

    vertex_states: dict[str, list[str]] = field(
        init=False,
        default_factory=dict
    )

    # Movement: (drone name, source, destination, in transit).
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
        """Record a drone movement performed during the turn.

        Args:
            drone: Name of the moving drone.
            src: Name of the source vertex.
            dst: Name of the destination vertex.
            in_transit: Whether the drone enters a link without
                reaching its destination during this turn.
        """
        self.movements.append((drone, src, dst, in_transit))

    def __repr__(self) -> str:
        """Return a representation of reservations and movements."""
        text = (
            f"Turn("
            f"turn_id={self.turn_id}, "
            f"link_reservations={self.link_reservations!r}, "
            f"vertex_reservations={self.vertex_reservations!r}, "
            f"movements={self.movements!r}"
            f")"
        )

        return text

    def print_planning(self) -> None:
        """Display vertex and link reservations for the turn."""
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
        """Display movements and occupancy information for the turn.

        Args:
            graph: Network containing the vertex and link capacities.
        """
        # Index links by their unique names instead of endpoint pairs.
        links = {link.name: link for link in graph.links.values()}

        header = f"{'─' * 20} TURN {self.turn_id} {'─' * 20}"
        header = Colors.colorize(header, "magenta", "bold")

        text = f"\n{header}\n"

        # Movements
        title = Colors.colorize("MOVEMENTS", "blue", "bold")
        text += f"\n{title}\n"

        if self.movements:
            columns = f"{'Drone':<8}{'From':<17}{'To':<17}In transit"
            text += Colors.colorize(columns, "dim") + "\n"

            for drone, src, dst, in_transit in self.movements:
                if in_transit:
                    link_name = graph.links[(src, dst)].name
                    text += f"{drone:<8}{src:<17}{dst:<17}{link_name}\n"
                else:
                    text += f"{drone:<8}{src:<17}{dst:<17}-\n"

        else:
            text += Colors.colorize("No movements in this turn", "dim") + "\n"

        # Vertex states
        title = Colors.colorize("VERTEX STATES", "blue", "bold")
        text += f"\n{title}\n"

        columns = f"{'Zone':<30}{'Occupancy':<12}Drones"
        text += Colors.colorize(columns, "dim") + "\n"

        for vertex_name, drones in self.vertex_states.items():
            drone_names = ", ".join(drones) or "-"
            capacity = graph.vertices[vertex_name].capacity
            occupancy = f"{len(drones)}/{capacity}"

            text += f"{vertex_name:<30}{occupancy:<12}{drone_names}\n"

        # Link states
        title = Colors.colorize("LINK STATES", "blue", "bold")
        text += f"\n{title}\n"

        columns = f"{'Link':<30}{'Occupancy':<12}Drones"
        text += Colors.colorize(columns, "dim") + "\n"

        for link_name, drones in self.link_states.items():
            drone_names = ", ".join(drones) or "-"
            capacity = links[link_name].capacity
            occupancy = f"{len(drones)}/{capacity}"

            text += f"{link_name:<30}{occupancy:<12}{drone_names}\n"

        print(text, end="")


class Simulation:
    """Coordinate the planning and execution of drone movements.

    Builds the graph from validated map data, creates the drones,
    plans their routes, and executes the planned movements while
    recording the state of the network at each turn.
    """

    def __init__(self, map_data: Map) -> None:
        """Initialize the simulation using validated map data.

        Args:
            map_data: Validated map containing all simulation data.
        """
        self.graph = Graph(map_data)
        self._nb_drones = map_data.nb_drones
        self._drones = self._create_drones()

    def _create_drones(self) -> list[Drone]:
        """Create all drones and place them at the start vertex.

        Returns:
            List of initialized Drone instances.
        """
        start = self.graph.start
        end = self.graph.end

        # The start and end vertices must accommodate all drones,
        # regardless of their declared capacities.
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

    def _plan_simulation(self) -> dict[int, Turn]:
        """Plan a route for each drone and reserve the required capacity.

        Returns:
            Dictionary mapping turn identifiers to their planned
            reservations.

        Raises:
            ValueError: If a drone cannot reach the destination
                within the pathfinder's search limit.
        """
        reservations = ReservationTable(self.graph)
        pathfinder = PathFinder(self.graph, reservations)

        # Each drone is planned using the reservations established
        # by all previously planned drones.
        for drone in self._drones:
            drone.path = pathfinder.find_path()
            reservations.reserve_path(drone)

        return reservations.turns

    def _add_initial_state(
            self,
            turns: dict[int, Turn]
            ) -> None:
        """Record the initial drone positions before any movements.

        Args:
            turns: Dictionary containing the planned simulation turns.
        """
        vertices = self.graph.vertices
        links = self.graph.links

        # Turn zero represents the initial state of the simulation.
        if 0 not in turns:
            turns[0] = Turn(0)

        turn = turns[0]

        # Initialize all vertices and links as empty.
        for vertex_name in vertices:
            turn.vertex_states[vertex_name] = []

        for link in links.values():
            turn.link_states[link.name] = []

        # Record all drones at their initial vertices.
        for drone in self._drones:
            turn.vertex_states[drone.current_vertex.name].append(drone.name)

    def _run_simulation(
            self,
            turns: dict[int, Turn]
            ) -> None:
        """Execute the planned routes and record the state of each turn.

        Updates drone positions and network occupancy according to
        the paths established during planning, including waiting
        and movements towards restricted zones.

        Args:
            turns: Dictionary containing the planned simulation turns.
        """
        vertices = self.graph.vertices
        links = self.graph.links
        max_turn = max(turns, default=0)

        self._add_initial_state(turns)

        # Execute all planned turns in chronological order.
        for turn_id in range(1, max_turn + 1):

            # Include turns that have no existing reservation record.
            if turn_id not in turns:
                turns[turn_id] = Turn(turn_id)

            turn = turns[turn_id]

            for drone in self._drones:

                # Skip drones that have completed their paths.
                if drone.path_index == len(drone.path) - 1:
                    continue

                src = drone.current_vertex

                # Retrieve the next scheduled state in the drone's path.
                arrival_turn, dst_name = drone.path[drone.path_index + 1]
                dst = vertices[dst_name]

                # If arrival is scheduled for a later turn, the drone
                # is crossing a link towards a restricted zone.
                if turn_id < arrival_turn:

                    # Enter the link only once.
                    if drone.in_transit is None:
                        link = links[(src.name, dst.name)]

                        src.occupancy -= 1
                        link.occupancy += 1
                        drone.in_transit = link

                        turn.add_movement(
                            drone.name, src.name, dst.name, in_transit=True
                        )

                    continue

                # Waiting advances the path without changing occupancy.
                if src.name == dst.name:
                    drone.path_index += 1
                    continue

                if drone.in_transit is not None:

                    # Complete the crossing of a previously entered link.
                    drone.in_transit.occupancy -= 1
                    drone.in_transit = None

                else:

                    # For a one-turn movement, leave the source vertex.
                    src.occupancy -= 1

                # Complete the movement and update the drone's position.
                dst.occupancy += 1
                drone.current_vertex = dst
                drone.path_index += 1

                turn.add_movement(
                    drone.name, src.name, dst.name
                )

            # Initialize the occupancy records for the current turn.
            for vertex_name in vertices:
                turn.vertex_states[vertex_name] = []

            for link in links.values():
                turn.link_states[link.name] = []

            # Record each drone's position after completing the turn.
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
        """Display drone movements in the required output format.

        Args:
            turns: Dictionary containing the executed simulation turns.
        """
        vertices = self.graph.vertices

        def paint(name: str) -> str:
            """Apply the assigned zone color to its name.

            Args:
                name: Name of the vertex.

            Returns:
                The colored vertex name.
            """
            return Colors.colorize(name, vertices[name].color)

        for turn_id in sorted(turns):

            # Turn zero contains only initial positions.
            if turn_id == 0:
                continue

            line: list[str] = []

            for drone, src, dst, in_transit in turns[turn_id].movements:

                # Display both endpoints while the drone occupies a link.
                if in_transit:
                    line.append(f"{drone}-{paint(src)}-{paint(dst)}")
                else:
                    line.append(f"{drone}-{paint(dst)}")

            # Output one line per simulation turn.
            print(" ".join(line))

    def _print_details(
            self,
            turns: dict[int, Turn]
            ) -> None:
        """Display detailed planning and execution information.

        Includes planned paths, capacity reservations, movements,
        occupancy states, and the total number of simulation turns.

        Args:
            turns: Dictionary containing all simulation turn records.
        """

        def print_title(text: str) -> None:
            """Display a formatted section title.

            Args:
                text: Title of the section.
            """
            title = f"{'═' * 16} {text} {'═' * 16}"
            print(f"\n{Colors.colorize(title, 'cyan', 'bold')}")

        def paint(name: str, color: str, style: str) -> str:
            """Apply a color and style to text.

            Args:
                name: Text to format.
                color: Color to apply.
                style: Additional formatting to apply.

            Returns:
                The formatted text.
            """
            return Colors.colorize(name, color, style)

        text = "Simulation planned successfully!"
        print(Colors.colorize(text, "green", "bold"))

        # Planned paths
        print_title("PLANNED PATHS")

        for drone in self._drones:
            name = paint(drone.name, "magenta", "bold")
            print(f"{name}: {drone.path}")

        # Turn reservations
        print_title("TURN PLANNING")

        for turn_id in sorted(turns):
            turns[turn_id].print_planning()

        text = "\nSimulation executed successfully!"
        print(Colors.colorize(text, "green", "bold"))

        # Turn execution states
        print_title("SIMULATION EXECUTION")

        for turn_id in sorted(turns):
            turns[turn_id].print_execution(self.graph)

        # Movement summary
        print_title("MOVEMENT OUTPUT")
        self._print_movements(turns)

        print(f"\n{'─' * 50}")
        text = f"Total turns: {max(turns, default=0)}"
        print(paint(text, "yellow", "bold"))

    def run(self, details: bool = False) -> None:
        """Plan and execute the simulation, then display its results.

        Args:
            details: Whether to display detailed planning and execution
                information in addition to the movement output.

        Raises:
            ValueError: If a drone cannot reach the destination
                during planning.
        """
        turns = self._plan_simulation()
        self._run_simulation(turns)

        if details:
            self._print_details(turns)
        else:
            self._print_movements(turns)
