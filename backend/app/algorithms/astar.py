import heapq
import math


def haversine_distance(lat1, lon1, lat2, lon2):
    """Calculate straight-line distance between two coordinates in km."""

    earth_radius = 6371

    lat1 = math.radians(lat1)
    lon1 = math.radians(lon1)
    lat2 = math.radians(lat2)
    lon2 = math.radians(lon2)

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    return 2 * earth_radius * math.asin(math.sqrt(a))


def calculate_heuristic(graph, node, goal, min_cost_per_km):
    """Estimate the remaining travel time."""

    node_data = graph.get_node_data(node)
    goal_data = graph.get_node_data(goal)

    if not node_data or not goal_data:
        return 0

    coordinates = [
        node_data.get("latitude"),
        node_data.get("longitude"),
        goal_data.get("latitude"),
        goal_data.get("longitude")
    ]

    if any(value is None for value in coordinates):
        return 0

    distance = haversine_distance(*coordinates)

    return distance * min_cost_per_km


def astar_search(graph, start, goal):
    """
    Find the shortest-time route using A*.
    Edge cost = duration + waiting_time.
    """

    if start not in graph.adjacency_list:
        raise ValueError(f"Start station {start} does not exist.")

    if goal not in graph.adjacency_list:
        raise ValueError(f"Goal station {goal} does not exist.")

    if start == goal:
        return {
            "algorithm": "A*",
            "path": [start],
            "segments": [],
            "total_duration": 0,
            "total_waiting_time": 0,
            "total_cost": 0,
            "expanded_nodes": 0
        }

    # Calculate a safe heuristic coefficient.
    min_cost_per_km = float("inf")

    for node in graph.get_nodes():
        for edge in graph.get_neighbors(node):

            distance = haversine_distance(
                graph.get_node_data(edge["from_node"])["latitude"],
                graph.get_node_data(edge["from_node"])["longitude"],
                graph.get_node_data(edge["to_node"])["latitude"],
                graph.get_node_data(edge["to_node"])["longitude"]
            )

            duration = edge["duration"] + edge["waiting_time"]

            if distance > 0 and duration >= 0:
                min_cost_per_km = min(
                    min_cost_per_km,
                    duration / distance
                )

    if min_cost_per_km == float("inf"):
        min_cost_per_km = 0

    # Priority queue
    open_set = []

    heapq.heappush(
        open_set,
        (0, 0, start)
    )

    g_score = {start: 0}
    came_from = {}

    expanded_nodes = 0

    while open_set:

        _, current_cost, current = heapq.heappop(open_set)

        if current_cost != g_score.get(current):
            continue

        if current == goal:
            break

        expanded_nodes += 1

        for edge in graph.get_neighbors(current):

            neighbor = edge["to_node"]

            edge_cost = (
                edge["duration"] +
                edge["waiting_time"]
            )

            if edge_cost < 0:
                raise ValueError("Negative edge costs are not supported.")

            tentative_cost = current_cost + edge_cost

            if tentative_cost < g_score.get(neighbor, float("inf")):

                g_score[neighbor] = tentative_cost

                came_from[neighbor] = {
                    "previous": current,
                    "edge": edge
                }

                heuristic = calculate_heuristic(
                    graph,
                    neighbor,
                    goal,
                    min_cost_per_km
                )

                priority = tentative_cost + heuristic

                heapq.heappush(
                    open_set,
                    (priority, tentative_cost, neighbor)
                )

    if goal not in g_score:
        return None

    # Reconstruct route
    path = [goal]
    segments = []

    current = goal

    while current != start:

        previous_data = came_from[current]

        segments.append(previous_data["edge"])

        current = previous_data["previous"]

        path.append(current)

    path.reverse()
    segments.reverse()

    total_duration = sum(
        edge["duration"] for edge in segments
    )

    total_waiting_time = sum(
        edge["waiting_time"] for edge in segments
    )

    return {
        "algorithm": "A*",
        "path": path,
        "segments": segments,
        "total_duration": total_duration,
        "total_waiting_time": total_waiting_time,
        "total_cost": total_duration + total_waiting_time,
        "expanded_nodes": expanded_nodes
    }