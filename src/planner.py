"""Plan drone routes while respecting existing capacity reservations."""

# Standard library modules
from __future__ import annotations
import heapq
from typing import TYPE_CHECKING

# Project modules
from .graph import Vertex, Link, Graph

if TYPE_CHECKING:
    # Make types available to mypy without creating a circular import.
    from .simulation import Turn, Drone


class ReservationTable:
    """Manage zone and connection reservations for each turn.

    Stores the capacity reserved by previously planned drones,
    allowing subsequent path searches to avoid capacity conflicts.
    """

    def __init__(self, graph: Graph) -> None:
        """Initialize an empty reservation table.

        Args:
            graph: Network of vertices and links.
        """
        self.graph = graph
        self.turns: dict[int, Turn] = {}

    def vertex_has_room(
            self,
            turn_id: int,
            vertex: Vertex
            ) -> bool:
        """Check whether a vertex has available capacity on a given turn.

        Args:
            turn_id: Turn when the drone would arrive or wait.
            vertex: Vertex to check.

        Returns:
            True if the vertex has available capacity, False otherwise.
            The start and end vertices are exempt from capacity checks.
        """
        if vertex.is_start or vertex.is_end:
            return True

        turn = self.turns.get(turn_id)

        # A nonexistent turn has no reservations yet.
        if turn is None:
            return True

        reserved_capacity = len(turn.vertex_reservations.get(vertex.name, []))

        return reserved_capacity < vertex.capacity

    def link_has_room(
            self,
            turn_id: int,
            link: Link
            ) -> bool:
        """Check whether a link has available capacity on a given turn.

        Args:
            turn_id: Turn when the drone would begin crossing the link.
            link: Link to check.

        Returns:
            True if the link has available capacity, False otherwise.
        """
        turn = self.turns.get(turn_id)

        # A nonexistent turn has no reservations yet.
        if turn is None:
            return True

        reserved_capacity = len(turn.link_reservations.get(link.name, []))

        return reserved_capacity < link.capacity

    def _get_or_create_turn(self, turn_id: int) -> Turn:
        """Retrieve an existing turn or create it if necessary.

        Args:
            turn_id: Identifier of the requested turn.

        Returns:
            The corresponding Turn instance.
        """
        # Import locally to avoid a circular import with simulation.py.
        from .simulation import Turn

        if turn_id not in self.turns:
            self.turns[turn_id] = Turn(turn_id)

        return self.turns[turn_id]

    def reserve_path(self, drone: Drone) -> None:
        """Reserve the capacity required by a drone's planned route.

        Link capacity is reserved when a movement begins, while vertex
        capacity is reserved on arrival. Waiting requires only vertex
        capacity. The start vertex does not require reservations.

        Args:
            drone: Drone with an available path already assigned.
        """
        links = self.graph.links
        start_name = self.graph.start.name

        # Process consecutive pairs of states in the drone's path.
        for src, dst in zip(drone.path, drone.path[1:]):

            departure_turn, src_name = src
            arrival_turn, dst_name = dst

            # Reserve a link only when moving between different vertices.
            # Waiting does not require a link reservation.
            if src_name != dst_name:

                link = links[(src_name, dst_name)]
                movement_turn = departure_turn + 1

                # Reserve the link on the turn when movement begins.
                turn = self._get_or_create_turn(movement_turn)

                turn.link_reservations.setdefault(
                    link.name, []
                ).append(drone.name)

            # Reserve the destination vertex on arrival.
            # When waiting, the destination is the current vertex.
            if dst_name != start_name:

                turn = self._get_or_create_turn(arrival_turn)

                turn.vertex_reservations.setdefault(
                    dst_name, []
                ).append(drone.name)


