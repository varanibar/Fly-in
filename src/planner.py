# Built-in modules
from __future__ import annotations  # postpones the evaluation of type annot
from typing import TYPE_CHECKING  # recognize Turn w/o importing it at runtime
import heapq

# Project modules
if TYPE_CHECKING:
    from .simulation import Turn, Drone
from .graph import Vertex, Link, Graph


class ReservationTable:
    def __init__(self, graph: Graph) -> None:

        self.graph = graph
        self.turns: dict[int, Turn] = {}

    def vertex_has_room(
                self,
                turn_id: int,
                vertex: Vertex
            ) -> bool:

        from .simulation import Turn

        if vertex.is_start or vertex.is_end:
            return True

        turn = self.turns.get(turn_id, Turn(turn_id))
        reserved_capacity = len(turn.vertex_reservations.get(vertex.name, []))

        return reserved_capacity < vertex.capacity

    def link_has_room(
                self,
                turn_id: int,
                link: Link
            ) -> bool:

        from .simulation import Turn

        turn = self.turns.get(turn_id, Turn(turn_id))
        reserved_capacity = len(turn.link_reservations.get(link.name, []))

        return reserved_capacity < link.capacity

    def _turn(self, turn_id: int) -> Turn:
        from .simulation import Turn

        return self.turns.setdefault(turn_id, Turn(turn_id))

    def reserve_path(self, drone: Drone) -> None:
        links = self.graph.links
        start_name = self.graph.start.name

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

                turn = self._turn(movement_turn)

                turn.link_reservations.setdefault(
                    link.name, []
                ).append(drone.name)

            # Reserve the destination vertex on arrival.
            # When waiting, this is the current vertex.
            if dst_name != start_name:

                turn = self._turn(arrival_turn)

                turn.vertex_reservations.setdefault(
                    dst_name, []
                ).append(drone.name)


class PathFinder:
    def __init__(
            self,
            graph: Graph,
            reservations: ReservationTable
            ) -> None:

        self.graph = graph
        self.reservations = reservations

    def find_path(
            self
            ) -> list[tuple[int, str]]:

        reservations = self.reservations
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
        max_turn = max(reservations.turns, default=0) + 2 * len(vertices)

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

                # Calculate when the drone starts moving to the destination
                movement_turn = turn_id + 1

                # Calculate when the drone reaches the destination
                arrival_turn = turn_id + dst.cost

                # Explore state of the zone at given turn
                state = (arrival_turn, dst.name)

                # Skip states outside the search limit or
                # states that have already been discovered.
                if arrival_turn > max_turn or state in previous:
                    continue

                # Check connection capacity on the turn when the
                # drone starts its movement (movement_turn).
                link = links[(src.name, dst.name)]
                if not reservations.link_has_room(movement_turn, link):
                    continue  # drone can't move: link is fully reserved

                # Check destination capacity on the turn
                # when the drone arrives at the vertex.
                if not reservations.vertex_has_room(arrival_turn, dst):
                    continue  # drone can't move: vertex is fully reserved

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

        path: list[tuple[int, str]] = []

        # Follow the predecessors from end to start.
        while state is not None:
            path.append(state)
            state = previous[state]

        # Reverse the path to obtain chronological order.
        return path[::-1]
