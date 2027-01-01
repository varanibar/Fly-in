"""Build the network used to plan and simulate drone movements."""

# Standard library modules
from __future__ import annotations
from dataclasses import dataclass, field, InitVar
from enum import IntEnum

# Project modules
from .models import Map, Zone, Connection, ZoneTypes


class MovementCosts(IntEnum):
    """Define how many turns it takes to enter each type of zone.

    The planner skips blocked zones even though their cost is zero.
    """

    NORMAL = 1
    BLOCKED = 0
    RESTRICTED = 2
    PRIORITY = 1


@dataclass
class Vertex:
    """Represent a zone within the graph.

    Extends the validated zone data with movement properties,
    neighboring vertices, and occupancy information required
    for pathfinding and simulation.
    """

    # Use Zone during initialization without storing it as an attribute.
    zone: InitVar[Zone]

    name: str = field(init=False)
    x: int = field(init=False)
    y: int = field(init=False)
    zone_type: ZoneTypes = field(init=False)
    color: str = field(init=False)
    capacity: int = field(init=False)

    is_start: bool = False
    is_end: bool = False

    is_priority: bool = field(init=False)
    is_restricted: bool = field(init=False)
    is_blocked: bool = field(init=False)

    cost: int = field(init=False)
    occupancy: int = field(init=False, default=0)

    neighbors: list[Vertex] = field(
        init=False,
        default_factory=list,
        repr=False,     # Do not display neighboring vertices
        compare=False   # Do not compare neighboring vertices
        )

    def __post_init__(self, zone: Zone) -> None:
        """Initialize the vertex using validated zone data.

        Args:
            zone: Zone represented by this vertex.
        """
        self.name = zone.name
        self.x = zone.x
        self.y = zone.y
        self.zone_type = zone.zone_type
        self.color = zone.color
        self.capacity = zone.max_drones

        self.is_priority = self.zone_type == ZoneTypes.PRIORITY
        self.is_restricted = self.zone_type == ZoneTypes.RESTRICTED
        self.is_blocked = self.zone_type == ZoneTypes.BLOCKED

        # Retrieve the movement cost associated with the zone type.
        self.cost = MovementCosts[self.zone_type.name].value


@dataclass
class Link:
    """Represent a bidirectional connection within the graph.

    Stores the shared capacity and current occupancy of a
    connection for planning and simulation.
    """

    # Use Connection during initialization without storing it as an attribute.
    connection: InitVar[Connection]

    name: str = field(init=False)
    start: str = field(init=False)
    end: str = field(init=False)
    capacity: int = field(init=False)

    occupancy: int = field(init=False, default=0)

    def __post_init__(self, connection: Connection) -> None:
        """Initialize the link using validated connection data.

        Args:
            connection: Connection represented by this link.
        """
        self.start = connection.start
        self.end = connection.end
        self.name = connection.name
        self.capacity = connection.max_link_capacity


class Graph:
    """Represent the network of zones and connections.

    Converts validated map data into vertices and links, providing
    the graph structure required for pathfinding and simulation.
    """

    def __init__(self, map_data: Map) -> None:
        """Construct the graph from validated map data.

        Args:
            map_data: Parsed and validated map.
        """
        self._start_zone = map_data.start_zone
        self._end_zone = map_data.end_zone
        self._zones = map_data.zones
        self._connections = map_data.connections

        self.vertices = self._create_vertices()
        self._connect_vertices()
        self.links = self._build_links()
        self.start = self.vertices[self._start_zone.name]
        self.end = self.vertices[self._end_zone.name]

    def _create_vertices(self) -> dict[str, Vertex]:
        """Create vertices for all zones and identify the start and end.

        Returns:
            Dictionary mapping zone names to their corresponding vertices.
        """
        # Store vertices by their unique zone names for direct lookup.
        vertices: dict[str, Vertex] = {}
        start_zone = self._start_zone
        end_zone = self._end_zone

        vertices[start_zone.name] = Vertex(
            zone=start_zone, is_start=True
            )

        for zone in self._zones:
            vertices[zone.name] = Vertex(zone=zone)

        vertices[end_zone.name] = Vertex(
            zone=end_zone, is_end=True
            )

        return vertices

    def _connect_vertices(self) -> None:
        """Establish bidirectional adjacency between connected vertices."""
        for connection in self._connections:
            vertex_a = self.vertices[connection.start]
            vertex_b = self.vertices[connection.end]

            # Register both directions because connections are bidirectional.
            vertex_a.neighbors.append(vertex_b)
            vertex_b.neighbors.append(vertex_a)

    def _build_links(self) -> dict[tuple[str, str], Link]:
        """Create links between connected zones.

        Both directions reference the same Link instance to ensure
        that capacity and occupancy are shared.

        Returns:
            Dictionary mapping pairs of zone names to their links.
        """
        links: dict[tuple[str, str], Link] = {}

        for connection in self._connections:
            a, b = connection.start, connection.end
            link = Link(connection)

            # Both dictionary keys reference the same Link instance,
            # ensuring that capacity and occupancy are shared.
            links[(a, b)] = link
            links[(b, a)] = link

        return links
