import heapq


def ucs_search(graph, start, goal):
    """
    Uniform Cost Search.
    Finds the minimum-cost route.
    Cost = duration + waiting_time.
    """

    if start not in graph.adjacency_list:
        raise ValueError(f"Start station {start} does not exist.")

    if goal not in graph.adjacency_list:
        raise ValueError(f"Goal station {goal} does not exist.")

    if start == goal:
        return {
            "algorithm": "UCS",
            "path": [start],
            "segments": [],
            "total_duration": 0,
            "total_waiting_time": 0,
            "total_cost": 0,
            "expanded_nodes": 0
        }

    priority_queue = [(0, start)]

    costs = {start: 0}
    came_from = {}

    expanded_nodes = 0

    while priority_queue:

        current_cost, current = heapq.heappop(priority_queue)

        if current_cost != costs.get(current):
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

            new_cost = current_cost + edge_cost

            if new_cost < costs.get(neighbor, float("inf")):

                costs[neighbor] = new_cost

                came_from[neighbor] = {
                    "previous": current,
                    "edge": edge
                }

                heapq.heappush(
                    priority_queue,
                    (new_cost, neighbor)
                )

    if goal not in costs:
        return None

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
        "algorithm": "UCS",
        "path": path,
        "segments": segments,
        "total_duration": total_duration,
        "total_waiting_time": total_waiting_time,
        "total_cost": costs[goal],
        "expanded_nodes": expanded_nodes
    }