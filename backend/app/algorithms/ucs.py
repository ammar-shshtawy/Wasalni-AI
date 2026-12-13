import heapq


def ucs_search(graph, start, goal, trace=None):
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
        if trace is not None:
            trace.append({'event':'goal_reached','station_id':goal,'g':0.0,'h':0.0,'f':0.0,'reason':'Start station is already the destination'})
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

        if trace is not None:
            trace.append({'event':'expand','step':expanded_nodes+1,'station_id':current,'station_name':graph.get_node_data(current).get('name'),'g':current_cost,'h':0.0,'f':current_cost,'reason':'Lowest accumulated cost removed from priority queue'})

        if current == goal:
            if trace is not None:
                trace.append({'event':'goal_reached','station_id':goal,'g':current_cost,'h':0.0,'f':current_cost,'reason':'Destination removed from priority queue'})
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
            accepted = new_cost < costs.get(neighbor, float("inf"))
            if trace is not None:
                trace.append({'event':'neighbor_considered','from_station':current,'to_station':neighbor,'to_station_name':graph.get_node_data(neighbor).get('name'),'connection_id':edge.get('connection_id'),'g':new_cost,'h':0.0,'f':new_cost,'accepted':accepted,'reason':'Lower accumulated cost' if accepted else 'Existing cost is no greater'})

            if accepted:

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