class PathFinder:
    """Plan drone routes using a time-expanded graph.

    Searches for the earliest available route to the destination,
    taking movement costs, capacity reservations, zone priorities,
    and waiting into account.
    """

    def __init__(
            self,
            graph: Graph,
            reservations: ReservationTable
            ) -> None:
        """Initialize the pathfinder with the graph and reservation table.

        Args:
            graph: Network of vertices and links to explore.
            reservations: Shared reservation table used during planning.
        """
        self.graph = graph
        self.reservations = reservations

    def find_path(self) -> list[tuple[int, str]]:
        """Find the earliest available route for an individual drone.

        Considers movements and waiting while respecting existing
        reservations. Priority zones are explored first when
        arrival turns are equal.

        Returns:
            List of (turn, zone name) pairs representing the planned
            route. Consecutive entries for the same zone indicate waiting.

        Raises:
            ValueError: If no route reaches the destination within
                the search limit.
        """
        reservations = self.reservations
        start = self.graph.start
        vertices = self.graph.vertices
        links = self.graph.links

        # Queue items: (arrival_turn, priority, vertex_name).
        # The queue processes earlier arrival turns first.
        queue: list[tuple[int, int, str]] = [
            (0, 1, start.name)
        ]

        # States: (arrival_turn, vertex_name).
        # Store the predecessor of each discovered state to reconstruct
        # the path and avoid exploring the same state more than once.
        previous: dict[tuple[int, str], tuple[int, str] | None] = {
            (0, start.name): None
        }

        # Limit the search to prevent endless waiting or repeated movements.
        # Extend the limit according to existing reservations and graph size.
        max_turn = max(reservations.turns, default=0) + 2 * len(vertices)

        while queue:
            # Explore the earliest available state.
            turn_id, _, name = heapq.heappop(queue)
            src = vertices[name]

            # Stop searching once the destination has been reached.
            if src.is_end:
                last_state = (turn_id, name)
                path = self._build_path(previous, last_state)
                return path

            # OPTION 1: Move to a neighboring vertex

            for dst in src.neighbors:

                # Blocked zones cannot be entered.
                if dst.is_blocked:
                    continue

                # Movement starts on the next turn. Arrival depends
                # on the movement cost of the destination vertex.
                movement_turn = turn_id + 1
                arrival_turn = turn_id + dst.cost

                # The same vertex can have different available
                # capacity depending on the arrival turn.
                state = (arrival_turn, dst.name)

                # Skip states outside the search limit or
                # states that have already been discovered.
                if arrival_turn > max_turn or state in previous:
                    continue

                # Check link capacity when the movement begins.
                link = links[(src.name, dst.name)]
                if not reservations.link_has_room(movement_turn, link):
                    continue

                # Check destination capacity on arrival.
                if not reservations.vertex_has_room(arrival_turn, dst):
                    continue

                # Store the predecessor for path reconstruction.
                previous[state] = (turn_id, name)

                # Lower priority values are processed first
                # when arrival turns are equal.
                priority = 0 if dst.is_priority else 1

                heapq.heappush(
                    queue, (arrival_turn, priority, dst.name)
                )

            # OPTION 2: Wait at the current vertex

            # Waiting may allow the drone to use a shorter path
            # once a currently unavailable connection becomes free.
            next_turn = turn_id + 1
            waiting_state = (next_turn, src.name)

            if next_turn > max_turn or waiting_state in previous:
                continue

            # Waiting does not use a link, but requires available
            # capacity at the current vertex on the next turn.
            if reservations.vertex_has_room(next_turn, src):
                priority = 0 if src.is_priority else 1

                previous[waiting_state] = (turn_id, name)

                heapq.heappush(
                    queue, (next_turn, priority, src.name)
                )

        raise ValueError(
            "Syntactically valid map is unsolvable. "
            "No path from start to end"
        )

    def _build_path(
            self,
            previous: dict[tuple[int, str], tuple[int, str] | None],
            state: tuple[int, str] | None
            ) -> list[tuple[int, str]]:
        """Reconstruct a path from its recorded predecessor states.

        Args:
            previous: Dictionary mapping each state to its predecessor.
            state: Final state from which to reconstruct the path.

        Returns:
            List of states ordered from the start to the destination.
        """
        path: list[tuple[int, str]] = []

        # Follow the predecessors backwards until reaching the start,
        # whose predecessor is None.
        while state is not None:
            path.append(state)
            state = previous[state]

        # Reverse the path to obtain chronological order.
        return path[::-1]
