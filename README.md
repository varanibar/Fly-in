*This project has been created as part of the 42 curriculum by varaniba.*

# Fly-in

## Description

Fly-in is a Python simulator that routes a fleet of drones through a network of connected zones. Developed at Codam, the project aims to deliver every drone from a shared start to a shared destination in as few turns as possible.

The shortest route for one drone can become a bottleneck for the fleet. Fly-in plans **where each drone will be and when**. A drone can wait for a busy connection, take another route or enter a zone on the same turn another drone leaves it. The terminal shows the resulting movements, with an optional breakdown of reservations and occupancy.

[Instructions](#instructions) · [Example](#example) · [Map format](#map-format-and-validation) · [Architecture](#architecture) · [Planning](#pathfinding-and-planning) · [Simulation](#simulation) · [Visualization](#visual-representation) · [Maps](#example-maps) · [Resources](#resources)

## Instructions

### Requirements

- [uv](https://docs.astral.sh/uv/getting-started/installation/) manages Python and the project dependencies.
- **Make** is required only for the [Makefile](Makefile) commands. You can also run Fly-in directly with `uv`.
- **Python 3.13 or 3.14** is required by [pyproject.toml](pyproject.toml). By default, [uv downloads a compatible Python version](https://docs.astral.sh/uv/concepts/python-versions/) if it cannot find one locally. The existing system Python remains untouched.

From the repository root, run `make check-uv` to check whether `uv` is installed. It succeeds silently or prints installation instructions if `uv` is missing.

Both `make install` and `make run` perform this check automatically.

### Installation and execution

Run these commands from the repository root.

```bash
make install
make run
```

`make install` runs [`uv sync`](https://docs.astral.sh/uv/concepts/projects/sync/) to create or update the virtual environment (`.venv`) using [uv.lock](uv.lock). This installs Pydantic and the development tools flake8 and mypy.

`make run` also synchronizes the environment through `uv run` and uses the [Linear Path](maps/easy/01_linear_path.txt) map file by default.

To select a map pass `MAP` to Make:

```bash
make run MAP=maps/easy/02_simple_fork.txt
```
It is also possible to inspect a simulation in detail using `make run-details`:

```bash
make run-details MAP=maps/easy/02_simple_fork.txt
```


You can also use `uv` directly. Create or update the virtual environment:

```bash
uv sync
```

The [command-line interface](flyin.py) takes one required `map_path`:

```bash
uv run python3 flyin.py maps/medium/03_priority_puzzle.txt
```
It accepts `-d` or `--details` for detailed output. Use `-h` or `--help` for usage information.
```bash
uv run python3 flyin.py --details maps/medium/03_priority_puzzle.txt
```

### Additional Makefile targets

| [Target](Makefile) | Purpose |
| --- | --- |
| `make help` | List commands and examples. |
| `make check-uv` | Check whether uv is installed. |
| `make debug` | Run the default map in Python’s `pdb` debugger. Select a map with `MAP`. |
| `make run-all` | Print movements and turn counts for each map in the default directory tree. Select a directory with `MAP_DIR`.|
| `make run-all-summary` | Show the turn count or `FAILED` for each map in the default directory tree. Select a directory with `MAP_DIR`.|
| `make lint` | Run flake8 and mypy with the flags required by the subject. |
| `make lint-strict` | Run flake8 and mypy with `--strict` enabled for mypy. |
| `make clean` | Remove Python caches and mypy caches. |
| `make fclean` | Run `clean` and remove `.venv`. |

Both batch targets default to `MAP_DIR=maps` and use GNU `find`’s `-printf` option.

## Example

[Simple Fork](maps/easy/02_simple_fork.txt) sends four drones through a junction with room for two. Each outgoing branch can carry one drone per turn.

```text
# Easy Level 2: Simple fork with two paths
nb_drones: 4

start_hub: start 0 0 [color=green]
hub: junction 1 0 [color=yellow max_drones=2]
hub: path_a 2 1 [color=blue]
hub: path_b 2 -1 [color=blue]
end_hub: goal 3 0 [color=red]

connection: start-junction [max_link_capacity=2]
connection: junction-path_a
connection: junction-path_b
connection: path_a-goal
connection: path_b-goal
```

Running `uv run python3 flyin.py maps/easy/02_simple_fork.txt` produces the following output, shown without terminal colors.

```text
D1-junction D2-junction
D1-path_a D2-path_b D3-junction D4-junction
D1-goal D2-goal D3-path_a D4-path_b
D3-goal D4-goal
```

Each line represents one turn. On turn 1, D1 and D2 enter the junction while D3 and D4 wait. On turn 2, the first pair splits across the two branches, freeing both junction spaces for the second pair. The pairs reach the goal on turns 3 and 4.

## Map Format and Validation

The parser skips empty lines and lines beginning with `#`. Comments must be placed on their own lines with `#` in the first column. Inline or indented comments are not supported.


| Declaration | Rules | Example |
| --- | --- | --- |
| `nb_drones: <positive_integer>` | Must be the first declaration. The number of drones must be a positive integer. | `nb_drones: 5` |
| `start_hub: name x y` | Exactly one starting zone. | `start_hub: start 0 0` |
| `end_hub: name x y` | Exactly one destination zone. | `end_hub: goal 2 0` |
| `hub: name x y` | An intermediate zone. All zones require unique names and integer coordinates. | `hub: roof 1 0` |
| `connection: a-b` | A bidirectional link between two distinct, previously declared zones. Declaring `b-a` as well is a duplicate. | `connection: start-roof` |

At least one space must follow the colon separating the declaration key from
its value. Zone names can contain any character except dashes and whitespace,
including numbers, underscores, punctuation and Unicode characters.

Optional metadata follows the declaration in square brackets. Separate tags with spaces and use each tag at most once. Zone tags may appear in any order.

| Metadata | Tag | Default | Meaning |
| --- | --- | --- | --- |
| Zone | `zone` | `normal` | `normal` and `priority` cost one turn to enter. `restricted` costs two. `blocked` cannot be entered. |
| Zone | `color` | `none` | A single word containing only ASCII letters, used for terminal display. |
| Zone | `max_drones` | `1` | Maximum number of drones that can simultaneously occupy a zone. |
| Connection | `max_link_capacity` | `1` | Maximum number of simultaneous crossings of a connection, shared by both directions. |

The first three tags belong to zones. Only `max_link_capacity` applies to connections.

Any metadata block must be syntactically valid, and all supplied values must satisfy their respective constraints. The parser validates both `max_drones` and `max_link_capacity` as positive integers.

Since the `start_hub` and `end_hub` must accommodate all drones, their specified `max_drones` capacity is ignored during the simulation. Ignoring the capacity constraint does not mean ignoring its syntax or value validation.


### Validation examples

**Start hub**

| Declaration | Validation |
| --- | --- |
| `start_hub: start 0 0` | Valid declaration. |
| `start_hub: start 0 0 [max_drones=3]` | Valid declaration. The specified capacity is ignored. |
| `start_hub: start 0 0 [max_drones=abc]` | Invalid. The capacity must be an integer. |
| `start_hub: start 0 0 [max_drones=-1]` | Invalid. The capacity must be positive, even if it is ignored during the simulation. |

**Intermediate zone**

| Declaration | Validation |
| --- | --- |
| `hub: roof 3 -1` | Valid declaration. |
| `hub: roof 3 -1 [zone=restricted max_drones=2]` | Valid declaration. The specified capacity is respected. |
| `hub: roof:1 3 -1` | Valid declaration. Colons are allowed in zone names. |
| `hub: étage@2 3 -1` | Valid declaration. Unicode characters and punctuation are allowed. |
| `hub: roof-1 3 -1` | Invalid syntax. Zone names cannot contain dashes. |
| `hub: roof 3 -1 [max_drones=0]` | Invalid value. The capacity must be positive. |
| `hub: roof 3 -1 [zone=unknown]` | Invalid value. The zone type is not recognized. |

**End hub**

| Declaration | Validation |
| --- | --- |
| `end_hub: goal 2 0` | Valid declaration. |
| `end_hub: goal 2 0 [color=green]` | Valid declaration. |
| `end_hub: goal 2 0 [color=green_]` | Invalid. Colors must contain only ASCII letters. |

**Connection**

Assuming `start` and `roof` have already been declared:

| Declaration | Validation |
| --- | --- |
| `connection: start-roof` | Valid declaration. |
| `connection: start-roof [max_link_capacity=2]` | Valid declaration. |
| `connection: start-start` | Invalid. A connection must link two distinct zones. |
| `connection: start-unknown` | Invalid. Both zones must have been previously declared. |
| `connection: start-roof [max_link_capacity=0]` | Invalid value. The capacity must be positive. |
| `connection: roof-start` | Invalid if `start-roof` has already been declared, since connections are bidirectional. |
h their causes and line numbers where available.

### Validation implementation

Validation is divided into three stages:

- **[Regular expressions](src/patterns.py):** extract key-value pairs and validate the structure
  of each declaration using [`re.fullmatch`](https://docs.python.org/3/library/re.html#re.fullmatch)..
- **[Pydantic model validators](https://docs.pydantic.dev/latest/concepts/validators/):** validate individual fields and metadata, including
  zone names, integer coordinates, zone types, positive capacities, valid
  metadata tags and relationships between fields.
- **[Parser](src/parser.py):** validates relationships between declarations, including zone
  uniqueness, connection uniqueness, previously declared zones and the
  presence of exactly one start and one end hub.

[Errors](src/errors.py) are collected throughout parsing and reported with their corresponding
causes and line numbers where applicable.

Parsing errors stop the program before planning begins. A syntactically valid
map with no accessible route to the destination passes parsing and is reported
as unsolvable during planning.
## Architecture

The project separates input validation, graph construction, path planning and simulation execution. Each component has a specific responsibility, keeping the validated map data independent from the evolving state of the simulation.

```mermaid
flowchart TD
    A["Map file (.txt)"] --> B["Parser"]
    B --> C["Validated Map"]
    C --> D["Graph"]

    subgraph S["Simulation"]
        direction TB
        E["Planning<br/>PathFinder + ReservationTable"]
        F["Execution<br/>Drone + Turn"]
        E -->|Timed paths and reservations| F
    end

    D --> E
    F --> G["Terminal output"]
```


### Component responsibilities

| Module | Class | Responsibility |
| --- | --- | --- |
| [parser.py](src/parser.py) | `Parser` | Reads the input file, validates its contents and constructs a `Map`. |
| [models.py](src/models.py) | `Zone` | Represents a validated zone declaration and its metadata. |
| | `Connection` | Represents a validated connection between two zones. |
| | `Map` | Groups the validated zones, connections, endpoints and number of drones. |
| [graph.py](src/graph.py) | `Graph` | Converts the validated map into a navigable network of vertices and links. |
| | `Vertex` | Represents a zone within the graph, including its neighbors, movement cost, capacity and current occupancy. |
| | `Link` | Represents a bidirectional connection with a shared capacity and current occupancy. |
| [planner.py](src/planner.py) | `PathFinder` | Searches for a timed path for each drone, taking movement costs and existing reservations into account. |
| | `ReservationTable` | Records vertex and link reservations for each turn to prevent capacity conflicts during planning. |
| [simulation.py](src/simulation.py) | `Simulation` | Coordinates path planning, executes drone movements and produces the terminal output. |
| | `Drone` | Stores the state of an individual drone, including its location, planned path and progress. |
| | `Turn` | Stores reservations, movements and occupancy states associated with a simulation turn. |

### Separation of responsibilities

The `Zone` and `Connection` classes represent the validated input data, while `Vertex` and `Link` represent their operational counterparts within the graph.

This separation allows the graph to maintain additional information required for pathfinding and simulation, such as neighbors, movement costs and current occupancy, without modifying the original map data.

Planning and execution are also handled separately. The planning phase determines where and when each drone should move, while the execution phase advances the drones according to their planned paths, updates occupancy and records the actual movements for each turn.

The graph and pathfinding logic are implemented directly in Python without relying on external graph libraries.


## Pathfinding and Planning

### Choice of algorithm

The objective is to deliver all drones to the destination in the fewest possible simulation turns, while respecting zone capacities, connection capacities and movement rules.

[Dijkstra's algorithm](https://www.w3schools.com/dsa/dsa_algo_graphs_dijkstra.php) was chosen as the foundation for the pathfinding algorithm because it can determine the shortest path between two vertices in a weighted graph.

However, finding the shortest path for a single drone is not enough when multiple drones must navigate the same network simultaneously. This introduces additional challenges:

- Sending every drone along the same shortest path may create bottlenecks while leaving alternative paths unused.
- Removing a path from the graph after assigning it to a drone prevents other drones from using it, even after it becomes available again.
- A drone may benefit from waiting instead of immediately taking a longer path.
- The availability of zones and connections changes throughout the simulation.

Rather than permanently excluding paths or assigning the same route to every drone, the algorithm considers when each zone and connection is available.


### Time-expanded graph

In traditional Dijkstra's algorithm, the search state corresponds to a vertex. In Fly-in, the search state corresponds to a combination of a turn and a vertex.

For example:

| State | Meaning |
| --- | --- |
| `(0, start)` | The drone is at the starting zone before the simulation begins. |
| `(1, start)` | The drone remains at the starting zone on turn 1. |
| `(2, junction)` | The drone reaches `junction` on turn 2. |
| `(3, goal)` | The drone reaches the end zone on turn 3. |

Although the first two states refer to the same vertex, they represent different things. `junction` might have been unavailable on turn 1, therefore the drone had to wait at `start` for one turn before `junction` became available on turn 2.

Including time in the search allows drones to:

- Follow different routes depending on resource availability.
- Share the same route at different times.
- Wait when a zone or connection is unavailable.
- Account for the additional movement cost of restricted zones.


### Route selection

[`PathFinder`](src/planner.py) uses a [priority queue](https://docs.python.org/3/library/heapq.html) to explore the possible states of each drone.

Each queue entry contains:

- The arrival turn.
- The priority rank of the destination zone.
- The name of the destination zone.

States are explored in order of earliest arrival. When multiple states have the same arrival turn, priority zones are explored first. Remaining ties are resolved by zone name.

Zone coordinates are not used to calculate movement costs or determine the exploration order.

The search follows these steps:

1. Initialize the search at the starting vertex on turn 0.
2. Retrieve the earliest available state from the priority queue.
3. Explore accessible neighboring vertices, checking movement costs and resource availability.
4. Consider waiting in the current vertex as an additional possible move.
5. Record how each reachable state was obtained.
6. Once the destination is reached, reconstruct the path by following the recorded preceding states.
7. Reserve the selected path before planning the route of the next drone.

The resulting path contains not only the vertices the drone must visit, but also the turn on which it is expected to reach each vertex.

### Reserving connections and zones

The [`ReservationTable`](src/planner.py) keeps track of the resources reserved by previously planned drones for each turn.

Two types of reservations are maintained:

| Reservation | Purpose |
| --- | --- |
| Vertex reservation | Ensures that the number of drones occupying a zone does not exceed its capacity (`max_drones`). |
| Link reservation | Ensures that simultaneous crossings do not exceed the connection capacity (`max_link_capacity`). |

Before adding a possible movement to the priority queue, the planner checks:

- Whether the destination vertex is accessible.
- Whether the connection has available capacity on the departure turn.
- Whether the destination vertex has available capacity on the arrival turn.

For a drone at a vertex on turn `t`, the required reservations depend on the type of movement:

| Action | Link reservation | Vertex reservation |
| --- | --- | --- |
| Wait | None | Current vertex at `t + 1` |
| Normal or priority movement | Link at `t + 1` | Destination vertex at `t + 1` |
| Restricted movement | Link at `t + 1` | Destination vertex at `t + 2` |

Waiting occupies a space in the current vertex but does not consume link capacity.

Connections are bidirectional, so movements in both directions share the same link capacity.

Once a path has been found for a drone, its complete route is reserved. The next drone then searches for the earliest feasible route while taking these existing reservations into account.

This allows multiple drones to use the same path without permanently removing vertices or connections from the graph.

### Algorithm limitations

Routes are planned sequentially, with each drone taking into account the reservations made by previously planned drones.

Once a route is reserved, it is not reconsidered when planning subsequent routes. Therefore, although each individual search aims to find the earliest feasible arrival, the algorithm does not guarantee a globally optimal solution for the entire fleet.

To prevent indefinite exploration through cycles and waiting states, each search is limited to the last reserved turn plus twice the number of vertices.

For a graph containing `V` vertices and a search limited to `T` turns, there are at most `V × (T + 1)` distinct search states per drone.


## Simulation

### Planning and execution

[`Simulation`](src/simulation.py) is responsible for coordinating two distinct phases:

- **Planning:** determining and reserving the timed paths of all drones.
- **Execution:** advancing the simulation turn by turn according to those paths.

```mermaid
flowchart LR
    subgraph Planning
        A["Find route"] --> B["Reserve resources"]
        B --> C{"All drones planned?"}
        C -->|No| A
    end

    C -->|Yes| D

    subgraph Execution
        D["Execute turn"] --> E["Update occupancy"]
        E --> F["Record movements and states"]
        F --> G{"All drones delivered?"}
        G -->|No| D
    end

    G -->|Yes| H["Simulation completed"]
```

Planning determines where and when each drone should move, while execution applies those movements and updates the actual state of the network.

Each `Drone` maintains its current vertex, planned path, progress along that path and, when necessary, the link it is currently crossing.

### Movement execution

The execution of a movement depends on the type of the destination zone:

| Destination type | Execution |
| --- | --- |
| Normal | The drone leaves the source and enters the destination within one turn. |
| Priority | The drone leaves the source and enters the destination within one turn. |
| Restricted | The drone leaves the source and enters the link on the first turn, then enters the destination on the second turn. |
| Blocked | Movement is not permitted. |

During execution, vertex and link occupancy are updated as drones move through the network.

Once a drone reaches the destination, it no longer participates in subsequent movements and remains at the destination zone.

### Reservations and occupancy

The `Turn` class stores two different representations of the simulation:

| Representation | Description |
| --- | --- |
| Reservations | Resources allocated to drones during the planning phase. |
| Occupancy states | Actual positions of drones at the end of each turn during the execution phase. |

These representations are related but do not necessarily contain the same information.

For example, a drone performing a normal movement consumes link capacity during the turn but does not remain on the link at the end of that turn. Its final position is the destination vertex.

A drone moving towards a restricted zone, on the other hand, remains on the link at the end of its first movement turn.

Keeping both representations makes it possible to inspect the planned use of resources and the resulting state of the network independently.

The simulation retains these states for every turn, allowing the detailed output to display the progression of the fleet throughout its execution.


## Visual Representation

The visual representation is implemented through colored terminal output.

### Standard output

The standard output follows the movement format specified in the subject:

| Action | Output format | Example |
| --- | --- | --- |
| Arrival at a zone | `D<ID>-<zone>` | `D1-junction` |
| Crossing towards a restricted zone | `D<ID>-<from>-<to>` | `D1-start-slow_path1` |
| Waiting | No output | - |

Each line represents a simulation turn and contains the corresponding drone movements.

The [color system](src/colors.py) uses ANSI escape sequences to distinguish zones and make drone movements easier to follow. Colors are determined by the metadata provided in the map file. Unrecognized color names are displayed as plain text.

### Detailed output

The detailed mode provides additional information about both planning and execution, including:

- Map overview.
- Planned paths for each drone.
- Vertex and link reservations for each turn.
- Actual vertex and link occupancy.
- Drone movements.
- Total number of simulation turns.

For example:

```bash
make run-details MAP=maps/medium/03_priority_puzzle.txt
```

This mode makes it possible to inspect capacity constraints, waiting decisions, restricted movements and the distribution of drones across different paths.


## Example Maps

The following maps demonstrate different aspects of the simulation:

| Map | Demonstrated behavior |
| --- | --- |
| [Linear Path](maps/easy/01_linear_path.txt) | Simultaneous movements and reuse of spaces freed during the same turn. |
| [Basic Capacity](maps/easy/03_basic_capacity.txt) | Interaction between zone and connection capacity constraints. |
| [Circular Loop](maps/medium/02_circular_loop.txt) | Navigation through cycles and restricted zones. |
| [Priority Puzzle](maps/medium/03_priority_puzzle.txt) | Priority zones, strategic waiting and alternative route selection. |
| [Capacity Hell](maps/hard/02_capacity_hell.txt) | Management of bottlenecks where multiple routes converge. |
| [The Impossible Dream](maps/challenger/01_the_impossible_dream.txt) | Route planning in a complex network with multiple constraints. |

To execute all maps and compare their total turn counts:

```bash
make run-all-summary
```

The implementation matches the subject's reference turn counts for all nine mandatory maps and completes The Impossible Dream in 43 turns.

These results demonstrate the performance of the implemented strategy on the supplied maps, rather than a guarantee of optimality for every possible network.




## Resources

- [W3Schools - Dijkstra’s Algorithm](https://www.w3schools.com/dsa/dsa_algo_graphs_dijkstra.php) introduces weighted shortest paths.
- [GeeksForGeeks - Python heapq.heapify() Method](https://www.geeksforgeeks.org/python/python-heapq-heapify-method/)
- For further reading, David Silver’s [Cooperative Pathfinding](https://ojs.aaai.org/index.php/AIIDE/article/download/18726/18503) discusses planning through space and time with reservations.
- [Python regular expressions](https://docs.python.org/3/library/re.html) and [Pydantic validators](https://docs.pydantic.dev/latest/concepts/validators/) cover the two stages of input validation.
- [Regex101](https://regex101.com/)
- [GeeksForGeeks - Python Argparse Module](https://www.geeksforgeeks.org/python/command-line-option-and-argument-parsing-using-argparse-in-python/)
- [Python argparse](https://docs.python.org/3/library/argparse.html)
- [PEP 257 - Docstring Conventions](https://peps.python.org/pep-0257/)
- [Comments and Docstrings](https://google.github.io/styleguide/pyguide.html#38-comments-and-docstrings)

### AI Usage

I used AI to understand Dijkstra’s algorithm and adapt it to routing multiple drones, debug the implementation, improve code organization, and prepare the project documentation, including this README.
