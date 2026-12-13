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


def astar_search(graph, start, goal, trace=None):
    """
    Find the shortest-time route using A*.
    Edge cost = duration + waiting_time.
    """

    if start not in graph.adjacency_list:
        raise ValueError(f"Start station {start} does not exist.")

    if goal not in graph.adjacency_list:
        raise ValueError(f"Goal station {goal} does not exist.")

    if start == goal:
        if trace is not None:
            trace.append({'event':'goal_reached','station_id':goal,'g':0.0,'h':0.0,'f':0.0,'reason':'Start station is already the destination'})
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
            if trace is not None:
                trace.append({'event':'goal_reached','station_id':goal,'g':current_cost,'h':0.0,'f':current_cost,'reason':'Destination removed from priority queue'})
            break

        expanded_nodes += 1
        if trace is not None:
            h_current = calculate_heuristic(graph, current, goal, min_cost_per_km)
            trace.append({'event':'expand','step':expanded_nodes,'station_id':current,'station_name':graph.get_node_data(current).get('name'),'g':current_cost,'h':h_current,'f':current_cost+h_current,'reason':'Lowest-f valid state removed from priority queue'})

        for edge in graph.get_neighbors(current):

            neighbor = edge["to_node"]

            edge_cost = (
                edge["duration"] +
                edge["waiting_time"]
            )

            if edge_cost < 0:
                raise ValueError("Negative edge costs are not supported.")

            tentative_cost = current_cost + edge_cost
            accepted = tentative_cost < g_score.get(neighbor, float("inf"))
            heuristic = calculate_heuristic(graph, neighbor, goal, min_cost_per_km) if (accepted or trace is not None) else None
            if trace is not None:
                trace.append({'event':'neighbor_considered','from_station':current,'to_station':neighbor,'to_station_name':graph.get_node_data(neighbor).get('name'),'connection_id':edge.get('connection_id'),'g':tentative_cost,'h':heuristic,'f':tentative_cost+heuristic if heuristic is not None else None,'accepted':accepted,'reason':'Lower G score' if accepted else 'Existing G score is no greater'})

            if accepted:

                g_score[neighbor] = tentative_cost

                came_from[neighbor] = {
                    "previous": current,
                    "edge": edge
                }

                if heuristic is None:
                    heuristic = calculate_heuristic(graph, neighbor, goal, min_cost_per_km)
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